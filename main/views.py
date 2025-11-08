from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Q

from .models import CustomUser, Department, Shift, Attendance, Leave, Salary, Problem
from .forms import UserRegisterForm, LoginForm, AttendanceForm, LeaveForm, ShiftForm, SalaryForm, ProblemForm
from .utils import admin_required, manager_required, employee_required

# -------------------
# Authentication
# -------------------
# views.py
from django.contrib import messages
from django.shortcuts import render, redirect
from .forms import UserRegisterForm

def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            role = form.cleaned_data['role']
            dept = form.cleaned_data['department']

            user.role = role
            user.save()

            # Assign managed_department if role=Manager
            if role == 'Manager' and dept:
                dept.manager = user
                dept.save()

            messages.success(request, 'Account created successfully! Please login.')
            return redirect('login')
    else:
        form = UserRegisterForm()
    return render(request, 'register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        if request.user.role == 'Admin':
            return redirect('admin_dashboard')
        if request.user.role == 'Manager':
            return redirect('manager_dashboard')
        return redirect('employee_dashboard')

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if user.role == 'Admin':
                return redirect('admin_dashboard')
            if user.role == 'Manager':
                return redirect('manager_dashboard')
            return redirect('employee_dashboard')
        else:
            messages.error(request, 'Invalid credentials.')
    else:
        form = LoginForm()
    return render(request, 'login.html', {'form': form})

@login_required
def logout_view(request):
    logout(request)
    messages.success(request, 'Logged out.')
    return redirect('login')

# -------------------
# Dashboards
# -------------------
@login_required
@admin_required
def admin_dashboard(request):
    total_dept = Department.objects.count()
    total_emp = CustomUser.objects.filter(role='Employee').count()
    total_mgr = CustomUser.objects.filter(role='Manager').count()
    pending_leaves = Leave.objects.filter(status='Pending').count()
    open_problems = Problem.objects.filter(status__in=['Pending','In Progress']).count()
    context = {
        'total_dept': total_dept,
        'total_emp': total_emp,
        'total_mgr': total_mgr,
        'pending_leaves': pending_leaves,
        'open_problems': open_problems,
    }
    return render(request, 'dashboards/admin_dashboard.html', context)

from collections import defaultdict
from datetime import date
from .models import Attendance, Leave

@login_required
def manager_dashboard(request):
    user = request.user
    dept = getattr(user, 'managed_department', None)
    employees = []
    todays_attendance = []
    pending_leaves = []
    attendance_map = {}

    if dept:
        employees = dept.members.all()
        todays_attendance = Attendance.objects.filter(user__department=dept, date=date.today())
        pending_leaves = Leave.objects.filter(user__department=dept, status='Pending')

        # Map user.id -> attendance object
        attendance_map = {att.user.id: att for att in todays_attendance}

    context = {
        'dept': dept,
        'employees': employees,
        'attendance_map': attendance_map,
        'pending_leaves': pending_leaves,
    }
    return render(request, 'dashboards/manager_dashboard.html', context)





@login_required
def employee_dashboard(request):
    user = request.user
    attendances = Attendance.objects.filter(user=user).order_by('-date')[:30]
    leaves = Leave.objects.filter(user=user).order_by('-applied_on')
    shifts = user.shifts.all()
    salary = getattr(user, 'salary', None)
    context = {'attendances':attendances,'leaves':leaves,'shifts':shifts,'salary':salary}
    return render(request, 'dashboards/employee_dashboard.html', context)

# -------------------
# Attendance
# -------------------


from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.db.models import Q
from django.utils import timezone

@login_required
def mark_attendance_manager(request, user_id):
    # Only managers or admins can use this
    if not request.user.is_manager() and not request.user.is_admin():
        messages.error(request, "You don't have permission to mark attendance for others.")
        return redirect('manager_dashboard')

    user = get_object_or_404(CustomUser, id=user_id)
    today = timezone.localdate()

    # Check if already marked
    if Attendance.objects.filter(user=user, date=today).exists():
        messages.warning(request, f'Attendance already marked for {user.get_full_name() or user.username}.')
        return redirect('manager_dashboard')

    if request.method == 'POST':
        form = AttendanceForm(request.POST)
        if form.is_valid():
            att = form.save(commit=False)
            att.user = user
            att.date = today
            att.marked_by = request.user
            att.marked_at = timezone.now()
            att.save()
            messages.success(request, f'Attendance marked for {user.get_full_name() or user.username}.')
            return redirect('manager_dashboard')
    else:
        form = AttendanceForm()
        form.fields['shift'].queryset = Shift.objects.filter(Q(department__isnull=True) | Q(department=user.department))

    return render(request, 'attendance/mark_attendance.html', {'form': form, 'marking_user': user})


@login_required
def attendance_list(request):
    user = request.user
    if user.role == 'Admin':
        records = Attendance.objects.select_related('user','shift').order_by('-date')
    elif user.role == 'Manager':
        dept = getattr(user, 'managed_department', None)
        records = Attendance.objects.filter(user__department=dept).order_by('-date')
    else:
        records = Attendance.objects.filter(user=user).order_by('-date')
    return render(request, 'attendance/attendance_list.html', {'records':records})


@login_required
def mark_attendance(request, user_id=None):
    # Determine which user we are marking for
    if user_id:
        # Only managers or admins can mark for others
        if not request.user.is_manager() and not request.user.is_admin():
            messages.error(request, "You don't have permission to mark attendance for others.")
            return redirect('manager_dashboard')
        user = get_object_or_404(CustomUser, id=user_id)
    else:
        user = request.user

    today = timezone.localdate()

    # Already marked check
    if Attendance.objects.filter(user=user, date=today).exists():
        messages.warning(request, f'Attendance already marked for {user.get_full_name() or user.username}.')
        return redirect('employee_dashboard' if user == request.user and user.role=='Employee' else 'manager_dashboard')

    if request.method == 'POST':
        form = AttendanceForm(request.POST)
        if form.is_valid():
            att = form.save(commit=False)
            att.user = user
            att.date = today
            att.marked_by = request.user
            att.marked_at = timezone.now()
            att.save()
            messages.success(request, f'Attendance marked for {user.get_full_name() or user.username}.')
            return redirect('employee_dashboard' if user == request.user and user.role=='Employee' else 'manager_dashboard')
    else:
        form = AttendanceForm()
        # Limit shift choices to user's department or global shifts
        form.fields['shift'].queryset = Shift.objects.filter(Q(department__isnull=True) | Q(department=user.department))

    return render(request, 'attendance/mark_attendance.html', {'form': form, 'marking_user': user})


# -------------------
# Leaves
# -------------------
@login_required
def leave_apply(request):
    if request.method == 'POST':
        form = LeaveForm(request.POST)
        if form.is_valid():
            leave = form.save(commit=False)
            leave.user = request.user
            if request.user.role == 'Manager':
                leave.applied_by_manager = True
            leave.save()
            messages.success(request, 'Leave applied successfully.')
            return redirect('employee_dashboard' if request.user.role=='Employee' else 'manager_dashboard')
    else:
        form = LeaveForm()
    return render(request, 'leaves/leave_form.html', {'form':form})

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Leave

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Leave

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Leave
# Example for leave_list
@login_required
def leave_list(request):
    user = request.user

    if user.role == 'Admin':
        leaves = Leave.objects.all().order_by('-applied_on')

    elif user.role == 'Manager':
        # Safe access to managed_department
        dept = getattr(user, 'managed_department', None)
        if dept:
            leaves = Leave.objects.filter(user__department=dept).order_by('-applied_on')
        else:
            leaves = Leave.objects.none()  # manager has no department assigned yet

    else:  # Employee
        leaves = Leave.objects.filter(user=user).order_by('-applied_on')

    return render(request, 'leaves/leave_list.html', {'leaves': leaves})


CustomUser 
@login_required
def leave_approve_reject(request, pk):
    leave = get_object_or_404(Leave, pk=pk)
    user = request.user
    # manager can approve employees of their dept, admin can approve managers
    allowed = False
    if user.role == 'Manager' and leave.user.department == user.managed_department and not leave.applied_by_manager:
        allowed = True
    if user.role == 'Admin' and leave.applied_by_manager:
        allowed = True
    if not allowed:
        messages.error(request, 'Permission denied.')
        return redirect('leave_list')
    if request.method == 'POST':
        action = request.POST.get('action')
        leave.status = 'Approved' if action == 'approve' else 'Rejected'
        leave.save()
        messages.success(request, f'Leave {leave.status}.')
        return redirect('leave_list')
    return render(request, 'leaves/leave_form.html', {'leave':leave})

# -------------------
# Shifts
@login_required
def shift_list(request):
    user = request.user
    if user.role == 'Admin':
        shifts = Shift.objects.all()
    elif user.role == 'Manager':
        dept = getattr(user, 'managed_department', None)
        if dept:
            shifts = Shift.objects.filter(department=dept)
        else:
            shifts = Shift.objects.none()
    else:
        shifts = Shift.objects.filter(assigned_users=user)
    return render(request, 'shifts/shift_list.html', {'shifts': shifts})

@login_required
def shift_add(request):
    user = request.user

    if user.role == 'Admin':
        dept_queryset = Department.objects.all()
    elif user.role == 'Manager':
        # Safely get managed department
        dept = getattr(user, 'managed_department', None)
        if not dept:
            messages.error(request, "You are not assigned to any department yet.")
            return redirect('shift_list')
        dept_queryset = Department.objects.filter(id=dept.id)
    else:
        messages.error(request, "You do not have permission to add shifts.")
        return redirect('shift_list')

    if request.method == 'POST':
        form = ShiftForm(request.POST)
        if form.is_valid():
            shift = form.save(commit=False)
            # If manager, force department to their own
            if user.role == 'Manager':
                shift.department = dept
            shift.save()
            form.save_m2m()
            messages.success(request, "Shift added successfully.")
            return redirect('shift_list')
    else:
        form = ShiftForm()
        # Limit department choices for manager
        if user.role == 'Manager':
            form.fields['department'].queryset = dept_queryset

    return render(request, 'shifts/shift_form.html', {'form': form})

@login_required
def shift_delete(request, pk):
    shift = get_object_or_404(Shift, pk=pk)
    if request.user.role == 'Manager' and shift.department != request.user.managed_department:
        messages.error(request, 'Permission denied.')
        return redirect('shift_list')
    shift.delete()
    messages.success(request, 'Shift deleted.')
    return redirect('shift_list')

# -------------------
# Salary
# -------------------
@login_required
def salary_list(request):
    user = request.user
    if user.role == 'Admin':
        salaries = Salary.objects.all()
    elif user.role == 'Manager':
        dept = getattr(user, 'managed_department', None)
        if dept:
            salaries = Salary.objects.filter(user__department=dept)
        else:
            salaries = Salary.objects.none()
    else:
        salaries = Salary.objects.filter(user=user)
    return render(request, 'salary/salary_list.html', {'salaries': salaries})

@login_required
@admin_required
def salary_add(request):
    if request.method == 'POST':
        form = SalaryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Salary saved.')
            return redirect('salary_list')
    else:
        form = SalaryForm()
    return render(request, 'salary/salary_form.html', {'form':form})

# -------------------
# Problems
@login_required
def problem_list(request):
    user = request.user

    if user.role == 'Admin':
        # Admin can see all problems
        problems = Problem.objects.all().order_by('-created_at')
    elif user.role == 'Manager':
        # Manager can see problems reported by employees in their department
        dept = getattr(user, 'managed_department', None)
        if dept:
            problems = Problem.objects.filter(reported_by__department=dept).order_by('-created_at')
        else:
            problems = Problem.objects.none()
    else:
        # Regular employee sees only their reported problems
        problems = Problem.objects.filter(reported_by=user).order_by('-created_at')

    return render(request, 'problems/problem_list.html', {'problems': problems})


@login_required
def problem_report(request):
    if request.method == 'POST':
        form = ProblemForm(request.POST)
        if form.is_valid():
            p = form.save(commit=False)
            p.reported_by = request.user
            p.save()
            messages.success(request, 'Problem reported.')
            return redirect('problem_list')
    else:
        form = ProblemForm()
    return render(request, 'problems/problem_form.html', {'form':form})

@login_required
def problem_update(request, pk):
    p = get_object_or_404(Problem, pk=pk)
    if request.user.role not in ('Admin','Manager'):
        messages.error(request, 'Permission denied.')
        return redirect('problem_list')
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'inprogress':
            p.status = 'In Progress'
        elif action == 'resolve':
            p.status = 'Resolved'
            p.resolved_by = request.user
        p.save()
        messages.success(request, 'Problem updated.')
        return redirect('problem_list')
    return render(request, 'problems/problem_form.html', {'problem':p})











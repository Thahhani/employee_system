from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('', views.login_view, name='login'),
    path('register/', views.register, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Dashboards
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('manager-dashboard/', views.manager_dashboard, name='manager_dashboard'),
    path('employee-dashboard/', views.employee_dashboard, name='employee_dashboard'),

    # Attendance
    # urls.py
        # Self marking (employee)
    path('attendance/mark/', views.mark_attendance, name='mark_attendance'),

    # Manager marking for others
    path('attendance/mark/<int:user_id>/', views.mark_attendance, name='mark_attendance_for_user'),



    path('attendance/list/', views.attendance_list, name='attendance_list'),

    # Leaves
    path('leaves/', views.leave_list, name='leave_list'),
    path('leaves/apply/', views.leave_apply, name='leave_apply'),
    path('leaves/approve/<int:pk>/', views.leave_approve_reject, name='leave_approve'),
    path('leaves/reject/<int:pk>/', views.leave_approve_reject, name='leave_reject'),

    # Shifts
    path('shifts/', views.shift_list, name='shift_list'),
    path('shifts/add/', views.shift_add, name='shift_add'),
    path('shifts/edit/<int:pk>/', views.shift_add, name='shift_edit'),
    path('shifts/delete/<int:pk>/', views.shift_delete, name='shift_delete'),

    # Salary
    path('salary/', views.salary_list, name='salary_list'),
    path('salary/add/', views.salary_add, name='salary_add'),

    # Problems
    path('problems/', views.problem_list, name='problem_list'),
    path('problems/report/', views.problem_report, name='problem_report'),
    path('problems/update/<int:pk>/', views.problem_update, name='problem_update'),
]

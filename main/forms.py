from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import CustomUser, Attendance, Leave, Shift, Salary, Problem

# forms.py
from django import forms
from .models import CustomUser, Department
from django.contrib.auth.forms import UserCreationForm

class UserRegisterForm(UserCreationForm):
    ROLE_CHOICES = (
        ('Manager', 'Manager'),
        ('Employee', 'Employee'),
    )
    role = forms.ChoiceField(choices=ROLE_CHOICES)
    department = forms.ModelChoiceField(queryset=Department.objects.all(), required=False)

    class Meta:
        model = CustomUser
        fields = ['username', 'first_name', 'last_name', 'email', 'role', 'department', 'password1', 'password2']


class LoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'class':'form-control'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class':'form-control'}))

class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ['status','shift']
        widgets = {
            'status': forms.Select(attrs={'class':'form-select'}),
            'shift': forms.Select(attrs={'class':'form-select'}),
        }

class LeaveForm(forms.ModelForm):
    class Meta:
        model = Leave
        fields = ['start_date','end_date','reason']
        widgets = {
            'start_date': forms.DateInput(attrs={'type':'date','class':'form-control'}),
            'end_date': forms.DateInput(attrs={'type':'date','class':'form-control'}),
            'reason': forms.Textarea(attrs={'class':'form-control','rows':3}),
        }

class ShiftForm(forms.ModelForm):
    assigned_users = forms.ModelMultipleChoiceField(
        queryset=CustomUser.objects.filter(role__in=['Manager','Employee']),
        required=False,
        widget=forms.SelectMultiple(attrs={'class':'form-select'})
    )
    class Meta:
        model = Shift
        fields = ['name','start_time','end_time','department','assigned_users']
        widgets = {
            'name': forms.TextInput(attrs={'class':'form-control'}),
            'start_time': forms.TimeInput(attrs={'type':'time','class':'form-control'}),
            'end_time': forms.TimeInput(attrs={'type':'time','class':'form-control'}),
            'department': forms.Select(attrs={'class':'form-select'}),
        }

class SalaryForm(forms.ModelForm):
    class Meta:
        model = Salary
        fields = ['user','amount']
        widgets = {
            'user': forms.Select(attrs={'class':'form-select'}),
            'amount': forms.NumberInput(attrs={'class':'form-control'}),
        }

class ProblemForm(forms.ModelForm):
    class Meta:
        model = Problem
        fields = ['description']
        widgets = {
            'description': forms.Textarea(attrs={'class':'form-control','rows':3}),
        }

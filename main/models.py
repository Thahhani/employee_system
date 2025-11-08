from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from django.conf import settings

class CustomUser(AbstractUser):
    ROLE_CHOICES = [('Admin','Admin'),('Manager','Manager'),('Employee','Employee')]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='Employee')
    department = models.ForeignKey('Department', on_delete=models.SET_NULL, null=True, blank=True, related_name='members')

    def is_admin(self): return self.role == 'Admin'
    def is_manager(self): return self.role == 'Manager'
    def is_employee(self): return self.role == 'Employee'

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.role})"

class Department(models.Model):
    name = models.CharField(max_length=120, unique=True)
    manager = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='managed_department')

    def __str__(self):
        return self.name

class Shift(models.Model):
    name = models.CharField(max_length=120)
    start_time = models.TimeField()
    end_time = models.TimeField()
    department = models.ForeignKey(Department, on_delete=models.CASCADE, null=True, blank=True, related_name='shifts')
    assigned_users = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='shifts')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_shifts')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['department__name','start_time']

    def __str__(self):
        dept = self.department.name if self.department else 'Global'
        return f"{self.name} ({dept})"

class Attendance(models.Model):
    STATUS_CHOICES = [('Present','Present'),('Absent','Absent')]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField(default=timezone.localdate)
    shift = models.ForeignKey(Shift, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Present')
    marked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='marked_attendances')
    time_in = models.TimeField(null=True, blank=True)
    time_out = models.TimeField(null=True, blank=True)
    marked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user','date')
        ordering = ['-date']

    def __str__(self):
        return f"{self.user.username} - {self.date} - {self.status}"

class Leave(models.Model):
    STATUS_CHOICES = [('Pending','Pending'),('Approved','Approved'),('Rejected','Rejected')]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='leaves')
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Pending')
    applied_by_manager = models.BooleanField(default=False)
    applied_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-applied_on']

    def __str__(self):
        return f"{self.user.username} ({self.start_date} to {self.end_date}) - {self.status}"

class Salary(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='salary')
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.amount}"

class Problem(models.Model):
    STATUS_CHOICES = [('Pending','Pending'),('In Progress','In Progress'),('Resolved','Resolved')]
    reported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reported_problems')
    description = models.TextField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='Pending')
    forwarded_to_admin = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_problems')

    def __str__(self):
        return f"{self.reported_by.username} - {self.status}"

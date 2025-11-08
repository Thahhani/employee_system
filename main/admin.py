from django.contrib import admin

# Register your models here.
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Department, Shift, Attendance, Leave, Salary, Problem

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (('Role & Department', {'fields':('role','department')}),)
    list_display = ('username','email','role','is_staff','is_active')

admin.site.register(Department)
admin.site.register(Shift)
admin.site.register(Attendance)
admin.site.register(Leave)
admin.site.register(Salary)
admin.site.register(Problem)

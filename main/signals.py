from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import CustomUser, Salary

@receiver(post_save, sender=CustomUser)
def create_salary_for_employee(sender, instance, created, **kwargs):
    if created and instance.role == 'Employee':
        Salary.objects.create(user=instance, amount=0.00)

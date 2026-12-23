from django.db import models
from django.core.validators import MinValueValidator

class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    min_staff_present = models.PositiveIntegerField(default=1, validators=[MinValueValidator(0)])

    def __str__(self):
        return self.name

class Employee(models.Model):
    name = models.CharField(max_length=120)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="employees")
    annual_leave_quota = models.PositiveIntegerField(default=20)
    joining_date = models.DateField()

    def __str__(self):
        return self.name

class LeaveRequest(models.Model):
    LEAVE_TYPES = [
        ("annual", "Annual"),
        ("sick", "Sick"),
        ("unpaid", "Unpaid"),
    ]
    STATUSES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="leave_requests")
    leave_type = models.CharField(max_length=10, choices=LEAVE_TYPES)
    start_date = models.DateField()
    end_date = models.DateField()
    working_days = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=10, choices=STATUSES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.employee} - {self.start_date} to {self.end_date} ({self.status})"

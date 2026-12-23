from django.contrib import admin
from .models import Department, Employee, LeaveRequest

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "min_staff_present")

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("name", "department", "annual_leave_quota", "joining_date")
    list_filter = ("department",)
    search_fields = ("name",)

@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ("employee", "leave_type", "start_date", "end_date", "working_days", "status")
    list_filter = ("leave_type", "status", "employee__department")
    actions = ["approve_selected", "reject_selected"]

    @admin.action(description="Approve selected leave requests")
    def approve_selected(self, request, queryset):
        queryset.update(status="approved")

    @admin.action(description="Reject selected leave requests")
    def reject_selected(self, request, queryset):
        queryset.update(status="rejected")

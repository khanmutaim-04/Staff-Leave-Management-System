from datetime import date, timedelta
from django.contrib import messages
from django.db import transaction
from django.shortcuts import render, redirect
from .forms import LeaveRequestForm
from .models import Department, Employee, LeaveRequest
from .services import HolidayAPIError, fetch_public_holidays

def dashboard(request):
    today = date.today()
    try:
        holiday_items = fetch_public_holidays(today.year)
        holiday_dates = {date.fromisoformat(item["date"]): item for item in holiday_items}
        today_holiday = holiday_dates.get(today)
        upcoming = [
            {"date": day, "name": item["name"], "days_remaining": (day - today).days}
            for day, item in sorted(holiday_dates.items()) if day > today
        ][:3]
        holiday_error = ""
    except HolidayAPIError as exc:
        today_holiday, upcoming, holiday_error = None, [], str(exc)

    employees_on_leave = LeaveRequest.objects.filter(
        status="approved", start_date__lte=today, end_date__gte=today
    ).select_related("employee", "employee__department")

    quota_rows = []
    for employee in Employee.objects.select_related("department").all():
        used = sum(
            leave.working_days for leave in LeaveRequest.objects.filter(
                employee=employee, leave_type="annual", status="approved",
                start_date__year=today.year
            )
        )
        quota_rows.append({
            "employee": employee,
            "remaining": max(0, employee.annual_leave_quota - used),
        })

    warnings = []
    try:
        for offset in range(7):
            day = today + timedelta(days=offset)
            for department in Department.objects.all():
                absent = LeaveRequest.objects.filter(
                    employee__department=department, status="approved",
                    start_date__lte=day, end_date__gte=day
                ).values("employee_id").distinct().count()
                present = department.employees.count() - absent
                if present < department.min_staff_present:
                    warnings.append({
                        "department": department, "date": day,
                        "present": present, "minimum": department.min_staff_present,
                    })
    except Exception:
        # Dashboard still renders if there are no configured departments/employees.
        pass

    form = LeaveRequestForm()
    if request.method == "POST":
        form = LeaveRequestForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            messages.success(request, "Leave request submitted successfully and is pending approval.")
            return redirect("dashboard")
        messages.error(request, "Please review the leave request form errors.")

    context = {
        "today": today, "today_holiday": today_holiday, "upcoming_holidays": upcoming,
        "holiday_error": holiday_error, "employees_on_leave": employees_on_leave,
        "quota_rows": quota_rows, "coverage_warnings": warnings,
        "form": form, "recent_requests": LeaveRequest.objects.select_related("employee", "employee__department")[:10],
    }
    return render(request, "leave_management/dashboard.html", context)

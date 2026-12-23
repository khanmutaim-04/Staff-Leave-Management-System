from datetime import date, timedelta
from django import forms
from django.db.models import Q
from .models import LeaveRequest
from .services import (
    HolidayAPIError, holidays_for_period, calculate_working_days,
    validate_leave_dates, annual_days_for_year
)

class LeaveRequestForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ["employee", "leave_type", "start_date", "end_date"]
        widgets = {
            "employee": forms.Select(attrs={"class": "form-select"}),
            "leave_type": forms.Select(attrs={"class": "form-select"}),
            "start_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "end_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        }

    def clean(self):
        cleaned = super().clean()
        employee = cleaned.get("employee")
        leave_type = cleaned.get("leave_type")
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if not all([employee, leave_type, start, end]):
            return cleaned

        if start > end:
            raise forms.ValidationError("Start date must be on or before end date.")
        if start < employee.joining_date:
            raise forms.ValidationError("Leave cannot be before the employee's joining date.")

        # The lab requires a live API response; API failure must reject the request.
        try:
            holidays = holidays_for_period(start, end)
            validate_leave_dates(start, end, holidays)
            working_days = calculate_working_days(start, end, holidays)
        except HolidayAPIError as exc:
            raise forms.ValidationError(f"Leave rejected because holiday data is unavailable: {exc}")
        except ValueError as exc:
            raise forms.ValidationError(str(exc))

        if working_days <= 0:
            raise forms.ValidationError("Selected period contains no working days.")

        if leave_type == "annual":
            if working_days > 5:
                required_notice = 14
            else:
                required_notice = 2
            notice_days = (start - date.today()).days
            if notice_days < required_notice:
                raise forms.ValidationError(
                    f"Annual leave requires at least {required_notice} days' notice for {working_days} working day(s)."
                )

            # Calculate each calendar year's approved annual usage independently.
            approved = LeaveRequest.objects.filter(
                employee=employee, leave_type="annual", status="approved"
            )
            for year in range(start.year, end.year + 1):
                used = 0
                for old_leave in approved.filter(start_date__lte=date(year, 12, 31), end_date__gte=date(year, 1, 1)):
                    try:
                        used += annual_days_for_year(old_leave, year)
                    except HolidayAPIError as exc:
                        raise forms.ValidationError(f"Cannot verify annual leave quota: {exc}")
                requested_start = max(start, date(year, 1, 1))
                requested_end = min(end, date(year, 12, 31))
                requested_holidays = holidays_for_period(requested_start, requested_end)
                requested_in_year = calculate_working_days(requested_start, requested_end, requested_holidays)
                remaining = employee.annual_leave_quota - used
                if requested_in_year > remaining:
                    raise forms.ValidationError(
                        f"Annual leave quota exceeded for {year}. Remaining: {remaining} working day(s)."
                    )

        # Inclusive overlap: startA <= endB and startB <= endA.
        overlap = LeaveRequest.objects.filter(
            employee=employee, status="approved",
            start_date__lte=end, end_date__gte=start
        )
        if overlap.exists():
            raise forms.ValidationError("This employee already has approved leave overlapping these dates.")

        # Department coverage is checked on every calendar day in the requested range.
        department_employees = list(employee.department.employees.all())
        current = start
        while current <= end:
            already_absent_ids = set(
                LeaveRequest.objects.filter(
                    employee__department=employee.department,
                    status="approved",
                    start_date__lte=current,
                    end_date__gte=current,
                ).values_list("employee_id", flat=True)
            )
            already_absent_ids.add(employee.id)  # The applicant will also be absent.
            present_count = sum(1 for person in department_employees if person.id not in already_absent_ids)
            if present_count < employee.department.min_staff_present:
                raise forms.ValidationError(
                    f"Department coverage would fall below the minimum on {current}. "
                    f"Required: {employee.department.min_staff_present}; present: {present_count}."
                )
            current += timedelta(days=1)

        cleaned["working_days"] = working_days
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.working_days = self.cleaned_data["working_days"]
        if commit:
            instance.save()
        return instance

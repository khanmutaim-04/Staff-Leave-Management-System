STAFF LEAVE MANAGEMENT SYSTEM - WEB APPLICATION DEVELOPMENT MID LAB

This Django project implements the requirements in the uploaded Mid Lab Sessional paper:
- Department, Employee and LeaveRequest models
- Nager.Date public holiday API integration (no API key)
- Cross-calendar-year holiday retrieval
- Working-day calculation excluding Saturdays, Sundays and public holidays
- Start/end weekend and public holiday validation
- Long-weekend maximum 3 working-day rule
- Annual leave notice: 14 days for more than 5 working days, otherwise 2 days
- Sick leave has no notice rule
- API failure rejects leave submission
- Annual leave quota check, inclusive overlap validation and department coverage check
- Dashboard with today's holiday, next 3 holidays, employees on leave, remaining annual quota and next-7-day coverage warnings
- Django admin to create departments/employees and approve/reject requests

RUN ON WINDOWS / VS CODE:
1. Extract ZIP and open Staff_Leave_Management_Completed folder in VS Code.
2. Open terminal.
3. Create virtual environment:
   python -m venv venv
4. Activate:
   .\venv\Scripts\Activate.ps1
   If blocked, run:
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   then activate again.
5. Install:
   pip install -r requirements.txt
6. Create tables:
   python manage.py makemigrations leave_management
   python manage.py migrate
7. Create admin login:
   python manage.py createsuperuser
8. Run:
   python manage.py runserver
9. Open:
   http://127.0.0.1:8000/
   Admin: http://127.0.0.1:8000/admin/

IMPORTANT INITIAL DATA:
- Open /admin/ and sign in.
- Add Departments first. Set min_staff_present for each department.
- Add Employees and assign each to a department; set joining date and annual quota.
- Return to dashboard and submit leave requests.
- Requests are initially PENDING.
- In Admin > Leave requests, select requests and use "Approve selected leave requests" or "Reject selected leave requests".
- The dashboard updates approved leave and coverage calculations.

PUBLIC HOLIDAY COUNTRY:
The lab sheet gives GB as its sample endpoint. This project defaults to GB so the example works as supplied.
To use Pakistan, in PowerShell before running the server:
   $env:NAGER_COUNTRY_CODE="PK"
   python manage.py runserver
Or change NAGER_COUNTRY_CODE in staff_leave_project/settings.py.
Use a valid ISO two-letter country code supported by Nager.Date.

RULE IMPLEMENTATION NOTES:
- The date interval is inclusive.
- Working days are weekdays excluding API holiday dates.
- The long-weekend check treats a start date immediately after a public holiday and an end date immediately before a public holiday as the boundary cases.
- Annual quota is checked separately for each calendar year touched by a request. Approved annual leave days are recalculated against that year's holiday calendar.
- Department presence is checked for every calendar date in the requested interval. Approved leave and the applicant are counted as absent.
- The live API is called during validation. If it cannot be reached or returns invalid data, the form rejects the request as required.

LIMITATIONS / DEPLOYMENT:
This is an educational lab project with DEBUG=True and a development SECRET_KEY. Do not deploy publicly without changing production settings, adding authentication/permissions and using a production server.
Bootstrap is loaded from CDN, so internet is needed for the styling and modal JavaScript.

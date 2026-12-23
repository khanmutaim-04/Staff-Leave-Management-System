import json
from datetime import date, timedelta
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from django.conf import settings

class HolidayAPIError(Exception):
    """Raised when the live public-holiday API cannot be reached or parsed."""

def fetch_public_holidays(year):
    country = getattr(settings, "NAGER_COUNTRY_CODE", "GB")
    url = f"https://date.nager.at/api/v3/PublicHolidays/{year}/{country}"
    request = Request(url, headers={"User-Agent": "Django-Staff-Leave-Lab/1.0"})
    try:
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, list):
            raise HolidayAPIError("Holiday API returned an unexpected response.")
        # Keep the fields specified in the lab manual.
        return [
            {"date": item["date"], "name": item["name"], "global": item.get("global", False)}
            for item in payload
            if "date" in item and "name" in item
        ]
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError) as exc:
        raise HolidayAPIError(f"Could not retrieve public holidays for {year}: {exc}") from exc

def holidays_for_period(start_date, end_date):
    holidays = {}
    for year in range(start_date.year, end_date.year + 1):
        for item in fetch_public_holidays(year):
            holiday_date = date.fromisoformat(item["date"])
            holidays[holiday_date] = item
    return holidays

def is_weekend(day):
    return day.weekday() >= 5

def calculate_working_days(start_date, end_date, holidays):
    count = 0
    current = start_date
    while current <= end_date:
        if not is_weekend(current) and current not in holidays:
            count += 1
        current += timedelta(days=1)
    return count

def validate_leave_dates(start_date, end_date, holidays):
    if start_date > end_date:
        raise ValueError("Start date must be on or before end date.")
    if is_weekend(start_date) or start_date in holidays:
        raise ValueError("Leave cannot start on a weekend or public holiday.")
    if is_weekend(end_date) or end_date in holidays:
        raise ValueError("Leave cannot end on a weekend or public holiday.")

    # A day immediately after a holiday is the first working day after it;
    # a day immediately before a holiday is the last working day before it.
    if start_date - timedelta(days=1) in holidays:
        if calculate_working_days(start_date, end_date, holidays) > 3:
            raise ValueError("Long-weekend rule: leave starting just after a public holiday is limited to 3 working days.")
    if end_date + timedelta(days=1) in holidays:
        if calculate_working_days(start_date, end_date, holidays) > 3:
            raise ValueError("Long-weekend rule: leave ending just before a public holiday is limited to 3 working days.")

def annual_days_for_year(leave, year):
    """Count working days of an approved annual leave that fall in one calendar year."""
    start = max(leave.start_date, date(year, 1, 1))
    end = min(leave.end_date, date(year, 12, 31))
    if start > end:
        return 0
    holidays = holidays_for_period(start, end)
    return calculate_working_days(start, end, holidays)

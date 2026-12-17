import datetime

from django.conf import settings
from .models import LeaveRequest


def working_days(start, end):
    """Return a list of the working days between start and end (both included)."""
    days = []
    day = start
    while day <= end:
        # weekday(): Monday = 0 ... Sunday = 6
        if day.weekday() not in settings.WEEKEND_DAYS:
            days.append(day)
        day += datetime.timedelta(days=1)   # next day
    return days


def days_by_type(employee, year, status):
    """Count working days per leave type, for leaves with this status.
    Example result: {"SICK": 3, "CASUAL": 0, "ANNUAL": 5, "UNPAID": 0}
    """
    totals = {code: 0 for code, label in LeaveRequest.TYPE_CHOICES}
    leaves = LeaveRequest.objects.filter(
        employee=employee,
        status=status,
        start_date__lte=datetime.date(year, 12, 31),
        end_date__gte=datetime.date(year, 1, 1),
    )
    for leave in leaves:
        start = max(leave.start_date, datetime.date(year, 1, 1))
        end = min(leave.end_date, datetime.date(year, 12, 31))
        totals[leave.leave_type] += len(working_days(start, end))
    return totals


def get_leave_balance(employee, year):
    """Return the balance for each limited leave type."""
    approved = days_by_type(employee, year, "APPROVED")
    pending = days_by_type(employee, year, "PENDING")

    balance = []
    for leave_type, allowed in settings.LEAVE_ALLOWANCE.items():
        balance.append({
            "leave_type": leave_type,
            "allowed": allowed,
            "used": approved[leave_type],
            "pending": pending[leave_type],
            "remaining": allowed - approved[leave_type] - pending[leave_type],
        })
    return balance
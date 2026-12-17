from django.db import models
from django.db.models import F, Q
from employees.models import Employee


class Attendance(models.Model):
    STATUS_CHOICES = [
        ("PRESENT", "Present"),
        ("LATE", "Late"),
        ("ABSENT", "Absent"),
        ("HALF_DAY", "Half day"),
        ("ON_LEAVE", "On leave"),
    ]

    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="attendances"
    )
    date = models.DateField()
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PRESENT")
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # One row per employee per day
        unique_together = ["employee", "date"]
        # Newest dates first
        ordering = ["-date"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(check_in__isnull=True)
                    | Q(check_out__isnull=True)
                    | Q(check_out__gte=F("check_in"))
                ),
                name="attendance_checkout_after_checkin",
            ),
        ]

    def __str__(self):
        return f"{self.employee} - {self.date}"

# Create your models here.

import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models.functions import Lower

from departments.models import Department
from positions.models import Position


class Employee(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        INACTIVE = "INACTIVE", "Inactive"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="employee"
    )
    employee_id = models.CharField(
        max_length=50, unique=True, default=uuid.uuid4, editable=False
    )
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    joining_date = models.DateField()
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name="employees"
    )
    position = models.ForeignKey(
        Position, on_delete=models.PROTECT, related_name="employees"
    )
    salary = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.ACTIVE
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(salary__gte=0),
                name="employee_salary_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["ACTIVE", "INACTIVE"]),
                name="employee_status_valid",
            ),
            models.UniqueConstraint(
                Lower("employee_id"), name="employee_id_ci_uniq"
            ),
        ]

    @property
    def is_active(self):
        return self.status == self.Status.ACTIVE

    def clean(self):
        super().clean()
        if self.position_id and self.department_id:
            if self.position.department_id != self.department_id:
                raise ValidationError(
                    {"position": "Position must belong to the selected department."}
                )
        if self.salary is not None and self.salary < 0:
            raise ValidationError({"salary": "Salary must be non-negative."})
        if (
            self.date_of_birth is not None
            and self.joining_date is not None
            and self.joining_date <= self.date_of_birth
        ):
            raise ValidationError(
                {"joining_date": "Joining date must be after date of birth."}
            )

    def save(self, *args, **kwargs):
        with transaction.atomic():
            self.clean()
            super().save(*args, **kwargs)
            if self.status == self.Status.INACTIVE:
                user = self.user
                if user.is_active:
                    user.is_active = False
                    user.save(update_fields=["is_active"])

    def __str__(self):
        return f"{self.employee_id} - {self.user.username}"

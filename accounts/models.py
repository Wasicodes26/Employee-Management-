from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower
from .managers import UserManager


class User(AbstractUser):
    objects = UserManager()

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        EMPLOYEE = "EMPLOYEE", "Employee"

    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.EMPLOYEE,
    )

    class Meta:
        verbose_name = "user"
        verbose_name_plural = "users"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=["ADMIN", "EMPLOYEE"]),
                name="user_role_valid",
            ),
            models.UniqueConstraint(Lower("username"), name="user_username_ci_uniq"),
            models.UniqueConstraint(Lower("email"), name="user_email_ci_uniq"),
        ]

    def __str__(self):
        return self.email

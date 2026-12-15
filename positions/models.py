from django.db import models
from django.db.models.functions import Lower
from departments.models import Department


class Position(models.Model):
    title = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    # Each position belongs to one department.
    # related_name lets us write department.positions.all() later.
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name="positions"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("title"),
                "department",
                name="position_title_department_ci_uniq",
            ),
        ]

    def __str__(self):
        return f"{self.title} ({self.department.name})"

# Create your models here.

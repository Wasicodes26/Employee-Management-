from django.db import models
from departments.models import Department


class Position(models.Model):
    title = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    # Each position belongs to one department.
    # related_name lets us write department.positions.all() later.
    department = models.ForeignKey(
        Department, on_delete=models.CASCADE, related_name="positions"
    )

    def __str__(self):
        return f"{self.title} ({self.department.name})"

# Create your models here.

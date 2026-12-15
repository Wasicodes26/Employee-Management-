from django.db import models
from django.db.models.functions import Lower

class Department(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("name"), name="department_name_ci_uniq"),
        ]

    def __str__(self):
        return self.name

    

# Create your models here.

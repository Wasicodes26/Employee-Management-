from rest_framework import serializers
from .models import Department


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name", "description", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Department name is required.")
        departments = Department.objects.filter(name__iexact=name)
        if self.instance is not None:
            departments = departments.exclude(pk=self.instance.pk)
        if departments.exists():
            raise serializers.ValidationError(
                "A department with this name already exists."
            )
        return name
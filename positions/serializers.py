from rest_framework import serializers
from .models import Position


class PositionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Position
        fields = [
            "id", "title", "description", "department", "created_at", "updated_at"
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        title = attrs.get("title", getattr(self.instance, "title", ""))
        department = attrs.get(
            "department", getattr(self.instance, "department", None)
        )
        title = title.strip()
        if not title:
            raise serializers.ValidationError(
                {"title": "Position title is required."}
            )
        matches = Position.objects.filter(
            title__iexact=title, department=department
        )
        if self.instance is not None:
            matches = matches.exclude(pk=self.instance.pk)
        if matches.exists():
            raise serializers.ValidationError(
                {"title": "This title already exists in the selected department."}
            )
        attrs["title"] = title
        return attrs
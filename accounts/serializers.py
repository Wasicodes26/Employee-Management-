from django.contrib.auth import get_user_model, password_validation
from rest_framework import serializers

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)   # was password2

    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name",
                  "password", "confirm_password"]                # was password2
        extra_kwargs = {"email": {"required": True}}

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("This email is already used.")
        return value

    def validate(self, data):
        if data["password"] != data["confirm_password"]:         # was password2
            raise serializers.ValidationError(
                {"confirm_password": "The two passwords do not match."}
            )
        password_validation.validate_password(data["password"])
        return data

    def create(self, validated_data):
        validated_data.pop("confirm_password")                   # was password2
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)

# Used by the admin to see registered people
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "date_joined"]
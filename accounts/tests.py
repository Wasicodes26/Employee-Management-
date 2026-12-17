from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class LoginResponseTests(APITestCase):
    def test_login_returns_tokens_without_nested_user_details(self):
        password = "Secure-password-248!"
        User.objects.create_user(
            username="login-user",
            email="login-user@example.com",
            password=password,
            role=User.Role.ADMIN,
        )

        response = self.client.post(
            "/api/auth/login/",
            {"email": "login-user@example.com", "password": password},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertNotIn("user", response.data)

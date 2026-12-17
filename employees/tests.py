import uuid
from datetime import date

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from drf_spectacular.generators import SchemaGenerator

from attendance.models import Attendance
from departments.models import Department
from leaves.models import LeaveRequest
from positions.models import Position
from .models import Employee

User = get_user_model()


class EmployeeAPITests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="Admin-password-938!",
            role=User.Role.ADMIN,
        )
        self.department = Department.objects.create(name="Engineering")
        self.position = Position.objects.create(
            title="Developer", department=self.department
        )
        self.payload = {
            "username": "john",
            "email": "john@example.com",
            "password": "Cobalt-mountain-827!",
            "first_name": "John",
            "last_name": "Smith",
            "phone": "03001234567",
            "address": "Lahore",
            "date_of_birth": "2000-05-15",
            "joining_date": "2026-01-01",
            "department": self.department.name,
            "position": self.position.title,
            "salary": "75000.00",
        }

    def create_employee(self, payload=None):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            "/api/employees/", payload or self.payload, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        return Employee.objects.select_related("user").get(
            employee_id=response.data["employee_id"]
        )

    def test_create_resolves_department_and_position_names(self):
        self.client.force_authenticate(self.admin)

        response = self.client.post(
            "/api/employees/", self.payload, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        employee = Employee.objects.select_related(
            "user", "department", "position"
        ).get()
        uuid.UUID(response.data["employee_id"])
        self.assertEqual(employee.employee_id, response.data["employee_id"])
        self.assertEqual(employee.department, self.department)
        self.assertEqual(employee.position, self.position)
        self.assertEqual(employee.user.role, User.Role.EMPLOYEE)
        self.assertTrue(employee.user.check_password(self.payload["password"]))
        self.assertNotEqual(employee.user.password, self.payload["password"])
        self.assertEqual(response.data["department"], "Engineering")
        self.assertEqual(response.data["position"], "Developer")
        self.assertNotIn("id", response.data)
        self.assertNotIn("salary", response.data)
        self.assertNotIn("password", response.data)

    def test_employee_endpoints_accept_uuid_employee_id(self):
        self.client.force_authenticate(self.admin)
        create_response = self.client.post(
            "/api/employees/", self.payload, format="json"
        )
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        employee_id = create_response.data["employee_id"]

        detail_response = self.client.get(f"/api/employees/{employee_id}/")
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_response.data["employee_id"], employee_id)

        attendance_response = self.client.get(
            f"/api/employees/{employee_id}/attendance/"
        )
        self.assertEqual(attendance_response.status_code, status.HTTP_200_OK)

        Attendance.objects.create(
            employee=Employee.objects.get(employee_id=employee_id),
            date=date(2026, 1, 1),
        )
        attendance_filter_response = self.client.get(
            f"/api/attendance/?employee={employee_id}"
        )
        self.assertEqual(attendance_filter_response.status_code, status.HTTP_200_OK)
        self.assertEqual(attendance_filter_response.data["count"], 1)

        LeaveRequest.objects.create(
            employee=Employee.objects.get(employee_id=employee_id),
            leave_type="CASUAL",
            start_date=date(2027, 1, 4),
            end_date=date(2027, 1, 4),
            reason="Personal",
        )
        leave_filter_response = self.client.get(
            f"/api/leaves/?employee={employee_id}"
        )
        self.assertEqual(leave_filter_response.status_code, status.HTTP_200_OK)
        self.assertEqual(leave_filter_response.data["count"], 1)

        deactivate_response = self.client.post(
            f"/api/employees/{employee_id}/deactivate/"
        )
        self.assertEqual(
            deactivate_response.status_code, status.HTTP_204_NO_CONTENT
        )
        self.assertEqual(
            Employee.objects.get(employee_id=employee_id).status,
            Employee.Status.INACTIVE,
        )

    def test_unknown_department_or_position_is_rejected_without_creating_user(self):
        self.client.force_authenticate(self.admin)
        before = User.objects.count()

        bad_department = {**self.payload, "department": "Unknown"}
        response = self.client.post(
            "/api/employees/", bad_department, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(User.objects.count(), before)

        bad_position = {**self.payload, "position": "Unknown"}
        response = self.client.post(
            "/api/employees/", bad_position, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(User.objects.count(), before)

    def test_position_title_is_resolved_within_the_selected_department(self):
        other_department = Department.objects.create(name="Research")
        Position.objects.create(title="Developer", department=other_department)
        self.client.force_authenticate(self.admin)

        response = self.client.post(
            "/api/employees/", self.payload, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        employee = Employee.objects.get()
        self.assertEqual(employee.department, self.department)
        self.assertEqual(employee.position, self.position)

    def test_joining_date_must_be_after_date_of_birth(self):
        self.client.force_authenticate(self.admin)
        invalid_payload = {**self.payload, "joining_date": "2000-05-15"}

        response = self.client.post(
            "/api/employees/", invalid_payload, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("joining_date", response.data)
        self.assertEqual(Employee.objects.count(), 0)

    def test_non_admin_cannot_create_employee(self):
        employee_user = User.objects.create_user(
            username="employee",
            email="employee@example.com",
            password="Employee-password-938!",
            role=User.Role.EMPLOYEE,
        )
        self.client.force_authenticate(employee_user)

        response = self.client.post(
            "/api/employees/", self.payload, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Employee.objects.count(), 0)

    def test_employee_can_put_and_patch_only_their_own_profile(self):
        employee = self.create_employee()
        other_employee = self.create_employee({
            **self.payload,
            "username": "jane",
            "email": "jane@example.com",
        })
        self.client.force_authenticate(employee.user)

        detail_response = self.client.get(
            f"/api/employees/{employee.employee_id}/"
        )
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_response.data["employee_id"], employee.employee_id)

        patch_response = self.client.patch(
            f"/api/employees/{employee.employee_id}/",
            {"phone": "03007654321"},
            format="json",
        )
        self.assertEqual(patch_response.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_response.data["phone"], "03007654321")
        self.assertNotIn("salary", patch_response.data)

        put_response = self.client.put(
            f"/api/employees/{employee.employee_id}/",
            {
                "first_name": "Updated",
                "last_name": "Employee",
                "phone": "03001112222",
                "address": "Karachi",
                "date_of_birth": "2000-05-15",
            },
            format="json",
        )
        self.assertEqual(put_response.status_code, status.HTTP_200_OK)

        other_response = self.client.patch(
            f"/api/employees/{other_employee.employee_id}/",
            {"phone": "03009998888"},
            format="json",
        )
        self.assertEqual(other_response.status_code, status.HTTP_404_NOT_FOUND)

        me_response = self.client.patch(
            "/api/employees/me/",
            {"phone": "03005556666"},
            format="json",
        )
        self.assertEqual(me_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_employee_cannot_update_admin_only_fields(self):
        employee = self.create_employee()
        self.client.force_authenticate(employee.user)

        response = self.client.patch(
            f"/api/employees/{employee.employee_id}/",
            {"salary": "90000.00"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        employee.refresh_from_db()
        self.assertEqual(str(employee.salary), "75000.00")

    def test_admin_can_patch_employee_through_detail_endpoint(self):
        employee = self.create_employee()
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f"/api/employees/{employee.employee_id}/",
            {"salary": "90000.00"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["salary"], "90000.00")

    def test_update_schema_documents_both_roles_on_one_detail_endpoint(self):
        schema = SchemaGenerator().get_schema(request=None, public=True)
        endpoint = schema["paths"]["/api/employees/{employee_id}/"]

        for method in ("put", "patch"):
            request_body = endpoint[method]["requestBody"]
            request_schema_ref = request_body["content"]["application/json"][
                "schema"
            ]["$ref"]
            request_schema_name = request_schema_ref.rsplit("/", 1)[-1]
            request_schema = schema["components"]["schemas"][request_schema_name]
            serializer_names = {
                branch["$ref"].rsplit("/", 1)[-1].replace("Patched", "", 1)
                for branch in request_schema["oneOf"]
            }
            self.assertEqual(
                serializer_names,
                {"Employee", "EmployeeSelfProfile"},
            )

# from django.test import TestCase
# from rest_framework.test import APITestCase
# from departments.models import Department
# from positions.models import Position
# from employee_management.sample_data import make_admin, make_employee
# from django.contrib.auth import get_user_model
# from .models import Employee


# class EmployeeTests(APITestCase):
#     def setUp(self):
#        def setUp(self):
#         self.admin = make_admin()
#         self.sara = make_employee("sara", "EMP001")
#         self.omar = make_employee("omar", "EMP002")
#         # A person who registered but has no employee profile yet
#         self.ali = get_user_model().objects.create_user(
#             username="ali", email="ali@example.com", password="Pass#12345"
#         )
#         self.new_employee = {
#             "user": self.ali.id, "employee_id": "EMP003",
#             "hire_date": "2026-01-15", "salary": "50000.00",
#         }

#         def test_same_user_cannot_get_two_profiles(self):
#         self.client.force_authenticate(user=self.admin)
#         self.client.post("/api/employees/", self.new_employee, format="json")
#         data = {**self.new_employee, "employee_id": "EMP004"}
#         response = self.client.post("/api/employees/", data, format="json")
#         self.assertEqual(response.status_code, 400)

#     def test_admin_account_cannot_become_employee(self):
#         self.client.force_authenticate(user=self.admin)
#         data = {**self.new_employee, "user": self.admin.id}
#         response = self.client.post("/api/employees/", data, format="json")
#         self.assertEqual(response.status_code, 400)

#     def test_admin_can_create_employee(self):
#         self.client.force_authenticate(user=self.admin)
#         response = self.client.post("/api/employees/", self.new_employee, format="json")
#         self.assertEqual(response.status_code, 201)
#         self.assertEqual(Employee.objects.count(), 3)

#     def test_employee_cannot_create_employee(self):
#         self.client.force_authenticate(user=self.sara.user)
#         response = self.client.post("/api/employees/", self.new_employee, format="json")
#         self.assertEqual(response.status_code, 403)

#     def test_employee_sees_only_own_record(self):
#         self.client.force_authenticate(user=self.sara.user)
#         response = self.client.get("/api/employees/")
#         self.assertEqual(response.status_code, 200)
#         self.assertEqual(len(response.data), 1)
#         self.assertEqual(response.data[0]["employee_id"], "EMP001")

#     def test_employee_cannot_open_someone_elses_record(self):
#         self.client.force_authenticate(user=self.sara.user)
#         response = self.client.get(f"/api/employees/{self.omar.id}/")
#         self.assertEqual(response.status_code, 404)

#     def test_position_must_belong_to_department(self):
#         engineering = Department.objects.create(name="Engineering")
#         hr = Department.objects.create(name="HR")
#         recruiter = Position.objects.create(title="Recruiter", department=hr)

#         self.client.force_authenticate(user=self.admin)
#         data = {**self.new_employee, "department": engineering.id, "position": recruiter.id}
#         response = self.client.post("/api/employees/", data, format="json")
#         self.assertEqual(response.status_code, 400)

# # Create your tests here.

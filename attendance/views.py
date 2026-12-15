from django.shortcuts import render
from django.conf import settings
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.response import Response

from config.permissions import IsAdminOrReadOnly
from employees.models import Employee
from .models import Attendance
from .serializers import AttendanceSerializer


def get_my_employee(user):
    """Return the logged-in user's employee record, or None if they have none."""
    employee = Employee.objects.filter(user=user).first()
    if employee is None or not employee.is_active:
        return None
    return employee


NO_EMPLOYEE_MESSAGE = {"detail": "You do not have an active employee record."}


# ---------- Check in ----------
@extend_schema(request=None, responses=AttendanceSerializer)
class CheckInView(generics.GenericAPIView):
    serializer_class = AttendanceSerializer

    def post(self, request):
        employee = get_my_employee(request.user)
        if employee is None:
            return Response(NO_EMPLOYEE_MESSAGE, status=400)

        now = timezone.localtime()   # current local date and time
        today = now.date()

        if Attendance.objects.filter(employee=employee, date=today).exists():
            return Response({"detail": "You already checked in today."}, status=400)

        # Late or on time?
        status = "LATE" if now.time() > settings.LATE_AFTER else "PRESENT"

        attendance = Attendance.objects.create(
            employee=employee,
            date=today,
            check_in=now.time().replace(microsecond=0),
            status=status,
        )
        return Response(AttendanceSerializer(attendance).data, status=201)


# ---------- Check out ----------
@extend_schema(request=None, responses=AttendanceSerializer)
class CheckOutView(generics.GenericAPIView):
    serializer_class = AttendanceSerializer

    def post(self, request):
        employee = get_my_employee(request.user)
        if employee is None:
            return Response(NO_EMPLOYEE_MESSAGE, status=400)

        now = timezone.localtime()

        attendance = Attendance.objects.filter(employee=employee, date=now.date()).first()
        if attendance is None or attendance.check_in is None:
            return Response({"detail": "You have not checked in today."}, status=400)
        if attendance.check_out is not None:
            return Response({"detail": "You already checked out today."}, status=400)

        attendance.check_out = now.time().replace(microsecond=0)
        attendance.save()
        return Response(AttendanceSerializer(attendance).data)


# ---------- Shared rule: admin sees all, employee sees own ----------
class AttendanceQuerysetMixin:
    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Attendance.objects.none()

        records = Attendance.objects.select_related("employee__user")
        if self.request.user.role == "ADMIN":
            return records
        return records.filter(employee__user=self.request.user)


# GET = list records, POST = admin adds a record by hand
class AttendanceListCreateView(AttendanceQuerysetMixin, generics.ListCreateAPIView):
    serializer_class = AttendanceSerializer
    permission_classes = [IsAdminOrReadOnly]

    # Examples:
    #   /api/attendance/?date=2026-03-10
    #   /api/attendance/?date__gte=2026-03-01&date__lte=2026-03-31
    #   /api/attendance/?employee=1&status=LATE
    filter_backends = [DjangoFilterBackend]
    filterset_fields = {
        "employee": ["exact"],
        "status": ["exact"],
        "date": ["exact", "gte", "lte"],
    }


# GET = one record, PUT/PATCH/DELETE = admin fixes mistakes
class AttendanceDetailView(AttendanceQuerysetMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AttendanceSerializer
    permission_classes = [IsAdminOrReadOnly]


# Create your views here.

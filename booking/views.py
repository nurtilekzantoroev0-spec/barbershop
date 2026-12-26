import datetime as dt
import datetime

from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render, get_object_or_404
from django.utils import timezone
from django.db.models import Avg, Count
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiResponse

from accounts.models import phone_validator
from core.services import SlotUnavailable, create_appointment, get_free_slots
from .serializers import ReviewSerializer
from rest_framework.generics import ListAPIView
from .models import Appointment, Master, Service, Review
from .serializers import MasterSerializer, AppointmentSerializer, AppointmentCreateSerializer
from drf_spectacular.utils import extend_schema, OpenApiParameter

class MyAppointmentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        appointments = (
            Appointment.objects
            .filter(user=request.user)
            .select_related("master", "service")
            .order_by("-start_at")
        )
        serializer = AppointmentSerializer(appointments, many=True)
        return Response(serializer.data)
    
# class MyAppointmentsView(APIView):
#     permission_classes = [IsAuthenticated]

#     def get(self, request):
#         appointments = Appointment.objects.filter(user=request.user).order_by("-start_at")
#         return Response(AppointmentSerializer(appointments, many=True).data)

class AppointmentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        appointment = get_object_or_404(Appointment, pk=pk)
        appointment.status = "cancelled"
        appointment.save(update_fields=["status"])
        return Response(status=status.HTTP_204_NO_CONTENT)
    
class AppointmentCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        appointment = get_object_or_404(Appointment, pk=pk)

        if appointment.user_id != request.user.id:
            return Response({"detail": "Нельзя отменить чужую запись"}, status=status.HTTP_403_FORBIDDEN)

        if appointment.status == "cancelled":
            return Response({"detail": "Уже отменена"}, status=status.HTTP_400_BAD_REQUEST)

        appointment.status = "cancelled"
        appointment.save(update_fields=["status"])
        return Response(status=status.HTTP_204_NO_CONTENT)
    
@extend_schema(request=AppointmentCreateSerializer)    
class AppointmentCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AppointmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            appointment = create_appointment(user=request.user, **serializer.validated_data)
        except SlotUnavailable as e:
            return Response({"detail": str(e)}, status=status.HTTP_409_CONFLICT)

        return Response(AppointmentSerializer(appointment).data, status=status.HTTP_201_CREATED)
    
@extend_schema(
    parameters=[
        OpenApiParameter("date", str, description="Дата, формат ГГГГ-ММ-ДД, например 2026-12-15"),
        OpenApiParameter("service", int, description="Номер услуги"),
    ]
)
class MasterSlotsView(APIView): 
    def get(self, request, pk):
        master = get_object_or_404(Master, pk=pk, is_active=True) 

        date_str = request.query_params.get("date")
        service_id = request.query_params.get("service")
        if not date_str or not service_id or not service_id.isdigit():
            return Response({"detail": "Нужны параметры date и service"}, status=400)

        try:
            date = datetime.date.fromisoformat(date_str)
        except ValueError:
            return Response({"detail": "date в формате ГГГГ-ММ-ДД"}, status=400)

        service = get_object_or_404(Service, pk=service_id)
        slots = get_free_slots(master, date, service)

        return Response({
            "date": date_str,
            "slots": [timezone.localtime(s).strftime("%H:%M") for s in slots],
        })


class MasterListView(ListAPIView):
    serializer_class = MasterSerializer

    def get_queryset(self):
        return Master.objects.filter(is_active=True).annotate(
            rating=Avg("reviews__rating"),
            reviews_count=Count("reviews"),
        )


def book(request):
    masters = Master.objects.filter(is_active=True).annotate(
        rating=Avg("reviews__rating"),
        reviews_count=Count("reviews"),
    )
    services = Service.objects.all()

    master_id = request.GET.get("master", "")
    service_id = request.GET.get("service", "")
    date_str = request.GET.get("date", "")

    slots = None
    error = None

    if master_id and service_id and date_str:
        try:
            master = masters.get(pk=int(master_id))
            service = services.get(pk=int(service_id))
            day = dt.date.fromisoformat(date_str)
        except (ValueError, Master.DoesNotExist, Service.DoesNotExist):
            error = "Проверьте выбранные значения."
        else:
            now = timezone.now()
            slots = [s for s in get_free_slots(master, day, service) if s > now]

    return render(request, "booking/book.html", {
        "masters": masters,
        "services": services,
        "master_id": master_id,
        "service_id": service_id,
        "date_value": date_str,
        "today": dt.date.today().isoformat(),
        "slots": slots,
        "error": error,
    })


def _parse(data):
    """Достаёт мастера, услугу и время начала из адреса или формы."""
    master = Master.objects.get(pk=int(data.get("master", "")), is_active=True)
    service = Service.objects.get(pk=int(data.get("service", "")))
    day = dt.date.fromisoformat(data.get("date", ""))
    t = dt.time.fromisoformat(data.get("time", ""))
    start_at = timezone.make_aware(dt.datetime.combine(day, t))
    return master, service, start_at


def confirm(request):
    data = request.POST if request.method == "POST" else request.GET
    try:
        master, service, start_at = _parse(data)
    except (ValueError, Master.DoesNotExist, Service.DoesNotExist):
        return redirect("book")

    context = {
        "master": master,
        "service": service,
        "start_at": start_at,
        "data": data,
        "error": None,
    }

    if request.method == "POST":
        name = data.get("name", "").strip()
        phone = data.get("phone", "").strip()
        try:
            if not name:
                raise ValidationError("Введите имя.")
            phone_validator(phone)
            user = request.user if request.user.is_authenticated else None
            create_appointment(master, service, start_at, name, phone, user=user)
        except ValidationError as e:
            context["error"] = e.messages[0]
        except SlotUnavailable:
            context["error"] = "Это время только что заняли. Вернитесь назад и выберите другое."
        else:
            return render(request, "booking/done.html", context)

    return render(request, "booking/confirm.html", context)


def normalize_phone(p):
    return "".join(ch for ch in p if ch.isdigit())


@extend_schema(
    request=ReviewSerializer,
    responses={
        201: OpenApiResponse(response=ReviewSerializer, description="Отзыв создан"),
        400: OpenApiResponse(description="Неверные данные или отзыв уже оставлен"),
        403: OpenApiResponse(description="Запись чужая или телефон не совпадает с записью"),
    },
)
class ReviewCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        appointment = serializer.validated_data["appointment"]
        phone = serializer.validated_data["client_phone"]

        if appointment.user_id != request.user.id:
            return Response({"detail": "Это не ваша запись"}, status=status.HTTP_403_FORBIDDEN)

        if normalize_phone(appointment.client_phone) != normalize_phone(phone):
            return Response({"detail": "Телефон не совпадает с записью"}, status=status.HTTP_403_FORBIDDEN)

        if appointment.status != "completed":
            return Response({"detail": "Отзыв можно оставить только после выполненной записи"}, status=status.HTTP_400_BAD_REQUEST)

        if hasattr(appointment, "review"):
            return Response({"detail": "Отзыв уже оставлен"}, status=status.HTTP_400_BAD_REQUEST)

        serializer.save(master=appointment.master)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    


@login_required
def my_appointments_page(request):
    appointments = (
        Appointment.objects
        .filter(user=request.user)
        .select_related("master", "service", "review")
        .order_by("-start_at")
    )
    return render(request, "booking/my_appointments.html", {"appointments": appointments})

def review_page(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id, user=request.user)

    if appointment.status != "completed" or hasattr(appointment, "review"):
        return redirect("my-appointments-page")

    error = None
    if request.method == "POST":
        try:
            rating = int(request.POST.get("rating", ""))
        except ValueError:
            rating = 0

        if 1 <= rating <= 5:
            Review.objects.create(
                appointment=appointment,
                master=appointment.master,
                rating=rating,
                text=request.POST.get("text", "").strip(),
            )
            return redirect("my-appointments-page")
        error = "Выберите оценку от 1 до 5"

    return render(request, "booking/review_form.html", {"appointment": appointment, "error": error})
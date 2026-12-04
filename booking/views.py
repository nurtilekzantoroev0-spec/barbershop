import datetime as dt

from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.utils import timezone

from accounts.models import phone_validator
from core.services import SlotUnavailable, create_appointment, get_free_slots

from .models import Master, Service


def book(request):
    masters = Master.objects.filter(is_active=True)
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
            create_appointment(master, service, start_at, name, phone)
        except ValidationError as e:
            context["error"] = e.messages[0]
        except SlotUnavailable:
            context["error"] = "Это время только что заняли. Вернитесь назад и выберите другое."
        else:
            return render(request, "booking/done.html", context)

    return render(request, "booking/confirm.html", context)
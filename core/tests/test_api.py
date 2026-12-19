import datetime as dt

import pytest
from django.urls import reverse
from django.utils import timezone

from booking.models import Appointment
from core.services import create_appointment
from booking.models import Appointment, Master 

pytestmark = pytest.mark.django_db

MONDAY = dt.date(2030, 1, 7)


def at(hour, minute=0):
    return timezone.make_aware(dt.datetime.combine(MONDAY, dt.time(hour, minute)))


def payload(master, service, start):
    return {
        "master": master.id,
        "service": service.id,
        "start_at": start.isoformat(),
        "client_name": "Клиент",
        "client_phone": "+996555000000",
    }


def test_create_appointment_success(api_client, user, master, service):
    api_client.force_authenticate(user)
    response = api_client.post(reverse("appointment-create"), payload(master, service, at(10)))

    assert response.status_code == 201
    assert response.data["status"] == "confirmed"
    assert Appointment.objects.get(pk=response.data["id"]).user == user


def test_create_appointment_requires_login(api_client, master, service):
    response = api_client.post(reverse("appointment-create"), payload(master, service, at(10)))

    assert response.status_code in (401, 403)
    assert Appointment.objects.count() == 0


def test_create_appointment_with_missing_data_returns_400(api_client, user, master, service):
    api_client.force_authenticate(user)
    data = payload(master, service, at(10))
    del data["master"]

    response = api_client.post(reverse("appointment-create"), data)

    assert response.status_code == 400
    assert "master" in response.data


def test_create_appointment_on_taken_slot_returns_409(api_client, user, other_user, master, service):
    create_appointment(master, service, at(10), "Другой", "+996555000001", user=other_user)
    api_client.force_authenticate(user)

    response = api_client.post(reverse("appointment-create"), payload(master, service, at(10)))

    assert response.status_code == 409
    assert Appointment.objects.count() == 1
    
def test_my_appointments_requires_login(api_client):
    response = api_client.get(reverse("my-appointments"))

    assert response.status_code in (401, 403)


def test_my_appointments_returns_only_own(api_client, user, other_user, master, service):
    mine = create_appointment(master, service, at(10), "Я", "+996555000000", user=user)
    create_appointment(master, service, at(11), "Чужой", "+996555000001", user=other_user)
    api_client.force_authenticate(user)

    response = api_client.get(reverse("my-appointments"))

    assert response.status_code == 200
    assert [item["id"] for item in response.data] == [mine.id]


def test_my_appointments_empty_for_new_user(api_client, user):
    api_client.force_authenticate(user)

    response = api_client.get(reverse("my-appointments"))

    assert response.status_code == 200
    assert response.data == []
    
def test_cancel_own_appointment(api_client, user, master, service):
    appt = create_appointment(master, service, at(10), "Я", "+996555000000", user=user)
    api_client.force_authenticate(user)

    response = api_client.delete(reverse("appointment-cancel", kwargs={"pk": appt.id}))

    assert response.status_code == 204
    appt.refresh_from_db()
    assert appt.status == "cancelled"


def test_cannot_cancel_foreign_appointment(api_client, user, other_user, master, service):
    appt = create_appointment(master, service, at(10), "Чужой", "+996555000001", user=other_user)
    api_client.force_authenticate(user)

    response = api_client.delete(reverse("appointment-cancel", kwargs={"pk": appt.id}))

    assert response.status_code == 403
    appt.refresh_from_db()
    assert appt.status == "confirmed"


def test_cancel_already_cancelled_returns_400(api_client, user, master, service):
    appt = create_appointment(master, service, at(10), "Я", "+996555000000", user=user)
    api_client.force_authenticate(user)
    url = reverse("appointment-cancel", kwargs={"pk": appt.id})
    api_client.delete(url)

    response = api_client.delete(url)

    assert response.status_code == 400


def test_cancel_missing_appointment_returns_404(api_client, user):
    api_client.force_authenticate(user)

    response = api_client.delete(reverse("appointment-cancel", kwargs={"pk": 9999}))

    assert response.status_code == 404


def test_cancel_requires_login(api_client, user, master, service):
    appt = create_appointment(master, service, at(10), "Я", "+996555000000", user=user)

    response = api_client.delete(reverse("appointment-cancel", kwargs={"pk": appt.id}))

    assert response.status_code in (401, 403)
    appt.refresh_from_db()
    assert appt.status == "confirmed"
    
    
    
def test_master_list_shows_only_active_and_is_public(api_client, master):
    Master.objects.create(name="Уволенный", is_active=False)

    response = api_client.get("/api/masters/")

    assert response.status_code == 200
    assert [m["name"] for m in response.data] == ["Тестовый"]


def test_slots_returns_free_hours(api_client, master, service):
    url = f"/api/masters/{master.id}/slots/?date=2030-01-07&service={service.id}"

    response = api_client.get(url)

    assert response.status_code == 200
    assert response.data["date"] == "2030-01-07"
    assert response.data["slots"] == ["10:00", "11:00", "13:00"]


def test_slots_exclude_booked_time(api_client, master, service, user):
    create_appointment(master, service, at(10), "Клиент", "+996555000000", user=user)
    url = f"/api/masters/{master.id}/slots/?date=2030-01-07&service={service.id}"

    response = api_client.get(url)

    assert response.data["slots"] == ["11:00", "13:00"]


def test_slots_on_day_off_are_empty(api_client, master, service):
    # у тестового мастера расписание только на понедельник, 2030-01-08 это вторник
    url = f"/api/masters/{master.id}/slots/?date=2030-01-08&service={service.id}"

    response = api_client.get(url)

    assert response.status_code == 200
    assert response.data["slots"] == []


@pytest.mark.parametrize(
    "query",
    [
        "service={sid}",                       # нет date
        "date=2030-01-07",                     # нет service
        "date=2030-01-07&service=abc",         # service не число
        "date=07.01.2030&service={sid}",       # неверный формат даты
    ],
)
def test_slots_invalid_params_return_400(api_client, master, service, query):
    url = f"/api/masters/{master.id}/slots/?" + query.format(sid=service.id)

    response = api_client.get(url)

    assert response.status_code == 400


def test_slots_unknown_master_returns_404(api_client, service):
    response = api_client.get(f"/api/masters/9999/slots/?date=2030-01-07&service={service.id}")

    assert response.status_code == 404


def test_slots_inactive_master_returns_404(api_client, service):
    retired = Master.objects.create(name="Уволенный", is_active=False)

    response = api_client.get(f"/api/masters/{retired.id}/slots/?date=2030-01-07&service={service.id}")

    assert response.status_code == 404


def test_slots_unknown_service_returns_404(api_client, master):
    response = api_client.get(f"/api/masters/{master.id}/slots/?date=2030-01-07&service=9999")

    assert response.status_code == 404
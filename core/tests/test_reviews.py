import datetime as dt

import pytest
from django.urls import reverse
from django.utils import timezone

from booking.models import Review
from core.services import create_appointment
from booking.models import Appointment, Master, Review

pytestmark = pytest.mark.django_db

MONDAY = dt.date(2030, 1, 7)
PHONE = "+996555000000"


def at(hour, minute=0):
    return timezone.make_aware(dt.datetime.combine(MONDAY, dt.time(hour, minute)))


@pytest.fixture
def completed_appointment(master, service, user):
    appt = create_appointment(master, service, at(10), "Клиент", PHONE, user=user)
    appt.status = "completed"
    appt.save(update_fields=["status"])
    return appt


def review_payload(appointment, rating=5, phone=PHONE):
    return {
        "appointment": appointment.id,
        "rating": rating,
        "text": "Отлично",
        "client_phone": phone,
    }


def test_review_requires_login(api_client, completed_appointment):
    response = api_client.post(reverse("review-create"), review_payload(completed_appointment))

    assert response.status_code in (401, 403)
    assert Review.objects.count() == 0


def test_create_review_success(api_client, user, master, completed_appointment):
    api_client.force_authenticate(user)

    response = api_client.post(reverse("review-create"), review_payload(completed_appointment))

    assert response.status_code == 201
    assert response.data["master"] == master.id
    assert "client_phone" not in response.data
    assert Review.objects.get().master == master


def test_review_with_wrong_phone_returns_403(api_client, user, completed_appointment):
    api_client.force_authenticate(user)

    response = api_client.post(
        reverse("review-create"), review_payload(completed_appointment, phone="+996700111222")
    )

    assert response.status_code == 403
    assert Review.objects.count() == 0


@pytest.mark.parametrize("bad_status", ["confirmed", "cancelled"])
def test_review_only_for_completed_appointment(api_client, user, master, service, bad_status):
    appt = create_appointment(master, service, at(10), "Клиент", PHONE, user=user)
    appt.status = bad_status
    appt.save(update_fields=["status"])
    api_client.force_authenticate(user)

    response = api_client.post(reverse("review-create"), review_payload(appt))

    assert response.status_code == 400
    assert Review.objects.count() == 0


@pytest.mark.parametrize("rating", [1, 5])
def test_valid_ratings_are_accepted(api_client, user, completed_appointment, rating):
    api_client.force_authenticate(user)

    response = api_client.post(reverse("review-create"), review_payload(completed_appointment, rating=rating))

    assert response.status_code == 201


@pytest.mark.parametrize("rating", [0, 6])
def test_invalid_ratings_return_400(api_client, user, completed_appointment, rating):
    api_client.force_authenticate(user)

    response = api_client.post(reverse("review-create"), review_payload(completed_appointment, rating=rating))

    assert response.status_code == 400
    assert Review.objects.count() == 0


def test_second_review_for_same_appointment_returns_400(api_client, user, completed_appointment):
    api_client.force_authenticate(user)
    url = reverse("review-create")
    api_client.post(url, review_payload(completed_appointment))

    response = api_client.post(url, review_payload(completed_appointment, rating=3))

    assert response.status_code == 400
    assert Review.objects.count() == 1


def test_review_for_unknown_appointment_returns_400(api_client, user):
    api_client.force_authenticate(user)

    response = api_client.post(
        reverse("review-create"),
        {"appointment": 9999, "rating": 5, "text": "", "client_phone": PHONE},
    )

    assert response.status_code == 400


def test_review_without_phone_returns_400(api_client, user, completed_appointment):
    api_client.force_authenticate(user)
    data = review_payload(completed_appointment)
    del data["client_phone"]

    response = api_client.post(reverse("review-create"), data)

    assert response.status_code == 400
    assert "client_phone" in response.data
    
    
    
def make_review(master, service, hour, rating):
    """Создаёт выполненную запись и отзыв на неё напрямую в базе."""
    appt = Appointment.objects.create(
        master=master, service=service, client_name="Клиент", client_phone=PHONE,
        start_at=at(hour), end_at=at(hour + 1), status="completed",
    )
    return Review.objects.create(appointment=appt, master=master, rating=rating)


def masters_by_id(api_client):
    response = api_client.get("/api/masters/")
    assert response.status_code == 200
    return {m["id"]: m for m in response.data}


def test_master_without_reviews_has_no_rating(api_client, master):
    data = masters_by_id(api_client)[master.id]

    assert data["rating"] is None
    assert data["reviews_count"] == 0


def test_master_rating_is_average_of_reviews(api_client, master, service):
    make_review(master, service, 10, 5)
    make_review(master, service, 11, 3)

    data = masters_by_id(api_client)[master.id]

    assert data["rating"] == pytest.approx(4.0)
    assert data["reviews_count"] == 2


def test_reviews_of_other_master_do_not_affect_rating(api_client, master, service):
    other = Master.objects.create(name="Другой мастер")
    make_review(master, service, 10, 5)
    make_review(other, service, 10, 1)

    masters = masters_by_id(api_client)

    assert masters[master.id]["rating"] == pytest.approx(5.0)
    assert masters[master.id]["reviews_count"] == 1
    assert masters[other.id]["rating"] == pytest.approx(1.0)
    assert masters[other.id]["reviews_count"] == 1
    
def test_review_on_foreign_appointment_returns_403(api_client, other_user, completed_appointment):
    api_client.force_authenticate(other_user)

    response = api_client.post(reverse("review-create"), review_payload(completed_appointment))

    assert response.status_code == 403
    assert Review.objects.count() == 0


def test_review_on_appointment_without_owner_returns_403(api_client, user, master, service):
    appt = create_appointment(master, service, at(10), "Клиент", PHONE)
    appt.status = "completed"
    appt.save(update_fields=["status"])
    api_client.force_authenticate(user)

    response = api_client.post(reverse("review-create"), review_payload(appt))

    assert response.status_code == 403
    assert Review.objects.count() == 0
    
def make_completed(master, service, user, hour):
    start = at(hour)
    return Appointment.objects.create(
        master=master,
        service=service,
        user=user,
        client_name="Клиент",
        client_phone=PHONE,
        start_at=start,
        end_at=start + dt.timedelta(hours=1),
        status="completed",
    )


def get_master_data(api_client, master_id):
    response = api_client.get("/api/masters/")
    assert response.status_code == 200
    data = response.json()
    items = data["results"] if isinstance(data, dict) else data
    return next(m for m in items if m["id"] == master_id)


def test_master_without_reviews(api_client, master):
    data = get_master_data(api_client, master.id)
    assert data["reviews_count"] == 0
    assert data["rating"] is None


def test_master_rating_and_reviews_count(api_client, master, service, user):
    for hour, rating in [(10, 5), (11, 4)]:
        appt = make_completed(master, service, user, hour)
        Review.objects.create(appointment=appt, master=master, rating=rating, text="Ок")

    data = get_master_data(api_client, master.id)
    assert data["reviews_count"] == 2
    assert data["rating"] == pytest.approx(4.5)
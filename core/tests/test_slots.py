import datetime as dt

import pytest
from django.utils import timezone

from booking.models import Appointment, Master, Schedule, Service
from core.services import get_free_slots

MONDAY = dt.date(2030, 1, 7)
TUESDAY = dt.date(2030, 1, 8)
SUNDAY = dt.date(2030, 1, 13)


def starts(slots):
    return [timezone.localtime(s).strftime("%H:%M") for s in slots]


def at(hour, minute=0):
    return timezone.make_aware(dt.datetime.combine(MONDAY, dt.time(hour, minute)))


def book(master, service, start, end, status="confirmed"):
    return Appointment.objects.create(
        master=master, service=service, client_name="Клиент",
        client_phone="+996555000000", start_at=start, end_at=end, status=status,
    )


@pytest.fixture
def master(db):
    m = Master.objects.create(name="Тестовый")
    # понедельник 10:00-14:00, перерыв 12:00-13:00
    Schedule.objects.create(
        master=m, weekday=0, start_time=dt.time(10), end_time=dt.time(14),
        break_start=dt.time(12), break_end=dt.time(13),
    )
    Schedule.objects.create(master=m, weekday=6, is_day_off=True)
    return m


@pytest.fixture
def service(db):
    return Service.objects.create(name="Стрижка", duration=dt.timedelta(hours=1), price=500)


def test_empty_day(master, service):
    assert starts(get_free_slots(master, MONDAY, service)) == ["10:00", "10:30", "11:00", "13:00"]


def test_day_off(master, service):
    assert get_free_slots(master, SUNDAY, service) == []


def test_no_schedule_for_weekday(master, service):
    assert get_free_slots(master, TUESDAY, service) == []


def test_break_is_not_bookable(master, service):
    result = starts(get_free_slots(master, MONDAY, service))
    for bad in ("11:30", "12:00", "12:30"):
        assert bad not in result


def test_slot_right_after_appointment(master, service):
    book(master, service, at(10), at(11))
    assert starts(get_free_slots(master, MONDAY, service)) == ["11:00", "13:00"]


def test_slot_right_before_appointment(master, service):
    book(master, service, at(11), at(12))
    assert starts(get_free_slots(master, MONDAY, service)) == ["10:00", "13:00"]


def test_end_of_day(master, service):
    result = starts(get_free_slots(master, MONDAY, service))
    assert result[-1] == "13:00"       # заканчивается ровно в 14:00
    assert "13:30" not in result       # вылез бы за конец смены


def test_long_service_does_not_fit_after_break(master):
    long_service = Service.objects.create(
        name="Долгая", duration=dt.timedelta(minutes=90), price=800
    )
    assert starts(get_free_slots(master, MONDAY, long_service)) == ["10:00", "10:30"]


def test_cancelled_appointment_does_not_block(master, service):
    book(master, service, at(10), at(11), status="cancelled")
    assert "10:00" in starts(get_free_slots(master, MONDAY, service))
    
import datetime as dt
import threading

import pytest
from django.db import IntegrityError, connection, transaction
from django.utils import timezone

from booking.models import Appointment, Master, Schedule, Service
from core.services import SlotUnavailable, create_appointment

MONDAY = dt.date(2030, 1, 7)


def at(hour, minute=0):
    return timezone.make_aware(dt.datetime.combine(MONDAY, dt.time(hour, minute)))


@pytest.fixture
def master(db):
    m = Master.objects.create(name="Тестовый")
    # понедельник 10:00-14:00, перерыв 12:00-13:00
    Schedule.objects.create(
        master=m, weekday=0, start_time=dt.time(10), end_time=dt.time(14),
        break_start=dt.time(12), break_end=dt.time(13),
    )
    return m


@pytest.fixture
def service(db):
    return Service.objects.create(name="Стрижка", duration=dt.timedelta(hours=1), price=500)


def book(master, service, start, name="Клиент"):
    return create_appointment(master, service, start, name, "+996555000000")


def test_create_sets_end_from_duration(master, service):
    appt = book(master, service, at(10))
    assert appt.end_at == at(11)
    assert appt.status == "confirmed"


def test_taken_slot_is_rejected(master, service):
    book(master, service, at(10))
    with pytest.raises(SlotUnavailable):
        book(master, service, at(10), name="Другой")


def test_overlapping_start_is_rejected(master, service):
    book(master, service, at(10))
    with pytest.raises(SlotUnavailable):
        book(master, service, at(10, 30), name="Другой")


def test_adjacent_appointments_are_allowed(master, service):
    book(master, service, at(10))
    book(master, service, at(11), name="Другой")
    assert Appointment.objects.filter(master=master).count() == 2


def test_break_time_is_rejected(master, service):
    with pytest.raises(SlotUnavailable):
        book(master, service, at(12))


def test_database_constraint_blocks_overlap(master, service):
    """Даже в обход create_appointment база не пропустит пересечение."""
    Appointment.objects.create(
        master=master, service=service, client_name="A", client_phone="+996555000000",
        start_at=at(10), end_at=at(11),
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        Appointment.objects.create(
            master=master, service=service, client_name="B", client_phone="+996555000001",
            start_at=at(10, 30), end_at=at(11, 30),
        )


@pytest.mark.django_db(transaction=True)
def test_race_only_one_booking_wins(master, service):
    barrier = threading.Barrier(2)
    results = []

    def worker(name):
        try:
            barrier.wait()  # оба потока стартуют одновременно
            book(master, service, at(10), name=name)
            results.append("ok")
        except SlotUnavailable:
            results.append("busy")
        except Exception as exc:
            results.append(f"error:{type(exc).__name__}")
        finally:
            connection.close()  # у каждого потока своё соединение с базой

    threads = [threading.Thread(target=worker, args=(f"Клиент {i}",)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert sorted(results) == ["busy", "ok"]
    assert Appointment.objects.filter(master=master).count() == 1
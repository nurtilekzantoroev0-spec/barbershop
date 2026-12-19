import datetime as dt

import pytest

from booking.models import Master, Schedule, Service
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient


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

@pytest.fixture
def user(db):
    return get_user_model().objects.create_user(username="client1", password="pass12345")


@pytest.fixture
def other_user(db):
    return get_user_model().objects.create_user(username="client2", password="pass12345")


@pytest.fixture
def api_client():
    return APIClient()
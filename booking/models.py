from datetime import timedelta
from django.utils import timezone 
from django.core.exceptions import ValidationError
from django.db import models
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeBoundary, RangeOperators
from django.db.models import Func, Q
from django.conf import settings 


class TsTzRange(Func):
    function = "TSTZRANGE"
    output_field = DateTimeRangeField()
    
class Master(models.Model):
    name = models.CharField("Имя", max_length=100)
    phone = models.CharField("Телефон", max_length=20, blank=True)
    is_active = models.BooleanField("Работает", default=True)

    def __str__(self):
        return self.name


class Service(models.Model):
    name = models.CharField("Название", max_length=100)
    duration = models.DurationField("Длительность", default=timedelta(minutes=60))
    price = models.DecimalField("Цена", max_digits=8, decimal_places=2)

    def __str__(self):
        return self.name


class Schedule(models.Model):
    WEEKDAYS = [
        (0, "Понедельник"),
        (1, "Вторник"),
        (2, "Среда"),
        (3, "Четверг"),
        (4, "Пятница"),
        (5, "Суббота"),
        (6, "Воскресенье"),
    ]

    master = models.ForeignKey(Master, on_delete=models.CASCADE, related_name="schedules")
    weekday = models.IntegerField("День недели", choices=WEEKDAYS)
    is_day_off = models.BooleanField("Выходной", default=False)
    start_time = models.TimeField("Начало работы", null=True, blank=True)
    end_time = models.TimeField("Конец работы", null=True, blank=True)
    break_start = models.TimeField("Начало перерыва", null=True, blank=True)
    break_end = models.TimeField("Конец перерыва", null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["master", "weekday"], name="unique_master_weekday"
            )
        ]

    def clean(self):
        if self.is_day_off:
            return
        if not self.start_time or not self.end_time:
            raise ValidationError("Укажите начало и конец работы или отметьте выходной.")
        if self.start_time >= self.end_time:
            raise ValidationError("Конец работы должен быть позже начала.")
        if bool(self.break_start) != bool(self.break_end):
            raise ValidationError("Укажите и начало, и конец перерыва.")
        if self.break_start and self.break_end:
            if self.break_start >= self.break_end:
                raise ValidationError("Конец перерыва должен быть позже начала.")
            if self.break_start < self.start_time or self.break_end > self.end_time:
                raise ValidationError("Перерыв должен быть внутри рабочего времени.")

    def __str__(self):
        if self.is_day_off:
            return f"{self.master} — {self.get_weekday_display()}: выходной"
        return f"{self.master} — {self.get_weekday_display()} {self.start_time}-{self.end_time}"

class Appointment(models.Model):
    STATUS_CHOICES = [
        ("confirmed", "Подтверждена"),
        ("cancelled", "Отменена"),
        ("completed", "Выполнена"),
    ]

    master = models.ForeignKey(Master, on_delete=models.CASCADE, related_name="appointments")
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="appointments")
    user = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name="appointments",
    )
    client_name = models.CharField("Имя клиента", max_length=100)
    client_phone = models.CharField("Телефон клиента", max_length=20)
    start_at = models.DateTimeField("Начало")
    end_at = models.DateTimeField("Конец")
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default="confirmed")
    created_at = models.DateTimeField("Создана", auto_now_add=True)

    def __str__(self):
        return f"{self.client_name} — {timezone.localtime(self.start_at):%d.%m.%Y %H:%M}"

    class Meta:
        constraints = [
            ExclusionConstraint(
                name="no_overlapping_appointments",
                expressions=[
                    (TsTzRange("start_at", "end_at", RangeBoundary()), RangeOperators.OVERLAPS),
                    ("master", RangeOperators.EQUAL),
                ],
                condition=~Q(status="cancelled"),
            ),
        ]

class Review(models.Model):
    appointment = models.OneToOneField(
        Appointment, on_delete=models.CASCADE, related_name="review"
    )
    master = models.ForeignKey(
        Master, on_delete=models.CASCADE, related_name="reviews"
    )
    rating = models.PositiveSmallIntegerField("Оценка")
    text = models.TextField("Текст", blank=True)
    created_at = models.DateTimeField("Создан", auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rating__gte=1) & models.Q(rating__lte=5),
                name="review_rating_1_5",
            )
        ]

    def __str__(self):
        return f"{self.master} — {self.rating}"
from datetime import time, timedelta

from django.core.management.base import BaseCommand

from booking.models import Master, Schedule, Service

MASTERS = [
    # (имя, телефон, начало смены, конец смены, начало перерыва, конец перерыва)
    ("Иван", "+996555000001", time(10, 0), time(19, 0), time(13, 0), time(14, 0)),
    ("Эдил", "+996555000002", time(10, 0), time(19, 0), time(14, 0), time(15, 0)),
    ("Дима", "+996555000003", time(12, 0), time(21, 0), time(16, 0), time(17, 0)),
]

SERVICES = [
    # (название, минут, цена)
    ("Классическая стрижка", 60, 700),
    ("Моделирование бороды", 60, 800),
    ("Oкрашивание волос", 60, 700),
    ("Удлиненная стрижка", 60, 1000),
    ("Детская стрижка", 60, 500),
    ("Стрижка под насадку", 30, 400),
]


class Command(BaseCommand):
    help = "Заполняет базу тестовыми мастерами, услугами и расписанием"

    def handle(self, *args, **options):
        for name, minutes, price in SERVICES:
            Service.objects.get_or_create(
                name=name,
                defaults={"duration": timedelta(minutes=minutes), "price": price},
            )

        for name, phone, start, end, break_start, break_end in MASTERS:
            master, _ = Master.objects.get_or_create(
                name=name, defaults={"phone": phone}
            )
            for weekday in range(7):
                if weekday == 6:  # воскресенье — выходной
                    defaults = {"is_day_off": True}
                else:
                    defaults = {
                        "is_day_off": False,
                        "start_time": start,
                        "end_time": end,
                        "break_start": break_start,
                        "break_end": break_end,
                    }
                Schedule.objects.get_or_create(
                    master=master, weekday=weekday, defaults=defaults
                )

        self.stdout.write(self.style.SUCCESS("Тестовые данные добавлены"))
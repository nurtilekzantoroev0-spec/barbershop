from datetime import datetime, timedelta
from django.utils import timezone
from booking.models import Appointment, Schedule

from django.db import transaction


from booking.models import Appointment, Master, Schedule

SLOT_STEP = timedelta(hours=1)


def _aware(day, t):
    """Дата + время -> datetime с часовым поясом проекта."""
    return timezone.make_aware(datetime.combine(day, t))


def get_free_slots(master, date, service, step=SLOT_STEP):
    """Список времён начала, на которые можно записаться к мастеру на услугу."""
    schedule = Schedule.objects.filter(master=master, weekday=date.weekday()).first()
    if schedule is None or schedule.is_day_off:
        return []

    work_start = _aware(date, schedule.start_time)
    work_end = _aware(date, schedule.end_time)

    # занятые интервалы: перерыв + активные записи
    busy = []
    if schedule.break_start and schedule.break_end:
        busy.append((_aware(date, schedule.break_start), _aware(date, schedule.break_end)))

    appointments = Appointment.objects.filter(
        master=master, start_at__lt=work_end, end_at__gt=work_start
    ).exclude(status="cancelled")
    busy.extend((a.start_at, a.end_at) for a in appointments)

    slots = []
    current = work_start
    while current + service.duration <= work_end:
        slot_end = current + service.duration
        # интервалы пересекаются, если каждый начинается раньше конца другого
        if not any(b_start < slot_end and b_end > current for b_start, b_end in busy):
            slots.append(current)
        current += step
    return slots

class SlotUnavailable(Exception):
    """Время недоступно: занято, на перерыве или вне графика."""


@transaction.atomic
def create_appointment(master, service, start_at, client_name, client_phone, user=None):
    # 1. Блокируем строку мастера: параллельные запросы к нему встанут в очередь
    #    до конца этой транзакции.
    Master.objects.select_for_update().get(pk=master.pk, is_active=True)

    # 2. Только после блокировки проверяем слот: данные уже свежие.
    day = timezone.localtime(start_at).date()
    if start_at not in get_free_slots(master, day, service):
        raise SlotUnavailable("Это время недоступно")

    # 3. Создаём запись. Если проверка где-то ошиблась, констрейнт не пропустит.
    return Appointment.objects.create(
        master=master,
        user=user,
        service=service,
        client_name=client_name,
        client_phone=client_phone,
        start_at=start_at,
        end_at=start_at + service.duration,
    )
    
    
# @transaction.atomic
# def create_appointment(master, service, start_at, client_name, client_phone, user=None):
#     ...
#     return Appointment.objects.create(
#         master=master,
#         service=service,
#         user=user,
#         client_name=client_name,
#         client_phone=client_phone,
#         start_at=start_at,
#         end_at=start_at + service.duration,
#     )
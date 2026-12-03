from django.contrib import admin

# Register your models here.
from .models import Master, Service, Schedule, Appointment


@admin.register(Master)
class MasterAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "duration", "price")
    search_fields = ("name",)


# @admin.register(Schedule)
# class ScheduleAdmin(admin.ModelAdmin):
#     list_display = ("master", "weekday", "start_time", "end_time")
#     list_filter = ("master", "weekday")
@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ("master", "weekday", "is_day_off", "start_time", "end_time", "break_start", "break_end")
    list_filter = ("master", "weekday", "is_day_off")

@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("client_name", "client_phone", "master", "service", "start_at", "end_at", "status")
    list_filter = ("status", "master", "service")
    search_fields = ("client_name", "client_phone")
    date_hierarchy = "start_at"
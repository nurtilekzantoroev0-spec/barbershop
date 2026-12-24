from django.contrib import admin
from .models import Master, Service, Schedule, Appointment, Review


@admin.register(Master)
class MasterAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "duration", "price")
    search_fields = ("name",)


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ("master", "weekday", "is_day_off", "start_time", "end_time", "break_start", "break_end")
    list_filter = ("master", "weekday", "is_day_off")


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("id", "client_name", "client_phone", "master", "service", "start_at", "end_at", "status")
    list_filter = ("status", "master", "service")
    search_fields = ("client_name", "client_phone")
    date_hierarchy = "start_at"
    actions = ["mark_completed", "mark_cancelled"]

    @admin.action(description="Отметить выбранные как выполненные")
    def mark_completed(self, request, queryset):
        queryset.update(status="completed")

    @admin.action(description="Отменить выбранные записи")
    def mark_cancelled(self, request, queryset):
        queryset.update(status="cancelled")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("master", "rating", "appointment", "created_at")
    list_filter = ("master", "rating")
    search_fields = ("text",)
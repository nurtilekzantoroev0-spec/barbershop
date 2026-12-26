from django.urls import path

from . import views
from .views import AppointmentCreateView, MyAppointmentsView, AppointmentCancelView, review_page
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from django.views.generic import RedirectView
from .views import MasterListView, MasterSlotsView, my_appointments_page
from .views import (
    AppointmentCreateView,
    MyAppointmentsView,
    ReviewCreateView,
)

urlpatterns = [
    path("book/", views.book, name="book"),
    path("book/confirm/", views.confirm, name="confirm"),
    path("api/masters/", MasterListView.as_view()),
    path("api/masters/<int:pk>/slots/", MasterSlotsView.as_view()),
    path("api/appointments/", AppointmentCreateView.as_view(), name="appointment-create"),
    path("api/my/appointments/", MyAppointmentsView.as_view(), name="my-appointments"),
    path("api/appointments/<int:pk>/", AppointmentCancelView.as_view(), name="appointment-cancel"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("", RedirectView.as_view(url="/book/", permanent=False), name="home"),
    path("api/reviews/", ReviewCreateView.as_view(), name="review-create"),
    path("my/", my_appointments_page, name="my-appointments-page"),
    path("review/<int:appointment_id>/", review_page, name="review-page"),
]










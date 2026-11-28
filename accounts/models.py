
# Create your models here.
from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

phone_validator = RegexValidator(
    r"^\+?\d{9,15}$",
    "Введите телефон в формате +996555123456",
)


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    phone = models.CharField("Телефон", max_length=16, validators=[phone_validator])

    def __str__(self):
        return f"Профиль {self.user.username}"
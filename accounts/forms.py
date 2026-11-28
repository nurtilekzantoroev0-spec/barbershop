from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction

from .models import Profile, phone_validator


class RegisterForm(UserCreationForm):
    phone = forms.CharField(label="Телефон", max_length=16, validators=[phone_validator])

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=commit)
        Profile.objects.create(user=user, phone=self.cleaned_data["phone"])
        return user 
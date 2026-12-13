from rest_framework import serializers

from .models import Master
from .models import Appointment, Master, Service
from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):
    master = serializers.StringRelatedField()
    service = serializers.StringRelatedField()

    class Meta:
        model = Appointment
        fields = ["id", "master", "service", "start_at", "end_at", "status"]
        
class MasterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Master
        fields = ["id", "name"]
        
class AppointmentCreateSerializer(serializers.Serializer):
    master = serializers.PrimaryKeyRelatedField(queryset=Master.objects.filter(is_active=True))
    service = serializers.PrimaryKeyRelatedField(queryset=Service.objects.all())
    start_at = serializers.DateTimeField()
    client_name = serializers.CharField(max_length=100)
    client_phone = serializers.CharField(max_length=20)
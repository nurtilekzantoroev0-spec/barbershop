from rest_framework import serializers

from .models import Master
from .models import Appointment, Master, Service
from .models import Appointment
from .models import Review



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
    

class ReviewSerializer(serializers.ModelSerializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    client_phone = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = Review
        fields = ["id", "appointment", "master", "rating", "text", "created_at", "client_phone"]
        read_only_fields = ["master", "created_at"]

    def create(self, validated_data):
        validated_data.pop("client_phone", None)
        return super().create(validated_data)
    
class MasterSerializer(serializers.ModelSerializer):
    rating = serializers.FloatField(read_only=True)
    reviews_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Master
        fields = ["id", "name", "rating", "reviews_count"]
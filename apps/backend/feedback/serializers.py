from rest_framework import serializers
from .models import Feedback, FeedbackImage

class FeedbackImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeedbackImage
        fields = ['id', 'image_url', 'created_at']

class FeedbackSerializer(serializers.ModelSerializer):
    images = FeedbackImageSerializer(many=True, read_only=True)
    
    class Meta:
        model = Feedback
        fields = ['id', 'type', 'content', 'contact', 'status', 'images', 'created_at']
        read_only_fields = ['status']
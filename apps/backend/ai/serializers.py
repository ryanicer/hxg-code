from rest_framework import serializers
from .models import AiHabitRecognition, AiRecognitionRecord, AiRecognitionImage, AiRuleDefinition, AiRuleExecution
from habits.serializers import HabitSerializer, HabitRecordSerializer

class AiHabitRecognitionSerializer(serializers.ModelSerializer):
    """习惯识别配置序列化器"""
    habit = HabitSerializer(read_only=True)
    habit_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = AiHabitRecognition
        fields = ['id', 'habit', 'habit_id', 'description', 'prompt', 
                 'recognition_type', 'status', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

class AiRecognitionImageSerializer(serializers.ModelSerializer):
    """识别图片序列化器"""
    class Meta:
        model = AiRecognitionImage
        fields = ['id', 'recognition_record', 'image_url', 'created_at']
        read_only_fields = ['created_at']

class AiRecognitionRecordSerializer(serializers.ModelSerializer):
    """识别记录序列化器"""
    recognition = AiHabitRecognitionSerializer(read_only=True)
    recognition_id = serializers.IntegerField(write_only=True)
    habit_record = HabitRecordSerializer(read_only=True)
    habit_record_id = serializers.IntegerField(write_only=True)
    images = AiRecognitionImageSerializer(many=True, read_only=True)

    class Meta:
        model = AiRecognitionRecord
        fields = ['id', 'recognition', 'recognition_id', 'habit_record', 
                 'habit_record_id', 'result', 'confidence', 'details', 
                 'recognition_time', 'created_at', 'images']
        read_only_fields = ['created_at']

class AiRuleDefinitionSerializer(serializers.ModelSerializer):
    """规则定义序列化器"""
    habit = HabitSerializer(read_only=True)
    habit_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = AiRuleDefinition
        fields = ['id', 'habit', 'habit_id', 'rule_desc', 'rule_type', 
                 'value', 'operation', 'source', 'status', 'created_at', 
                 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

class AiRuleExecutionSerializer(serializers.ModelSerializer):
    """规则执行记录序列化器"""
    recognition_record = AiRecognitionRecordSerializer(read_only=True)
    recognition_record_id = serializers.IntegerField(write_only=True)
    rule = AiRuleDefinitionSerializer(read_only=True)
    rule_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = AiRuleExecution
        fields = ['id', 'recognition_record', 'recognition_record_id', 
                 'rule', 'rule_id', 'base_points', 'final_points', 
                 'calculation', 'execution_time', 'created_at']
        read_only_fields = ['created_at']

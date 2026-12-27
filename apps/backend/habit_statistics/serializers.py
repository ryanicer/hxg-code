from rest_framework import serializers
from .models import ChildStatistics, HabitStatistics, StatisticsReport


class ChildStatisticsSerializer(serializers.ModelSerializer):
    """儿童统计数据序列化器"""
    class Meta:
        model = ChildStatistics
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'is_deleted')


class HabitStatisticsSerializer(serializers.ModelSerializer):
    """习惯统计数据序列化器"""
    class Meta:
        model = HabitStatistics
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'is_deleted')


class StatisticsReportSerializer(serializers.ModelSerializer):
    """统计报告序列化器"""
    class Meta:
        model = StatisticsReport
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'is_deleted')


class ChildStatisticsDetailSerializer(serializers.ModelSerializer):
    """儿童统计数据详情序列化器"""
    best_habit_name = serializers.CharField(source='best_habit.name', read_only=True)
    concern_habit_name = serializers.CharField(source='concern_habit.name', read_only=True)
    breakthrough_habit_name = serializers.CharField(source='breakthrough_habit.name', read_only=True)
    child_name = serializers.CharField(source='child.nickname', read_only=True)
    
    class Meta:
        model = ChildStatistics
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'is_deleted')


class HabitStatisticsDetailSerializer(serializers.ModelSerializer):
    """习惯统计数据详情序列化器"""
    habit_name = serializers.CharField(source='habit.name', read_only=True)
    child_name = serializers.CharField(source='child.nickname', read_only=True)
    
    class Meta:
        model = HabitStatistics
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'is_deleted')


class StatisticsReportDetailSerializer(serializers.ModelSerializer):
    """统计报告详情序列化器"""
    child_name = serializers.CharField(source='child.nickname', read_only=True)
    
    class Meta:
        model = StatisticsReport
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'is_deleted')

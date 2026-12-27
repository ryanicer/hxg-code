from django.db import models
from habits.models import Habit, HabitRecord

class AiHabitRecognition(models.Model):
    """习惯识别配置"""
    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name='recognitions', verbose_name='习惯')
    description = models.TextField(blank=True, null=True, verbose_name='描述')
    prompt = models.TextField(blank=True, null=True, verbose_name='提示词')
    recognition_type = models.CharField(max_length=50, verbose_name='识别类型')
    status = models.IntegerField(default=1, verbose_name='状态')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    is_deleted = models.BooleanField(default=False, verbose_name='是否删除')

    class Meta:
        db_table = 'ai_habit_recognitions'
        verbose_name = '习惯识别配置'
        verbose_name_plural = verbose_name

class AiRecognitionRecord(models.Model):
    """识别记录"""
    recognition = models.ForeignKey(AiHabitRecognition, on_delete=models.CASCADE, related_name='records', verbose_name='识别配置')
    habit_record = models.OneToOneField(HabitRecord, on_delete=models.CASCADE, related_name='ai_recognition', verbose_name='习惯记录')
    result = models.BooleanField(verbose_name='识别结果')
    confidence = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='置信度')
    details = models.TextField(blank=True, null=True, verbose_name='详细信息')
    recognition_time = models.DateTimeField(verbose_name='识别时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    is_deleted = models.BooleanField(default=False, verbose_name='是否删除')

    class Meta:
        db_table = 'ai_recognition_records'
        verbose_name = '识别记录'
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=['recognition', 'recognition_time']),
            models.Index(fields=['result']),
        ]

class AiRecognitionImage(models.Model):
    """识别图片"""
    recognition_record = models.ForeignKey(AiRecognitionRecord, on_delete=models.CASCADE, related_name='images', verbose_name='识别记录')
    image_url = models.TextField(verbose_name='图片URL')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    is_deleted = models.BooleanField(default=False, verbose_name='是否删除')

    class Meta:
        db_table = 'ai_recognition_images'
        verbose_name = '识别图片'
        verbose_name_plural = verbose_name

class AiRuleDefinition(models.Model):
    """规则定义"""
    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name='rules', verbose_name='习惯')
    rule_desc = models.TextField(blank=True, null=True, verbose_name='规则描述')
    rule_type = models.CharField(max_length=50, verbose_name='规则类型')
    value = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='值')
    operation = models.CharField(max_length=50, verbose_name='操作')
    source = models.CharField(max_length=50, verbose_name='来源')
    status = models.IntegerField(default=1, verbose_name='状态')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    is_deleted = models.BooleanField(default=False, verbose_name='是否删除')

    class Meta:
        db_table = 'ai_rule_definitions'
        verbose_name = '规则定义'
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=['habit', 'status']),
            models.Index(fields=['source']),
        ]

class AiRuleExecution(models.Model):
    """规则执行记录"""
    recognition_record = models.ForeignKey(AiRecognitionRecord, on_delete=models.CASCADE, related_name='rule_executions', verbose_name='识别记录')
    rule = models.ForeignKey(AiRuleDefinition, on_delete=models.CASCADE, related_name='executions', verbose_name='规则')
    base_points = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='基础积分')
    final_points = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='最终积分')
    calculation = models.TextField(blank=True, null=True, verbose_name='计算过程')
    execution_time = models.DateTimeField(verbose_name='执行时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    is_deleted = models.BooleanField(default=False, verbose_name='是否删除')

    class Meta:
        db_table = 'ai_rule_executions'
        verbose_name = '规则执行记录'
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=['recognition_record', 'execution_time']),
            models.Index(fields=['rule']),
        ]

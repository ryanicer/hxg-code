from django.db import models
from django.db.models import JSONField, Q

# Create your models here.

class ChildStatistics(models.Model):
    """儿童统计数据表"""
    PERIOD_CHOICES = (
        ('daily', '每日'),
        ('weekly', '每周'),
        ('monthly', '每月'),
        ('yearly', '每年'),
    )
    
    child = models.ForeignKey('users.Child', on_delete=models.CASCADE, verbose_name='儿童')
    period_type = models.CharField(max_length=20, choices=PERIOD_CHOICES, verbose_name='周期类型')
    start_date = models.DateField(verbose_name='统计开始日期')
    end_date = models.DateField(verbose_name='统计结束日期')
    overall_completion_rate = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='总体完成率')
    previous_completion_rate = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='上一周期完成率')
    change_rate = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='变化率')
    star_rating = models.IntegerField(verbose_name='星级评定(1-5)')
    best_habit = models.ForeignKey('habits.Habit', on_delete=models.CASCADE, related_name='best_habits', verbose_name='最佳习惯')
    best_habit_data = JSONField(verbose_name='最佳习惯数据')
    concern_habit = models.ForeignKey('habits.Habit', on_delete=models.CASCADE, related_name='concern_habits', verbose_name='需关注习惯')
    concern_habit_data = JSONField(verbose_name='需关注习惯数据')
    breakthrough_habit = models.ForeignKey('habits.Habit', on_delete=models.CASCADE, related_name='breakthrough_habits', null=True, blank=True, verbose_name='突破习惯')
    breakthrough_habit_data = JSONField(null=True, blank=True, verbose_name='突破习惯数据')
    trend_data = JSONField(verbose_name='趋势数据')
    habits_comparison_data = JSONField(verbose_name='习惯对比数据')
    recommendations = models.TextField(verbose_name='AI建议内容')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    is_deleted = models.BooleanField(default=False, verbose_name='是否删除')

    class Meta:
        verbose_name = '儿童统计数据'
        verbose_name_plural = verbose_name
        db_table = 'child_statistics'
        indexes = [
            models.Index(fields=['child'], name='cs_child_idx', condition=Q(is_deleted=False)),
            models.Index(fields=['period_type'], name='cs_period_idx', condition=Q(is_deleted=False)),
            models.Index(fields=['start_date'], name='cs_start_idx', condition=Q(is_deleted=False)),
            models.Index(fields=['end_date'], name='cs_end_idx', condition=Q(is_deleted=False)),
        ]

    def __str__(self):
        return f"{self.child.nickname}的{self.get_period_type_display()}统计({self.start_date}~{self.end_date})"


class HabitStatistics(models.Model):
    """习惯统计数据表"""
    PERIOD_CHOICES = (
        ('daily', '每日'),
        ('weekly', '每周'),
        ('monthly', '每月'),
        ('yearly', '每年'),
    )
    
    habit = models.ForeignKey('habits.Habit', on_delete=models.CASCADE, verbose_name='习惯')
    child = models.ForeignKey('users.Child', on_delete=models.CASCADE, verbose_name='儿童')
    period_type = models.CharField(max_length=20, choices=PERIOD_CHOICES, verbose_name='周期类型')
    start_date = models.DateField(verbose_name='统计开始日期')
    end_date = models.DateField(verbose_name='统计结束日期')
    required_count = models.IntegerField(verbose_name='应完成次数')
    completed_count = models.IntegerField(verbose_name='实际完成次数')
    completion_rate = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='完成率')
    previous_completion_rate = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='上一周期完成率')
    change_rate = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='变化率')
    max_streak = models.IntegerField(verbose_name='最长连续完成天数')
    current_streak = models.IntegerField(verbose_name='当前连续完成天数')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    is_deleted = models.BooleanField(default=False, verbose_name='是否删除')

    class Meta:
        verbose_name = '习惯统计数据'
        verbose_name_plural = verbose_name
        db_table = 'habit_statistics'
        indexes = [
            models.Index(fields=['habit'], name='hs_habit_idx', condition=Q(is_deleted=False)),
            models.Index(fields=['child'], name='hs_child_idx', condition=Q(is_deleted=False)),
            models.Index(fields=['period_type'], name='hs_period_idx', condition=Q(is_deleted=False)),
            models.Index(fields=['start_date'], name='hs_start_idx', condition=Q(is_deleted=False)),
            models.Index(fields=['end_date'], name='hs_end_idx', condition=Q(is_deleted=False)),
        ]

    def __str__(self):
        return f"{self.child.nickname}的{self.habit.name}习惯统计({self.start_date}~{self.end_date})"


class StatisticsReport(models.Model):
    """统计报告表"""
    REPORT_TYPE_CHOICES = (
        ('weekly', '周报'),
        ('monthly', '月报'),
        ('quarterly', '季报'),
        ('yearly', '年报'),
        ('custom', '自定义'),
    )
    
    child = models.ForeignKey('users.Child', on_delete=models.CASCADE, verbose_name='儿童')
    report_type = models.CharField(max_length=20, choices=REPORT_TYPE_CHOICES, verbose_name='报告类型')
    period_start = models.DateField(verbose_name='周期开始日期')
    period_end = models.DateField(verbose_name='周期结束日期')
    summary = models.TextField(verbose_name='总结')
    key_improvements = models.TextField(verbose_name='关键进步')
    attention_areas = models.TextField(verbose_name='需注意领域')
    behavior_patterns = models.TextField(verbose_name='行为模式')
    recommendations = models.TextField(verbose_name='建议')
    report_image = models.CharField(max_length=255, null=True, blank=True, verbose_name='报告图片')
    report_pdf = models.CharField(max_length=255, null=True, blank=True, verbose_name='报告PDF')
    is_read = models.BooleanField(default=False, verbose_name='是否已读')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    is_deleted = models.BooleanField(default=False, verbose_name='是否删除')

    class Meta:
        verbose_name = '统计报告'
        verbose_name_plural = verbose_name
        db_table = 'statistics_reports'
        indexes = [
            models.Index(fields=['child'], name='sr_child_idx', condition=Q(is_deleted=False)),
            models.Index(fields=['report_type'], name='sr_type_idx', condition=Q(is_deleted=False)),
            models.Index(fields=['period_start'], name='sr_start_idx', condition=Q(is_deleted=False)),
            models.Index(fields=['period_end'], name='sr_end_idx', condition=Q(is_deleted=False)),
            models.Index(fields=['is_read'], name='sr_read_idx', condition=Q(is_deleted=False)),
        ]

    def __str__(self):
        return f"{self.child.nickname}的{self.get_report_type_display()}({self.period_start}~{self.period_end})"

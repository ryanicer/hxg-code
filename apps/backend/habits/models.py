from django.db import models
from users.models.child import Child

class Habit(models.Model):
    """习惯定义表"""
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='habits', verbose_name='儿童用户')
    name = models.CharField(max_length=100, verbose_name='习惯名称')
    description = models.TextField(blank=True, null=True, verbose_name='习惯描述')
    category = models.CharField(max_length=50, blank=True, null=True, verbose_name='习惯分类')
    points = models.IntegerField(default=0, verbose_name='基础积分值')
    start_time = models.TimeField(verbose_name='开始时间')
    end_time = models.TimeField(verbose_name='结束时间')
    repeat_type = models.CharField(max_length=20, verbose_name='重复类型',
                                 choices=[('daily', '每天'),
                                        ('weekday', '工作日'),
                                        ('custom', '自定义')])
    repeat_detail = models.JSONField(blank=True, null=True, verbose_name='重复详情')  # 存储周几（1-7）
    status = models.SmallIntegerField(default=0, verbose_name='状态',
                                    choices=[(0, '启用'),
                                           (1, '暂停'),
                                           (2, '删除')])
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'habits'
        verbose_name = '习惯'
        verbose_name_plural = '习惯'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.child.nickname}的习惯：{self.name}"


class HabitRecord(models.Model):
    """习惯执行记录表"""
    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name='records', verbose_name='习惯')
    execution_date = models.DateField(null=False, verbose_name='执行日期')
    start_time = models.DateTimeField(null=False, verbose_name='开始时间')
    end_time = models.DateTimeField(null=False, verbose_name='结束时间')
    status = models.CharField(max_length=20, null=False, verbose_name='状态',
                            choices=[('pending', '待执行'),
                                   ('executing', '执行中'),
                                   ('completed', '已完成'),
                                   ('failed', '未完成')])
    ai_confidence = models.FloatField(null=True, blank=True, verbose_name='AI置信度')
    confirmed_by = models.CharField(max_length=20, blank=True, null=True, verbose_name='确认方式')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'habit_records'
        verbose_name = '习惯执行记录'
        verbose_name_plural = '习惯执行记录'
        ordering = ['-execution_date', '-start_time']

    def __str__(self):
        return f"{self.habit.name} - {self.execution_date}"

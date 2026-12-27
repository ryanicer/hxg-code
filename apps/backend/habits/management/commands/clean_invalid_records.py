from django.core.management.base import BaseCommand
from django.utils import timezone
from habits.models import HabitRecord
from datetime import datetime, timedelta

class Command(BaseCommand):
    help = '清理无效的习惯执行记录'

    def handle(self, *args, **options):
        # 获取所有执行记录
        records = HabitRecord.objects.all()
        deleted_count = 0

        for record in records:
            # 获取习惯创建时间
            habit_created_at = record.habit.created_at
            # 如果记录的执行日期是在习惯创建的当天
            if record.execution_date == habit_created_at.date():
                self.stdout.write(f"删除记录 ID: {record.id}, 习惯: {record.habit.name}, 执行日期: {record.execution_date}")
                record.delete()
                deleted_count += 1

        self.stdout.write(self.style.SUCCESS(f'成功删除 {deleted_count} 条无效记录'))

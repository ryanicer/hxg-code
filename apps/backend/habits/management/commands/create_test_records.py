from django.core.management.base import BaseCommand
from django.utils import timezone
from habits.models import Habit, HabitRecord
from datetime import datetime, timedelta
import random

class Command(BaseCommand):
    help = '创建测试用的历史习惯记录'

    def handle(self, *args, **options):
        # 获取所有启用的习惯
        habits = Habit.objects.filter(status=0)
        if not habits:
            self.stdout.write(self.style.ERROR('没有找到启用的习惯'))
            return

        # 生成过去30天的记录
        today = timezone.now().date()
        for i in range(30):
            date = today - timedelta(days=i)
            self.stdout.write(f'正在生成 {date} 的记录...')

            for habit in habits:
                # 随机决定是否创建记录（80%的概率）
                if random.random() < 0.8:
                    # 创建执行记录，使用UTC时间
                    start_time = datetime.combine(date, habit.start_time)
                    end_time = datetime.combine(date, habit.end_time)
                    
                    # 随机选择状态
                    status_choices = ['pending', 'executing', 'completed', 'failed']
                    weights = [0.1, 0.1, 0.4, 0.4]  # 10% pending, 10% executing, 40% completed, 40% failed
                    status = random.choices(status_choices, weights=weights)[0]
                    
                    # 如果状态是completed或failed，添加AI置信度
                    ai_confidence = None
                    if status in ['completed', 'failed']:
                        ai_confidence = random.uniform(0.6, 1.0)
                    
                    # 检查是否已存在记录
                    record, created = HabitRecord.objects.get_or_create(
                        habit=habit,
                        execution_date=date,
                        defaults={
                            'start_time': start_time,
                            'end_time': end_time,
                            'status': status,
                            'ai_confidence': ai_confidence
                        }
                    )
                    
                    if not created:
                        record.status = status
                        record.ai_confidence = ai_confidence
                        record.save()
                    
                    self.stdout.write(f'  - 创建/更新记录: {habit.name}, 状态: {status}, AI置信度: {ai_confidence}')

        self.stdout.write(self.style.SUCCESS('测试数据生成完成！'))

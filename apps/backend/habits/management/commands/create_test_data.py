from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta, datetime
from users.models import Child
from habits.models import Habit, HabitRecord
import random

class Command(BaseCommand):
    help = '创建测试用的习惯和习惯记录'

    def add_arguments(self, parser):
        parser.add_argument('--child-id', type=int, help='指定儿童ID')
        parser.add_argument('--days', type=int, default=7, help='生成多少天的记录')

    def handle(self, *args, **options):
        child_id = options['child_id']
        days = options['days']

        try:
            child = Child.objects.get(id=child_id)
        except Child.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'找不到ID为{child_id}的儿童'))
            return

        # 创建一些习惯
        habits_data = [
            {
                'name': '早起', 
                'points': 30, 
                'description': '每天7点前起床',
                'start_time': '06:00:00',
                'end_time': '07:00:00'
            },
            {
                'name': '刷牙', 
                'points': 20, 
                'description': '早晚刷牙',
                'start_time': '07:00:00',
                'end_time': '07:30:00'
            },
            {
                'name': '整理房间', 
                'points': 40, 
                'description': '整理床铺和房间',
                'start_time': '08:00:00',
                'end_time': '09:00:00'
            },
            {
                'name': '完成作业', 
                'points': 50, 
                'description': '按时完成当天作业',
                'start_time': '16:00:00',
                'end_time': '18:00:00'
            },
            {
                'name': '运动', 
                'points': 35, 
                'description': '进行30分钟以上的运动',
                'start_time': '17:00:00',
                'end_time': '18:00:00'
            },
            {
                'name': '阅读', 
                'points': 45, 
                'description': '阅读30分钟',
                'start_time': '20:00:00',
                'end_time': '21:00:00'
            }
        ]

        created_habits = []
        for habit_data in habits_data:
            habit, created = Habit.objects.get_or_create(
                child=child,
                name=habit_data['name'],
                defaults={
                    'points': habit_data['points'],
                    'description': habit_data['description'],
                    'start_time': habit_data['start_time'],
                    'end_time': habit_data['end_time'],
                    'repeat_type': 'daily'  # 默认每天重复
                }
            )
            created_habits.append(habit)
            action = '创建' if created else '已存在'
            self.stdout.write(f'{action}习惯: {habit.name}')

        # 为每个习惯创建记录
        now = timezone.now()
        status_choices = ['pending', 'completed', 'failed']
        confirm_choices = ['parent', 'ai']

        for day in range(days):
            date = (now - timedelta(days=day)).date()
            for habit in created_habits:
                # 70%概率创建记录
                if random.random() < 0.7:
                    # 根据习惯的设定时间创建记录
                    record_date = date.strftime('%Y-%m-%d')
                    start_time = timezone.make_aware(
                        datetime.strptime(f"{record_date} {habit.start_time}", '%Y-%m-%d %H:%M:%S')
                    )
                    end_time = timezone.make_aware(
                        datetime.strptime(f"{record_date} {habit.end_time}", '%Y-%m-%d %H:%M:%S')
                    )

                    status = random.choices(
                        status_choices, 
                        weights=[0.2, 0.6, 0.2]  # 20%待确认，60%已完成，20%未完成
                    )[0]

                    record = HabitRecord.objects.create(
                        habit=habit,
                        execution_date=date,
                        start_time=start_time,
                        end_time=end_time,
                        status=status,
                        confirmed_by=random.choice(confirm_choices) if status == 'completed' else None,
                        ai_confidence=random.uniform(0.7, 0.95) if status != 'failed' else random.uniform(0.3, 0.6)
                    )
                    self.stdout.write(f'创建记录: {habit.name} - {date} - {status}')

        self.stdout.write(self.style.SUCCESS('测试数据创建完成！'))

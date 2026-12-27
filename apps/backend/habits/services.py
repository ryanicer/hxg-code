from datetime import datetime, date, time, timedelta
from django.db import transaction
from django.utils import timezone
from .models import Habit, HabitRecord
import logging
from django.db.models import Q, Count

class HabitService:
    @staticmethod
    def get_habit_schedule(habit, date):
        """判断习惯在指定日期是否需要执行"""
        should_execute = False
        
        # 根据重复类型判断是否应该执行
        if habit.repeat_type == 'daily':
            should_execute = True
        elif habit.repeat_type == 'weekday':
            should_execute = date.weekday() < 5  # 0-4 表示周一到周五
        elif habit.repeat_type == 'custom' and habit.repeat_detail:
            # repeat_detail存储1-7，而weekday()返回0-6
            should_execute = (date.weekday() + 1) in habit.repeat_detail
            
        return should_execute

    @staticmethod
    def create_today_habit_records(date):
        """为指定日期创建所有习惯的执行记录"""
        # 获取所有启用状态的习惯
        active_habits = Habit.objects.filter(status=0)
        created_records = []
        
        for habit in active_habits:
            # 判断今天是否需要执行
            if HabitService.get_habit_schedule(habit, date):
                # 检查是否已存在记录
                exists = HabitRecord.objects.filter(
                    habit=habit,
                    execution_date=date
                ).exists()
                
                if not exists:
                    # 创建执行记录，使用UTC时间
                    from datetime import timedelta
                    # 将本地时间转换为UTC时间（减去8小时）
                    utc_offset = timedelta(hours=8)
                    start_time = datetime.combine(date, habit.start_time) - utc_offset
                    end_time = datetime.combine(date, habit.end_time) - utc_offset
                    
                    # 添加UTC时区信息
                    from datetime import timezone as dt_timezone
                    start_time = start_time.replace(tzinfo=dt_timezone.utc)
                    end_time = end_time.replace(tzinfo=dt_timezone.utc)
                    
                    record = HabitRecord.objects.create(
                        habit=habit,
                        execution_date=date,
                        start_time=start_time,
                        end_time=end_time,
                        status='pending'
                    )
                    created_records.append(record)
        
        return created_records

    @staticmethod
    def update_executing_status():
        """更新所有应该开始执行的记录状态"""
        now = timezone.now()
        logger = logging.getLogger(__name__)
        logger.info(f"检查需要开始执行的记录: now={now}")
        
        # 查找所有应该开始执行的记录
        pending_records = HabitRecord.objects.filter(
            status='pending',
            start_time__lte=now,
            end_time__gt=now
        )
        logger.info(f"找到记录数: {pending_records.count()}")
        logger.info(f"记录详情: {[(r.id, r.start_time, r.end_time) for r in pending_records]}")
        
        # 更新状态为执行中
        for record in pending_records:
            try:
                record.status = 'executing'
                record.save()
                logger.info(f"更新状态为executing成功: id={record.id}")
            except Exception as e:
                logger.error(f"更新状态为executing失败: id={record.id}, error={str(e)}")

    @staticmethod
    def update_ai_confidence():
        """为过期且没有AI置信度的记录生成置信度"""
        now = timezone.now()
        logger = logging.getLogger(__name__)
        logger.info(f"检查需要生成AI置信度的记录: now={now}")
        
        # 查找所有已过期且没有AI置信度的记录
        records = HabitRecord.objects.filter(
            end_time__lt=now,
            ai_confidence__isnull=True
        )
        logger.info(f"找到记录数: {records.count()}")
        logger.info(f"记录详情: {[(r.id, r.status, r.end_time) for r in records]}")
        
        # 生成AI置信度
        for record in records:
            logger.info(f"处理记录: id={record.id}, end_time={record.end_time}")
            try:
                # 调用simulate_ai_confirmation来生成置信度
                HabitRecordService.simulate_ai_confirmation(record.id)
                logger.info(f"生成AI置信度成功: id={record.id}")
            except Exception as e:
                logger.error(f"生成AI置信度失败: id={record.id}, error={str(e)}")

    @staticmethod
    def validate_time_conflict(child_id, start_time, end_time, exclude_habit_id=None):
        """
        验证新习惯的时间是否与已有习惯冲突
        
        Args:
            child_id: 儿童ID
            start_time: 开始时间
            end_time: 结束时间
            exclude_habit_id: 排除的习惯ID（用于编辑习惯时）
            
        Returns:
            bool: True表示有冲突，False表示无冲突
        """
        logger = logging.getLogger(__name__)
        logger.info(f"检查时间冲突: child_id={child_id}, start_time={start_time}, end_time={end_time}, exclude_habit_id={exclude_habit_id}")
        
        # 查找该儿童的所有启用状态的习惯
        habits = Habit.objects.filter(
            child_id=child_id,
            status=0
        )
        
        # 如果是编辑习惯，排除当前习惯
        if exclude_habit_id:
            habits = habits.exclude(id=exclude_habit_id)
            
        # 检查每个习惯的时间是否有重叠
        for habit in habits:
            logger.info(f"检查习惯: id={habit.id}, start_time={habit.start_time}, end_time={habit.end_time}")
            
            # 两个时间段有重叠的条件：
            # 1. 新习惯的开始时间在已有习惯的时间段内（不包括结束时间点）
            # 2. 新习惯的结束时间在已有习惯的时间段内（不包括开始时间点）
            # 3. 新习惯的时间段完全包含已有习惯的时间段
            if (start_time < habit.end_time and end_time > habit.start_time):
                logger.info(f"发现时间冲突: 与习惯{habit.id}冲突")
                return True
                
        logger.info("没有发现时间冲突")
        return False

    @staticmethod
    def update_executing_status():
        """更新所有应该开始执行的记录状态"""
        now = timezone.now()
        logger = logging.getLogger(__name__)
        logger.info(f"检查需要开始执行的记录: now={now}")
        
        # 查找所有应该开始执行的记录
        pending_records = HabitRecord.objects.filter(
            status='pending',
            start_time__lte=now,
            end_time__gt=now
        )
        logger.info(f"找到记录数: {pending_records.count()}")
        logger.info(f"记录详情: {[(r.id, r.start_time, r.end_time) for r in pending_records]}")
        
        # 更新状态为执行中
        for record in pending_records:
            try:
                record.status = 'executing'
                record.save()
                logger.info(f"更新状态为executing成功: id={record.id}")
            except Exception as e:
                logger.error(f"更新状态为executing失败: id={record.id}, error={str(e)}")

    @staticmethod
    def update_ai_confidence():
        """为过期且没有AI置信度的记录生成置信度"""
        now = timezone.now()
        logger = logging.getLogger(__name__)
        logger.info(f"检查需要生成AI置信度的记录: now={now}")
        
        # 查找所有已过期且没有AI置信度的记录
        records = HabitRecord.objects.filter(
            end_time__lt=now,
            ai_confidence__isnull=True
        )
        logger.info(f"找到记录数: {records.count()}")
        logger.info(f"记录详情: {[(r.id, r.status, r.end_time) for r in records]}")
        
        # 生成AI置信度
        for record in records:
            logger.info(f"处理记录: id={record.id}, end_time={record.end_time}")
            try:
                # 调用simulate_ai_confirmation来生成置信度
                HabitRecordService.simulate_ai_confirmation(record.id)
                logger.info(f"生成AI置信度成功: id={record.id}")
            except Exception as e:
                logger.error(f"生成AI置信度失败: id={record.id}, error={str(e)}")

class HabitRecordService:
    @staticmethod
    def update_record_status(record_id, new_status, ai_confidence=None, confirmed_by='parent'):
        """更新习惯记录状态"""
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            with transaction.atomic():
                record = HabitRecord.objects.select_for_update().get(id=record_id)
                logger.info(f"找到记录: ID={record_id}, 当前状态={record.status}, 新状态={new_status}")
                
                # 获取当前时间
                now = timezone.localtime()
                logger.info(f"当前时间: {now}, 记录时间: {record.start_time} - {record.end_time}")
                
                # 验证新状态的有效性
                valid_statuses = ['pending', 'executing', 'completed', 'failed']
                if new_status not in valid_statuses:
                    logger.warning(f"无效的状态值: {new_status}")
                    raise ValueError(f'Invalid status value: {new_status}')
                
                # 更新记录状态
                record.status = new_status
                
                # 如果提供了AI置信度，更新它
                if ai_confidence is not None:
                    record.ai_confidence = ai_confidence
                
                # 记录确认方式
                record.confirmed_by = confirmed_by
                
                record.save()
                logger.info(f"状态更新成功: {record.status}")
                
                # 如果习惯完成，添加积分
                if new_status == 'completed':
                    from points.services import PointService
                    try:
                        success = PointService.add_points_for_habit(record)
                        if not success:
                            logger.info(f"该习惯记录已添加过积分，跳过: record_id={record_id}")
                    except Exception as e:
                        logger.error(f"添加积分失败: record_id={record_id}, error={str(e)}")
                        raise ValueError('Failed to add points for completed habit')
                
                return record
                
        except HabitRecord.DoesNotExist:
            logger.error(f"找不到记录: ID={record_id}")
            raise ValueError(f'Record not found: {record_id}')
        except Exception as e:
            logger.error(f"更新状态失败: ID={record_id}, error={str(e)}")
            raise

    @staticmethod
    def simulate_ai_confirmation(record_id):
        """
        模拟AI确认过程，生成一个置信度作为参考
        :param record_id: 记录ID
        :return: 更新后的记录
        """
        import random
        import logging
        logger = logging.getLogger(__name__)
        
        # 生成一个随机置信度（0.6-0.95）
        confidence = random.uniform(0.6, 0.95)
        logger.info(f"生成AI置信度: record_id={record_id}, confidence={confidence}")
        
        try:
            record = HabitRecord.objects.get(id=record_id)
            record.ai_confidence = confidence
            record.save()
            logger.info(f"更新AI置信度成功: record_id={record_id}, ai_confidence={record.ai_confidence}")
            return record
        except Exception as e:
            logger.error(f"更新AI置信度失败: record_id={record_id}, error={str(e)}")
            raise

    @staticmethod
    def get_today_records(child_id):
        """获取指定儿童今天的习惯记录"""
        today = timezone.now().date()
        return HabitRecord.objects.filter(
            habit__child_id=child_id,
            execution_date=today
        ).select_related('habit').order_by('start_time')

    @staticmethod
    def get_records_by_date_range(child_id, start_date, end_date):
        """获取指定儿童在日期范围内的习惯记录"""
        return HabitRecord.objects.filter(
            habit__child_id=child_id,
            execution_date__range=[start_date, end_date]
        ).select_related('habit').order_by('execution_date', 'start_time')

    @staticmethod
    def auto_confirm_executing_records():
        """
        自动确认正在执行中的记录
        每5分钟对执行中的记录进行一次模拟AI确认
        """
        now = timezone.now()
        
        # 获取所有执行中且已经过去5分钟的记录
        executing_records = HabitRecord.objects.filter(
            status='executing',
            start_time__lte=now - timedelta(minutes=5)
        )
        
        for record in executing_records:
            HabitRecordService.simulate_ai_confirmation(record.id)

    @staticmethod
    def calculate_ai_confidence(confidences):
        """
        计算最终的AI置信度
        去除最高最低值后的加权平均
        """
        if not confidences or len(confidences) < 3:
            return None
            
        # 排序并去除最高最低值
        sorted_conf = sorted(confidences)[1:-1]
        
        # 计算加权平均
        weights = [i+1 for i in range(len(sorted_conf))]  # 越后面的样本权重越大
        total_weight = sum(weights)
        
        weighted_sum = sum(c * w for c, w in zip(sorted_conf, weights))
        return weighted_sum / total_weight

    @staticmethod
    def get_weekly_summary(child_id, start_date=None):
        """
        获取指定儿童的周统计数据
        """
        if start_date is None:
            # 获取本周一
            today = datetime.now().date()
            start_date = today - timedelta(days=today.weekday())
            
        end_date = start_date + timedelta(days=6)
        
        records = HabitRecord.objects.filter(
            habit__child_id=child_id,
            execution_date__range=[start_date, end_date]
        )
        
        summary = {
            'total': records.count(),
            'completed': records.filter(status='completed').count(),
            'failed': records.filter(status='failed').count(),
            'pending': records.filter(status='pending').count(),
            'executing': records.filter(status='executing').count(),
        }
        
        return summary

    @staticmethod
    def get_unconfirmed_dates(child_id, start_date=None, end_date=None):
        """
        获取指定儿童在日期范围内有待确认记录的日期列表
        
        Args:
            child_id: 儿童ID
            start_date: 开始日期，可选
            end_date: 结束日期，可选
            
        Returns:
            List[Dict]: 每个日期及其待确认记录数的列表
        """
        # 构建查询条件
        query = Q(
            habit__child_id=child_id,
            status__in=['pending', 'executing']
        )
        
        if start_date:
            query &= Q(execution_date__gte=start_date)
        if end_date:
            query &= Q(execution_date__lte=end_date)
            
        # 获取所有未确认的记录
        unconfirmed_records = HabitRecord.objects.filter(query)\
            .select_related('habit')\
            .order_by('execution_date')
            
        # 按日期分组，只统计真正需要执行的记录
        date_counts = {}
        for record in unconfirmed_records:
            execution_date = record.execution_date
            # 检查这个习惯在这一天是否需要执行
            if HabitService.get_habit_schedule(record.habit, execution_date):
                date_str = execution_date.strftime('%Y-%m-%d')
                date_counts[date_str] = date_counts.get(date_str, 0) + 1
            
        return [
            {
                'date': date,
                'unconfirmed_count': count
            }
            for date, count in sorted(date_counts.items())
        ]

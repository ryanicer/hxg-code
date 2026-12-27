from celery import shared_task
import logging
from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models import Q

from users.models import Child
from .services import StatisticsService
from .models import ChildStatistics, HabitStatistics

logger = logging.getLogger(__name__)

@shared_task
def generate_daily_statistics():
    """
    每日生成统计数据
    - 更新所有儿童的每周和每月统计数据
    - 仅处理有习惯记录的儿童
    """
    logger.info("开始执行每日统计数据生成任务")
    
    yesterday = timezone.now().date() - timedelta(days=1)
    
    # 获取所有有习惯记录的儿童
    children = Child.objects.filter(
        Q(habits__records__date=yesterday) & 
        Q(is_deleted=False)
    ).distinct()
    
    for child in children:
        try:
            # 生成/更新周统计
            StatisticsService.generate_child_statistics(
                child_id=child.id,
                period_type='weekly',
                end_date=yesterday
            )
            
            # 生成/更新月统计
            StatisticsService.generate_child_statistics(
                child_id=child.id,
                period_type='monthly',
                end_date=yesterday
            )
            
            # 为每个儿童的习惯生成统计数据
            habits = child.habits.filter(is_deleted=False)
            for habit in habits:
                StatisticsService.generate_habit_statistics(
                    habit_id=habit.id,
                    period_type='weekly',
                    end_date=yesterday
                )
                
                StatisticsService.generate_habit_statistics(
                    habit_id=habit.id,
                    period_type='monthly',
                    end_date=yesterday
                )
            
            logger.info(f"成功生成儿童[{child.id}]{child.nickname}的统计数据")
        except Exception as e:
            logger.error(f"生成儿童[{child.id}]{child.nickname}统计数据失败: {str(e)}")
    
    logger.info("每日统计数据生成任务完成")
    return True

@shared_task
def generate_weekly_reports():
    """生成每周报告"""
    logger.info("开始生成每周报表...")
    
    # 获取所有有效的儿童
    from users.models import Child
    children = Child.objects.filter(deleted_at=None)
    
    for child in children:
        try:
            # 确保每周统计数据已生成
            # 获取当前日期
            today = timezone.now().date()
            
            # 计算上周末日期（上周日）
            last_sunday = today - timedelta(days=today.weekday() + 1)
            
            # 检查是否已经有了该儿童上周的周统计数据
            from habit_statistics.models import ChildStatistics
            stat = ChildStatistics.objects.filter(
                child_id=child.id,
                period_type='weekly',
                end_date=last_sunday,
                is_deleted=False
            ).first()
            
            if not stat:
                # 如果没有统计数据，先生成统计数据
                from habit_statistics.services import StatisticsService
                StatisticsService.generate_child_statistics(
                    child_id=child.id,
                    period_type='weekly',
                    end_date=last_sunday
                )
            
            # 生成报告
            from habit_statistics.services import StatisticsService
            StatisticsService.generate_statistics_report(
                child_id=child.id,
                report_type='weekly',
                end_date=last_sunday
            )
            
            logger.info(f"为儿童[{child.id}]{child.nickname}生成周报成功")
        except Exception as e:
            logger.error(f"为儿童[{child.id}]{child.nickname}生成周报失败: {str(e)}")
            import traceback
            logger.error(f"错误详情: {traceback.format_exc()}")

@shared_task
def generate_monthly_reports():
    """生成每月报告"""
    logger.info("开始生成每月报表...")
    
    # 获取所有有效的儿童
    from users.models import Child
    children = Child.objects.filter(deleted_at=None)
    
    for child in children:
        try:
            # 确保每月统计数据已生成
            # 获取当前日期
            today = timezone.now().date()
            
            # 计算上月最后一天
            if today.month == 1:
                last_month_end = today.replace(year=today.year-1, month=12, day=31)
            else:
                last_month = today.month - 1
                last_month_year = today.year
                last_month_day = calendar.monthrange(last_month_year, last_month)[1]
                last_month_end = today.replace(month=last_month, day=last_month_day)
            
            # 检查是否已经有了该儿童上月的月统计数据
            from habit_statistics.models import ChildStatistics
            stat = ChildStatistics.objects.filter(
                child_id=child.id,
                period_type='monthly',
                end_date=last_month_end,
                is_deleted=False
            ).first()
            
            if not stat:
                # 如果没有统计数据，先生成统计数据
                from habit_statistics.services import StatisticsService
                StatisticsService.generate_child_statistics(
                    child_id=child.id,
                    period_type='monthly',
                    end_date=last_month_end
                )
            
            # 生成报告
            from habit_statistics.services import StatisticsService
            StatisticsService.generate_statistics_report(
                child_id=child.id,
                report_type='monthly',
                end_date=last_month_end
            )
            
            logger.info(f"为儿童[{child.id}]{child.nickname}生成月报成功")
        except Exception as e:
            logger.error(f"为儿童[{child.id}]{child.nickname}生成月报失败: {str(e)}")
            import traceback
            logger.error(f"错误详情: {traceback.format_exc()}")

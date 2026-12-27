"""
报告服务模块
提供报告生成和分析的相关功能
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any

from django.utils import timezone
from django.db.models import Avg, Count, Q

# 配置日志
logger = logging.getLogger(__name__)


def generate_weekly_statistics(child_id: int) -> Dict[str, Any]:
    """
    生成孩子的周统计数据
    
    参数:
        child_id: 孩子ID
        
    返回:
        包含统计信息的字典
    """
    try:
        from django.apps import apps
        Habit = apps.get_model('habits', 'Habit')
        HabitCompletion = apps.get_model('habits', 'HabitCompletion')
        
        # 1. 获取时间范围 - 过去一周
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=7)
        
        # 2. 获取孩子的所有习惯
        habits = Habit.objects.filter(child_id=child_id, is_deleted=False)
        
        if not habits.exists():
            return {
                "period": f"{start_date.strftime('%Y-%m-%d')} 至 {end_date.strftime('%Y-%m-%d')}",
                "habits_count": 0,
                "overall_completion_rate": 0,
                "habits_data": [],
                "best_day": None,
                "worst_day": None,
                "streak_info": {"current_streak": 0, "max_streak": 0}
            }
        
        # 3. 获取本周期完成记录
        completions = HabitCompletion.objects.filter(
            habit__in=habits,
            completed_date__gte=start_date,
            completed_date__lte=end_date
        )
        
        # 4. 计算总体完成率
        total_records = completions.count()
        completed_records = completions.filter(completed=True).count()
        
        overall_completion_rate = 0
        if total_records > 0:
            overall_completion_rate = round((completed_records / total_records) * 100)
        
        # 5. 计算每个习惯的详细统计
        habits_data = []
        
        for habit in habits:
            habit_completions = completions.filter(habit=habit)
            total = habit_completions.count()
            completed = habit_completions.filter(completed=True).count()
            
            completion_rate = 0
            if total > 0:
                completion_rate = (completed / total) * 100
            
            habits_data.append({
                'id': habit.id,
                'name': habit.name,
                'completion_rate': round(completion_rate),
                'total_records': total,
                'completed_records': completed
            })
        
        # 6. 计算每天的完成情况
        day_stats = {}
        for i in range(7):
            day = start_date + timedelta(days=i)
            day_str = day.strftime('%Y-%m-%d')
            day_completions = completions.filter(completed_date=day)
            
            total = day_completions.count()
            completed = day_completions.filter(completed=True).count()
            
            rate = 0
            if total > 0:
                rate = (completed / total) * 100
                
            day_stats[day_str] = {
                'date': day_str,
                'weekday': day.strftime('%A'),
                'total': total,
                'completed': completed,
                'rate': round(rate)
            }
        
        # 7. 找出最好和最差的日子
        best_day = None
        worst_day = None
        best_rate = -1
        worst_rate = 101
        
        for day, stats in day_stats.items():
            if stats['total'] > 0:
                if stats['rate'] > best_rate:
                    best_rate = stats['rate']
                    best_day = stats
                
                if stats['rate'] < worst_rate:
                    worst_rate = stats['rate']
                    worst_day = stats
        
        # 8. 计算连续完成天数
        # 这里简化处理，只考虑完成率超过50%的天算作"完成"
        day_status = []
        for i in range(7):
            day = start_date + timedelta(days=i)
            day_str = day.strftime('%Y-%m-%d')
            if day_str in day_stats and day_stats[day_str]['total'] > 0:
                day_status.append(1 if day_stats[day_str]['rate'] >= 50 else 0)
            else:
                day_status.append(0)
        
        # 计算当前连续天数
        current_streak = 0
        for status in reversed(day_status):
            if status == 1:
                current_streak += 1
            else:
                break
        
        # 计算最大连续天数
        max_streak = 0
        streak = 0
        for status in day_status:
            if status == 1:
                streak += 1
                max_streak = max(max_streak, streak)
            else:
                streak = 0
        
        return {
            "period": f"{start_date.strftime('%Y-%m-%d')} 至 {end_date.strftime('%Y-%m-%d')}",
            "habits_count": habits.count(),
            "overall_completion_rate": overall_completion_rate,
            "habits_data": habits_data,
            "daily_stats": day_stats,
            "best_day": best_day,
            "worst_day": worst_day,
            "streak_info": {
                "current_streak": current_streak,
                "max_streak": max_streak
            }
        }
        
    except Exception as e:
        logger.error(f"生成周统计数据失败: {str(e)}")
        return {
            "error": "生成统计数据时发生错误",
            "message": str(e)
        }

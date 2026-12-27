import json
import logging
import os
from datetime import datetime, timedelta
from django.db.models import Avg, Count, Sum, F, Q, Max, Case, When, Value, BooleanField
from django.db.models.functions import TruncDate
from django.db import models, transaction
from django.apps import apps
from django.utils import timezone
from habits.models import Habit, HabitRecord
from .models import ChildStatistics, HabitStatistics, StatisticsReport

logger = logging.getLogger(__name__)

class StatisticsService:
    """统计服务类，用于生成各类统计数据"""
    
    @classmethod
    def generate_child_statistics(cls, child_id, period_type, end_date=None):
        """
        生成儿童统计数据
        
        Args:
            child_id: 儿童ID
            period_type: 周期类型 (weekly/monthly)
            end_date: 结束日期，默认为昨天
            
        Returns:
            ChildStatistics: 生成的儿童统计数据对象
        """
        from users.models import Child
        
        # 设置默认结束日期为昨天
        if not end_date:
            end_date = timezone.now().date() - timedelta(days=1)
        elif isinstance(end_date, str):
            end_date = datetime.fromisoformat(end_date).date()
            
        # 根据周期类型确定开始日期
        if period_type == 'weekly':
            start_date = end_date - timedelta(days=6)  # 一周7天
        elif period_type == 'monthly':
            # 获取上个月的同一天
            if end_date.month == 1:
                start_date = end_date.replace(year=end_date.year-1, month=12, day=1)
            else:
                start_date = end_date.replace(month=end_date.month-1, day=1)
        else:
            raise ValueError(f"不支持的周期类型: {period_type}")
            
        # 获取儿童对象
        try:
            child = Child.objects.get(id=child_id, deleted_at=None)
        except Child.DoesNotExist:
            logger.error(f"儿童不存在或已删除: {child_id}")
            raise ValueError(f"儿童不存在或已删除: {child_id}")
            
        # 获取上一周期的统计数据
        previous_stats = cls._get_previous_period_stats(child_id, period_type, start_date)
        
        # 计算当前周期的总体完成率
        overall_completion_rate = cls._calculate_overall_completion_rate(child_id, start_date, end_date)
        
        # 计算变化率
        previous_completion_rate = previous_stats.get('overall_completion_rate', 0) if previous_stats else 0
        if previous_completion_rate > 0:
            change_rate = (overall_completion_rate - previous_completion_rate) / previous_completion_rate * 100
        else:
            change_rate = 0
            
        # 计算星级评定 (1-5星)
        star_rating = cls._calculate_star_rating(overall_completion_rate)
        
        # 获取最佳习惯
        best_habit_id, best_habit_data = cls._get_best_habit(child_id, start_date, end_date)
        
        # 获取需关注习惯
        concern_habit_id, concern_habit_data = cls._get_concern_habit(child_id, start_date, end_date)
        
        # 获取突破习惯
        breakthrough_habit_id, breakthrough_habit_data = cls._get_breakthrough_habit(
            child_id, start_date, end_date, previous_stats
        )
        
        # 获取习惯实例
        from habits.models import Habit
        best_habit = Habit.objects.get(id=best_habit_id) if best_habit_id else None
        concern_habit = Habit.objects.get(id=concern_habit_id) if concern_habit_id else None
        breakthrough_habit = Habit.objects.get(id=breakthrough_habit_id) if breakthrough_habit_id else None
        
        # 确保有习惯数据时才设置习惯对象
        if best_habit is None or concern_habit is None:
            # 检查孩子是否有任何习惯
            Habit = apps.get_model('habits', 'Habit')
            
            # 检查孩子是否有任何习惯，使用status=1表示活跃习惯
            existing_habits = Habit.objects.filter(child_id=child_id, status=1)
            
            if existing_habits.exists():
                # 如果有习惯但没有完成记录，使用第一个习惯
                default_habit = existing_habits.first()
                best_habit = best_habit or default_habit
                concern_habit = concern_habit or default_habit
            else:
                # 如果孩子没有任何习惯，创建一个临时记录
                with transaction.atomic():
                    # 创建一个默认习惯，确保所有必填字段都有值
                    from django.utils import timezone
                    now = timezone.now()
                    default_habit = Habit.objects.create(
                        name="默认习惯",
                        child_id=child_id,
                        description="用于统计的临时习惯", 
                        status=0,  # 标记为非活跃避免干扰真实数据
                        start_time=now,  # 当前时间
                        end_time=now + timedelta(days=7),  # 一周后
                        repeat_type="daily",  # 每日重复
                        repeat_detail="",  # 无详细重复设置
                        category="其他",  # 默认分类
                        points=0  # 无积分
                    )
                    # 使用这个临时习惯
                    best_habit = default_habit
                    concern_habit = default_habit
        
        # 生成趋势数据
        trend_data = cls._generate_trend_data(child_id, start_date, end_date, period_type)
        
        # 生成习惯对比数据
        habits_comparison_data = cls._generate_habits_comparison_data(child_id, start_date, end_date)
        
        # 生成AI建议
        recommendations = cls._generate_recommendations(
            child, overall_completion_rate, change_rate, 
            best_habit_data, concern_habit_data, breakthrough_habit_data,
            period_type=period_type
        )
        
        # 保存儿童统计数据
        with transaction.atomic():
            # 检查是否已存在相同周期的统计数据
            existing_stats = ChildStatistics.objects.filter(
                child_id=child_id,
                period_type=period_type,
                start_date=start_date,
                end_date=end_date,
                is_deleted=False
            ).first()
            
            if existing_stats:
                # 更新已有数据
                existing_stats.overall_completion_rate = overall_completion_rate
                existing_stats.previous_completion_rate = previous_completion_rate
                existing_stats.change_rate = change_rate
                existing_stats.star_rating = star_rating
                existing_stats.best_habit = best_habit
                existing_stats.best_habit_data = best_habit_data
                existing_stats.concern_habit = concern_habit
                existing_stats.concern_habit_data = concern_habit_data
                existing_stats.trend_data = trend_data
                existing_stats.habits_comparison_data = habits_comparison_data
                existing_stats.recommendations = recommendations
                
                if breakthrough_habit:
                    existing_stats.breakthrough_habit = breakthrough_habit
                    existing_stats.breakthrough_habit_data = breakthrough_habit_data
                
                existing_stats.save()
                stats = existing_stats
            else:
                # 创建新数据
                stats = ChildStatistics.objects.create(
                    child_id=child_id,
                    period_type=period_type,
                    start_date=start_date,
                    end_date=end_date,
                    overall_completion_rate=overall_completion_rate,
                    previous_completion_rate=previous_completion_rate,
                    change_rate=change_rate,
                    star_rating=star_rating,
                    best_habit=best_habit,
                    best_habit_data=best_habit_data,
                    concern_habit=concern_habit,
                    concern_habit_data=concern_habit_data,
                    breakthrough_habit=breakthrough_habit,
                    breakthrough_habit_data=breakthrough_habit_data,
                    trend_data=trend_data,
                    habits_comparison_data=habits_comparison_data,
                    recommendations=recommendations
                )
                
        return stats
    
    @classmethod
    def _get_previous_period_stats(cls, child_id, period_type, current_start_date):
        """获取上一周期的统计数据"""
        if period_type == 'weekly':
            # 上一周期的开始日期是当前开始日期往前推7天
            prev_end_date = current_start_date - timedelta(days=1)
            prev_start_date = prev_end_date - timedelta(days=6)
        elif period_type == 'monthly':
            # 上一个月的结束日期是当前开始日期的前一天
            prev_end_date = current_start_date - timedelta(days=1)
            # 上一个月的开始日期
            if prev_end_date.month == 1:
                prev_start_date = prev_end_date.replace(year=prev_end_date.year-1, month=12, day=1)
            else:
                prev_start_date = prev_end_date.replace(month=prev_end_date.month-1, day=1)
        else:
            return None
            
        # 查询上一周期的统计数据
        prev_stats = ChildStatistics.objects.filter(
            child_id=child_id,
            period_type=period_type,
            start_date=prev_start_date,
            end_date=prev_end_date,
            is_deleted=False
        ).first()
        
        if prev_stats:
            return {
                'overall_completion_rate': prev_stats.overall_completion_rate,
                'best_habit_id': prev_stats.best_habit_id,
                'concern_habit_id': prev_stats.concern_habit_id,
                'habits_data': prev_stats.habits_comparison_data
            }
        
        return None
    
    @classmethod
    def _calculate_overall_completion_rate(cls, child_id, start_date, end_date):
        """计算总体完成率"""
        # 获取该儿童在指定时间段内的所有习惯记录
        habit_records = HabitRecord.objects.filter(
            habit__child_id=child_id,
            execution_date__gte=start_date,
            execution_date__lte=end_date,
            habit__status__lt=2
        )
        
        # 计算应完成的总次数和实际完成的次数
        total_required = habit_records.count()
        total_completed = habit_records.filter(status='completed').count()
        
        # 计算完成率
        if total_required > 0:
            return (total_completed / total_required) * 100
        
        return 0
    
    @classmethod
    def _calculate_star_rating(cls, completion_rate):
        """根据完成率计算星级评定"""
        if completion_rate >= 90:
            return 5
        elif completion_rate >= 80:
            return 4
        elif completion_rate >= 70:
            return 3
        elif completion_rate >= 60:
            return 2
        else:
            return 1
            
    @classmethod
    def _get_best_habit(cls, child_id, start_date, end_date):
        """获取最佳习惯"""
        # 获取该儿童在指定时间段内的所有习惯
        habits = Habit.objects.filter(
            child_id=child_id,
            status__lt=2
        )
        
        best_habit = None
        best_completion_rate = 0
        best_habit_data = {}
        
        for habit in habits:
            # 获取该习惯在指定时间段内的记录
            records = HabitRecord.objects.filter(
                habit=habit,
                execution_date__gte=start_date,
                execution_date__lte=end_date
            )
            
            total_records = records.count()
            if total_records == 0:
                continue
                
            completed_records = records.filter(status='completed').count()
            completion_rate = (completed_records / total_records) * 100
            
            if completion_rate > best_completion_rate:
                best_completion_rate = completion_rate
                best_habit = habit
                best_habit_data = {
                    'habit_id': habit.id,
                    'habit_name': habit.name,
                    'completion_rate': completion_rate,
                    'total_records': total_records,
                    'completed_records': completed_records
                }
        
        return best_habit.id if best_habit else None, best_habit_data
    
    @classmethod
    def _get_concern_habit(cls, child_id, start_date, end_date):
        """获取需关注习惯（完成率最低的习惯）"""
        # 获取该儿童在指定时间段内的所有习惯
        habits = Habit.objects.filter(
            child_id=child_id,
            status__lt=2
        )
        
        concern_habit = None
        lowest_completion_rate = 101  # 初始值设为大于100，确保任何完成率都会小于它
        concern_habit_data = {}
        
        for habit in habits:
            # 获取该习惯在指定时间段内的记录
            records = HabitRecord.objects.filter(
                habit=habit,
                execution_date__gte=start_date,
                execution_date__lte=end_date
            )
            
            total_records = records.count()
            if total_records == 0:
                continue
                
            completed_records = records.filter(status='completed').count()
            completion_rate = (completed_records / total_records) * 100
            
            if completion_rate < lowest_completion_rate:
                lowest_completion_rate = completion_rate
                concern_habit = habit
                concern_habit_data = {
                    'habit_id': habit.id,
                    'habit_name': habit.name,
                    'completion_rate': completion_rate,
                    'total_records': total_records,
                    'completed_records': completed_records
                }
        
        return concern_habit.id if concern_habit else None, concern_habit_data
    
    @classmethod
    def _get_breakthrough_habit(cls, child_id, start_date, end_date, previous_stats):
        """获取突破习惯（相比上一周期提升最大的习惯）"""
        if not previous_stats or 'habits_data' not in previous_stats:
            return None, {}
            
        # 获取该儿童在指定时间段内的所有习惯
        habits = Habit.objects.filter(
            child_id=child_id,
            status__lt=2
        )
        
        breakthrough_habit = None
        max_improvement = 0
        breakthrough_habit_data = {}
        
        prev_habits_data = previous_stats.get('habits_data', {})
        
        for habit in habits:
            # 获取该习惯在指定时间段内的记录
            records = HabitRecord.objects.filter(
                habit=habit,
                execution_date__gte=start_date,
                execution_date__lte=end_date
            )
            
            total_records = records.count()
            if total_records == 0:
                continue
                
            completed_records = records.filter(status='completed').count()
            current_completion_rate = (completed_records / total_records) * 100
            
            # 获取上一周期该习惯的完成率
            prev_habit_data = next(
                (item for item in prev_habits_data.get('habits', []) if item.get('habit_id') == habit.id), 
                None
            )
            
            if not prev_habit_data:
                continue
                
            prev_completion_rate = prev_habit_data.get('completion_rate', 0)
            
            # 计算提升幅度
            improvement = current_completion_rate - prev_completion_rate
            
            if improvement > max_improvement and improvement > 0:
                max_improvement = improvement
                breakthrough_habit = habit
                breakthrough_habit_data = {
                    'habit_id': habit.id,
                    'habit_name': habit.name,
                    'current_completion_rate': current_completion_rate,
                    'previous_completion_rate': prev_completion_rate,
                    'improvement': improvement,
                    'total_records': total_records,
                    'completed_records': completed_records
                }
        
        return breakthrough_habit.id if breakthrough_habit else None, breakthrough_habit_data
    
    @classmethod
    def _generate_trend_data(cls, child_id, start_date, end_date, period_type):
        """生成趋势数据"""
        trend_data = {
            'dates': [],
            'completion_rates': []
        }
        
        # 根据周期类型确定数据点的间隔
        if period_type == 'weekly':
            # 按天统计
            current_date = start_date
            while current_date <= end_date:
                # 获取当天的记录
                records = HabitRecord.objects.filter(
                    habit__child_id=child_id,
                    execution_date=current_date,
                    habit__status__lt=2
                )
                
                total_records = records.count()
                completed_records = records.filter(status='completed').count()
                
                completion_rate = (completed_records / total_records) * 100 if total_records > 0 else 0
                
                # 添加数据点
                trend_data['dates'].append(current_date.strftime('%Y-%m-%d'))
                trend_data['completion_rates'].append(round(completion_rate, 2))
                
                # 移动到下一天
                current_date += timedelta(days=1)
        elif period_type == 'monthly':
            # 按周统计
            current_date = start_date
            week_number = 1
            
            while current_date <= end_date:
                week_end = min(current_date + timedelta(days=6), end_date)
                
                # 获取当周的记录
                records = HabitRecord.objects.filter(
                    habit__child_id=child_id,
                    execution_date__gte=current_date,
                    execution_date__lte=week_end,
                    habit__status__lt=2
                )
                
                total_records = records.count()
                completed_records = records.filter(status='completed').count()
                
                completion_rate = (completed_records / total_records) * 100 if total_records > 0 else 0
                
                # 添加数据点
                trend_data['dates'].append(f'第{week_number}周')
                trend_data['completion_rates'].append(round(completion_rate, 2))
                
                # 移动到下一周
                current_date = week_end + timedelta(days=1)
                week_number += 1
        
        return trend_data
    
    @classmethod
    def _generate_habits_comparison_data(cls, child_id, start_date, end_date):
        """生成习惯对比数据"""
        logger.info(f"开始生成儿童[{child_id}]的习惯对比数据，时间段: {start_date} ~ {end_date}")
        
        # 获取该儿童在指定时间段内的所有习惯
        habits = Habit.objects.filter(
            child_id=child_id,
            status__lt=2
        )
        
        logger.info(f"找到{habits.count()}个有效习惯")
        
        habits_data = []
        
        for habit in habits:
            logger.info(f"处理习惯[{habit.id}]{habit.name}")
            
            # 获取该习惯在指定时间段内的记录
            records = HabitRecord.objects.filter(
                habit=habit,
                execution_date__gte=start_date,
                execution_date__lte=end_date
            )
            
            total_records = records.count()
            logger.info(f"习惯[{habit.id}]{habit.name}在该时间段内有{total_records}条记录")
            
            if total_records == 0:
                logger.info(f"习惯[{habit.id}]{habit.name}没有记录，跳过")
                continue
                
            completed_records = records.filter(status='completed').count()
            completion_rate = (completed_records / total_records) * 100
            
            logger.info(f"习惯[{habit.id}]{habit.name}完成{completed_records}次，完成率{round(completion_rate, 2)}%")
            
            habits_data.append({
                'habit_id': habit.id,
                'habit_name': habit.name,
                'completion_rate': round(completion_rate, 2),
                'total_records': total_records,
                'completed_records': completed_records
            })
        
        # 按完成率降序排序
        habits_data.sort(key=lambda x: x['completion_rate'], reverse=True)
        
        logger.info(f"共生成{len(habits_data)}条习惯对比数据")
        
        # 直接返回列表，而不是包装在字典中
        return habits_data
    
    @classmethod
    def _generate_recommendations(cls, child, overall_completion_rate, change_rate, 
                                best_habit_data, concern_habit_data, breakthrough_habit_data, period_type="weekly"):
        """
        生成AI建议
        
        如果配置了LLM服务，则使用LLM生成个性化建议；
        否则使用预设的模板生成基础建议。
        
        Args:
            child: 儿童对象
            overall_completion_rate: 总体完成率
            change_rate: 变化率
            best_habit_data: 最佳习惯数据
            concern_habit_data: 需关注习惯数据
            breakthrough_habit_data: 突破习惯数据
            period_type: 周期类型 ("weekly"/"monthly")
        """
        # 尝试使用LLM生成建议
        try:
            # 检查是否配置了LLM服务
            use_llm = os.environ.get('USE_LLM_FOR_ADVICE', 'true').lower() == 'true'
            
            if use_llm:
                logger.info(f"使用LLM为儿童[{child.id}]{child.nickname}生成习惯建议")
                # 使用RecommendationService生成AI建议
                try:
                    from ai.recommendation_service import RecommendationService
                    
                    recommendation_service = RecommendationService()
                    
                    # 根据周期类型选择不同的生成函数
                    if period_type == "weekly":
                        ai_recommendations = recommendation_service.generate_weekly_report_recommendations(child.id)
                    elif period_type == "monthly":
                        ai_recommendations = recommendation_service.generate_monthly_report_recommendations(child.id)
                    else:
                        # 未知周期类型，默认使用周报建议
                        logger.warning(f"未知周期类型 {period_type}，使用默认的周报建议")
                        ai_recommendations = recommendation_service.generate_weekly_report_recommendations(child.id)
                    
                    # 检查是否成功获取了AI建议
                    if ai_recommendations and not ai_recommendations.get('error'):
                        recommendations = ai_recommendations.get('recommendations', [])
                        
                        # 如果AI建议为列表，将其合并为字符串
                        if isinstance(recommendations, list):
                            # 确保列表中每个元素都是字符串
                            recommendations = "\n".join([str(item) for item in recommendations])
                        elif isinstance(recommendations, dict):
                            # 如果是字典，转换为字符串格式
                            recommendations = str(recommendations)
                        
                        logger.info(f"成功获取AI建议: {len(recommendations) if isinstance(recommendations, str) else 'Not a string'} 字符")
                        return recommendations
                    else:
                        logger.warning(f"AI建议服务返回错误: {ai_recommendations.get('error', '未知错误')}")
                        # 回退到模板建议
                        return cls._generate_template_recommendations(
                            child, overall_completion_rate, change_rate, 
                            best_habit_data, concern_habit_data, breakthrough_habit_data
                        )
                except Exception as e:
                    logger.error(f"AI建议服务调用失败: {str(e)}")
                    import traceback
                    logger.error(f"错误详情: {traceback.format_exc()}")
                    # 回退到模板建议
                    return cls._generate_template_recommendations(
                        child, overall_completion_rate, change_rate, 
                        best_habit_data, concern_habit_data, breakthrough_habit_data
                    )
        except Exception as e:
            logger.error(f"使用LLM生成建议失败，将使用模板建议: {str(e)}")
        
        # 如果LLM生成失败或未配置LLM，则使用模板生成建议
        logger.info(f"使用模板为儿童[{child.id}]{child.nickname}生成习惯建议")
        return cls._generate_template_recommendations(
            child, 
            overall_completion_rate, 
            change_rate, 
            best_habit_data, 
            concern_habit_data, 
            breakthrough_habit_data
        )
    
    @classmethod
    def _generate_template_recommendations(cls, child, overall_completion_rate, change_rate, 
                                          best_habit_data, concern_habit_data, breakthrough_habit_data):
        """使用预设模板生成基础建议"""
        recommendations_list = []
        
        # 根据总体完成率生成建议
        if overall_completion_rate >= 90:
            recommendations_list.append(
                f'恭喜{child.nickname}！本周期的习惯养成表现非常优秀，继续保持这种良好的状态。'
            )
        elif overall_completion_rate >= 70:
            recommendations_list.append(
                f'{child.nickname}在本周期的习惯养成中表现良好，继续努力可以达到更高的水平。'
            )
        elif overall_completion_rate >= 50:
            recommendations_list.append(
                f'{child.nickname}在本周期的习惯养成中表现一般，建议家长多关注和鼓励，帮助提高完成率。'
            )
        else:
            recommendations_list.append(
                f'{child.nickname}在本周期的习惯养成中需要更多关注，建议家长制定更合理的计划并提供更多的指导和支持。'
            )
        
        # 根据变化率生成建议
        if change_rate > 10:
            recommendations_list.append(
                f'相比上一周期，{child.nickname}的习惯完成率有显著提升，表明所采取的方法是有效的，请继续坚持。'
            )
        elif change_rate > 0:
            recommendations_list.append(
                f'相比上一周期，{child.nickname}的习惯完成率有小幅提升，继续保持这种进步的势头。'
            )
        elif change_rate == 0:
            recommendations_list.append(
                f'相比上一周期，{child.nickname}的习惯完成率保持稳定，建议尝试一些新的激励方法来促进进步。'
            )
        else:
            recommendations_list.append(
                f'相比上一周期，{child.nickname}的习惯完成率有所下降，建议家长找出原因并调整策略。'
            )
        
        # 针对最佳习惯的建议
        if best_habit_data:
            recommendations_list.append(
                f'在"{best_habit_data.get("habit_name", "未知习惯")}"这个习惯上，{child.nickname}表现最为出色，可以适当增加难度或拓展相关习惯。'
            )
        
        # 针对需关注习惯的建议
        if concern_habit_data:
            recommendations_list.append(
                f'在"{concern_habit_data.get("habit_name", "未知习惯")}"这个习惯上，{child.nickname}的表现需要改进，建议家长提供更多的指导和支持。'
            )
        
        # 针对突破习惯的建议
        if breakthrough_habit_data:
            recommendations_list.append(
                f'在"{breakthrough_habit_data.get("habit_name", "未知习惯")}"这个习惯上，{child.nickname}取得了显著的进步，请给予充分的肯定和鼓励。'
            )
        
        # 将所有建议合并为一个字符串，每条建议占一行
        recommendations_text = "\n".join(recommendations_list)
        
        return recommendations_text
    
    @classmethod
    def _generate_llm_recommendations(cls, child, overall_completion_rate, change_rate, 
                                     best_habit_data, concern_habit_data, breakthrough_habit_data):
        """使用LLM生成个性化建议"""
        from ai.habit_advice_service import HabitAdviceService
        
        try:
            # 记录输入参数
            logger.info(f"开始为儿童[{child.id}]{child.nickname}生成LLM建议")
            logger.info(f"整体完成率: {overall_completion_rate}, 变化率: {change_rate}")
            logger.info(f"最佳习惯数据类型: {type(best_habit_data).__name__}")
            logger.info(f"最佳习惯数据: {str(best_habit_data)[:200]}")
            logger.info(f"需关注习惯数据类型: {type(concern_habit_data).__name__}")
            logger.info(f"需关注习惯数据: {str(concern_habit_data)[:200]}")
            logger.info(f"突破习惯数据类型: {type(breakthrough_habit_data).__name__}")
            logger.info(f"突破习惯数据: {str(breakthrough_habit_data)[:200]}")
            
            # 准备统计数据
            stats_data = {
                'overall_completion_rate': overall_completion_rate,
                'change_rate': change_rate,
                'best_habit': {
                    'name': best_habit_data.get('habit_name', '未知习惯'),
                    'completion_rate': best_habit_data.get('completion_rate', 0)  # 最佳习惯完成率
                } if best_habit_data else None,
                'concern_habit': {
                    'name': concern_habit_data.get('habit_name', '未知习惯'),
                    'completion_rate': concern_habit_data.get('completion_rate', 0)  # 需关注习惯完成率
                } if concern_habit_data else None,
                'breakthrough_habit': {
                    'name': breakthrough_habit_data.get('habit_name', '未知习惯'),
                    'improvement': breakthrough_habit_data.get('improvement', 0)  # 突破习惯提升幅度
                } if breakthrough_habit_data else None
            }
            
            logger.info(f"准备好的统计数据: {str(stats_data)[:300]}")
            
            # 创建习惯建议服务实例
            service = HabitAdviceService()
            
            # 获取周期类型（简化处理，根据数据特征判断）
            period_type = 'weekly'  # 默认为周报告
            
            # 生成建议
            logger.info(f"调用HabitAdviceService.generate_habit_advice生成建议")
            recommendations = service.generate_habit_advice(
                child_name=child.nickname,
                stats_data=stats_data,
                period_type=period_type
            )
            
            logger.info(f"LLM返回的建议类型: {type(recommendations).__name__}")
            logger.info(f"LLM返回的建议内容: {str(recommendations)[:300]}")
            
            # 将LLM返回的建议转换为字符串格式
            if isinstance(recommendations, list):
                logger.info(f"LLM返回的是列表，长度: {len(recommendations)}")
                if recommendations and not isinstance(recommendations[0], str):
                    logger.info(f"列表的第一个元素类型: {type(recommendations[0]).__name__}")
                    # 如果列表中的元素不是字符串，尝试将每个元素转换为字符串
                    recommendations = [str(item) for item in recommendations]
                recommendations_text = "\n".join(recommendations)
            elif isinstance(recommendations, str):
                logger.info(f"LLM返回的是字符串，长度: {len(recommendations)}")
                recommendations_text = recommendations
            elif isinstance(recommendations, dict):
                logger.info(f"LLM返回的是字典，键: {', '.join(recommendations.keys())}")
                # 如果是字典，检查是否包含'type'和'content'键
                if 'type' in recommendations and 'content' in recommendations:
                    recommendations_text = recommendations['content']
                    logger.info(f"从字典中提取content字段: {recommendations_text[:100]}")
                else:
                    # 如果没有预期的键，将整个字典转换为字符串
                    recommendations_text = str(recommendations)
                    logger.info(f"字典没有预期的键，转换为字符串: {recommendations_text[:100]}")
            else:
                # 如果返回的不是列表、字符串或字典，尝试转换为字符串
                logger.info(f"LLM返回的既不是列表、字符串或字典，尝试转换为字符串")
                recommendations_text = str(recommendations)
                
            logger.info(f"最终生成的建议文本长度: {len(recommendations_text)}")
            logger.info(f"最终生成的建议文本前100个字符: {recommendations_text[:100]}")
            
            return recommendations_text
            
        except Exception as e:
            logger.error(f"LLM生成建议失败: {str(e)}")
            import traceback
            logger.error(f"错误详情: {traceback.format_exc()}")
            # 失败时抛出异常，后续会使用模板建议
            raise
    
    @classmethod
    def generate_habit_statistics(cls, habit_id, period_type, end_date=None):
        """
        生成习惯统计数据
        
        Args:
            habit_id: 习惯ID
            period_type: 周期类型 (weekly/monthly)
            end_date: 结束日期，默认为昨天
            
        Returns:
            HabitStatistics: 生成的习惯统计数据对象
        """
        # 设置默认结束日期为昨天
        if not end_date:
            end_date = timezone.now().date() - timedelta(days=1)
        elif isinstance(end_date, str):
            end_date = datetime.fromisoformat(end_date).date()
            
        # 根据周期类型确定开始日期
        if period_type == 'weekly':
            start_date = end_date - timedelta(days=6)  # 一周7天
        elif period_type == 'monthly':
            # 获取上个月的同一天
            if end_date.month == 1:
                start_date = end_date.replace(year=end_date.year-1, month=12, day=1)
            else:
                start_date = end_date.replace(month=end_date.month-1, day=1)
        else:
            raise ValueError(f"不支持的周期类型: {period_type}")
            
        # 获取习惯对象
        try:
            habit = Habit.objects.get(id=habit_id, status__lt=2)
        except Habit.DoesNotExist:
            logger.error(f"习惯不存在或已删除: {habit_id}")
            raise ValueError(f"习惯不存在或已删除: {habit_id}")
            
        # 获取该习惯在指定时间段内的记录
        records = HabitRecord.objects.filter(
            habit=habit,
            execution_date__gte=start_date,
            execution_date__lte=end_date
        )
        
        # 计算完成率
        total_records = records.count()
        completed_records = records.filter(status='completed').count()
        
        completion_rate = (completed_records / total_records) * 100 if total_records > 0 else 0
        
        # 获取上一周期的统计数据
        if period_type == 'weekly':
            prev_end_date = start_date - timedelta(days=1)
            prev_start_date = prev_end_date - timedelta(days=6)
        elif period_type == 'monthly':
            prev_end_date = start_date - timedelta(days=1)
            if prev_end_date.month == 1:
                prev_start_date = prev_end_date.replace(year=prev_end_date.year-1, month=12, day=1)
            else:
                prev_start_date = prev_end_date.replace(month=prev_end_date.month-1, day=1)
        
        # 查询上一周期的统计数据
        prev_stats = HabitStatistics.objects.filter(
            habit_id=habit_id,
            period_type=period_type,
            start_date=prev_start_date,
            end_date=prev_end_date,
            is_deleted=False
        ).first()
        
        # 计算变化率
        previous_completion_rate = prev_stats.completion_rate if prev_stats else 0
        if previous_completion_rate > 0:
            change_rate = (completion_rate - previous_completion_rate) / previous_completion_rate * 100
        else:
            change_rate = 0
        
        # 计算最长连续完成天数和当前连续完成天数
        max_streak = 0
        current_streak = 0
        streak_count = 0
        
        # 按日期排序记录
        sorted_records = records.order_by('execution_date')
        
        # 生成趋势数据
        trend_data = {
            'dates': [],
            'statuses': []
        }
        
        for record in sorted_records:
            trend_data['dates'].append(record.execution_date.strftime('%Y-%m-%d'))
            trend_data['statuses'].append(record.status)
            
            if record.status == 'completed':
                streak_count += 1
                if streak_count > max_streak:
                    max_streak = streak_count
            else:
                streak_count = 0
        
        # 当前连续完成天数
        current_streak = streak_count
        
        # 保存习惯统计数据
        with transaction.atomic():
            # 检查是否已存在相同周期的统计数据
            existing_stats = HabitStatistics.objects.filter(
                habit_id=habit_id,
                period_type=period_type,
                start_date=start_date,
                end_date=end_date,
                is_deleted=False
            ).first()
            
            if existing_stats:
                # 更新已有数据
                existing_stats.completion_rate = completion_rate
                existing_stats.required_count = total_records
                existing_stats.completed_count = completed_records
                existing_stats.previous_completion_rate = previous_completion_rate
                existing_stats.change_rate = change_rate
                existing_stats.max_streak = max_streak
                existing_stats.current_streak = current_streak
                existing_stats.save()
                stats = existing_stats
            else:
                # 创建新数据
                stats = HabitStatistics.objects.create(
                    habit_id=habit_id,
                    child_id=habit.child_id,
                    period_type=period_type,
                    start_date=start_date,
                    end_date=end_date,
                    completion_rate=completion_rate,
                    required_count=total_records,
                    completed_count=completed_records,
                    previous_completion_rate=previous_completion_rate,
                    change_rate=change_rate,
                    max_streak=max_streak,
                    current_streak=current_streak
                )
                
        return stats
    
    @classmethod
    def generate_statistics_report(cls, child_id, report_type, end_date=None):
        """
        生成统计报告
        
        Args:
            child_id: 儿童ID
            report_type: 报告类型 (weekly/monthly)
            end_date: 结束日期，默认为昨天
            
        Returns:
            StatisticsReport: 生成的统计报告对象
        """
        from users.models import Child
        
        logger.info(f"开始为儿童[{child_id}]生成{report_type}报告")
        
        # 设置默认结束日期为昨天
        if not end_date:
            end_date = timezone.now().date() - timedelta(days=1)
        elif isinstance(end_date, str):
            end_date = datetime.fromisoformat(end_date).date()
        
        logger.info(f"报告结束日期: {end_date}")
        
        # 获取儿童对象
        try:
            child = Child.objects.get(id=child_id, deleted_at=None)
            logger.info(f"成功获取儿童信息: [{child_id}]{child.nickname}")
        except Child.DoesNotExist:
            logger.error(f"儿童不存在或已删除: {child_id}")
            raise ValueError(f"儿童不存在或已删除: {child_id}")
        
        # 获取儿童的习惯列表
        habits = Habit.objects.filter(child_id=child_id, status__lt=2)
        logger.info(f"儿童[{child_id}]{child.nickname}的有效习惯数量: {habits.count()}")
        
        if not habits.exists():
            logger.error(f"儿童[{child_id}]{child.nickname}没有有效的习惯")
            raise ValueError(f"儿童[{child_id}]{child.nickname}没有有效的习惯")
        
        # 根据报告类型确定周期类型和周期名称
        if report_type == 'weekly':
            period_type = 'weekly'
            period_name = f"{end_date.year}年第{end_date.isocalendar()[1]}周"
            start_date = end_date - timedelta(days=6)
        elif report_type == 'monthly':
            period_type = 'monthly'
            period_name = f"{end_date.year}年{end_date.month}月"
            # 获取上个月的同一天
            if end_date.month == 1:
                start_date = end_date.replace(year=end_date.year-1, month=12, day=1)
            else:
                start_date = end_date.replace(month=end_date.month-1, day=1)
        else:
            logger.error(f"不支持的报告类型: {report_type}")
            raise ValueError(f"不支持的报告类型: {report_type}")
        
        logger.info(f"报告周期: {period_name}, 开始日期: {start_date}, 结束日期: {end_date}")
        
        # 生成儿童统计数据
        logger.info(f"开始生成儿童统计数据...")
        try:
            child_stats = cls.generate_child_statistics(
                child_id=child_id,
                period_type=period_type,
                end_date=end_date
            )
            logger.info(f"儿童统计数据生成成功: ID={child_stats.id if hasattr(child_stats, 'id') else '无ID'}")
        except Exception as e:
            logger.error(f"生成儿童统计数据失败: {str(e)}")
            import traceback
            logger.error(f"错误详情: {traceback.format_exc()}")
            raise
        
        # 生成习惯统计数据
        logger.info(f"开始生成习惯统计数据...")
        for habit in habits:
            try:
                logger.info(f"为习惯[{habit.id}]{habit.name}生成统计数据")
                cls.generate_habit_statistics(
                    habit_id=habit.id,
                    period_type=period_type,
                    end_date=end_date
                )
                logger.info(f"习惯[{habit.id}]{habit.name}统计数据生成成功")
            except Exception as e:
                logger.error(f"为习惯[{habit.id}]{habit.name}生成统计数据失败: {str(e)}")
                # 继续处理其他习惯，不中断流程
        
        # 构建报告内容
        logger.info(f"开始构建报告内容...")
        try:
            # 创建报告摘要
            logger.info(f"开始创建报告摘要...")
            summary = f"{child.nickname}在{period_name}期间的习惯完成率为{child_stats.overall_completion_rate}%，"
            if child_stats.change_rate > 0:
                summary += f"比上一周期提高了{child_stats.change_rate}%。"
            elif child_stats.change_rate < 0:
                summary += f"比上一周期下降了{abs(child_stats.change_rate)}%。"
            else:
                summary += "与上一周期持平。"
            
            # 关键进步
            key_improvements = ""
            if child_stats.breakthrough_habit:
                key_improvements = f"在{child_stats.breakthrough_habit.name}习惯上取得了突破性进展，完成率显著提高。"
            
            # 需注意领域
            attention_areas = ""
            if child_stats.concern_habit:
                attention_areas = f"需要关注{child_stats.concern_habit.name}习惯，完成率较低，建议加强监督和鼓励。"
            
            # 行为模式
            logger.info(f"开始创建行为模式分析...")
            behavior_patterns = "根据习惯完成情况分析，建议关注以下行为模式："
            
            try:
                if isinstance(child_stats.habits_comparison_data, list):
                    for habit_data in child_stats.habits_comparison_data:
                        logger.info(f"处理习惯对比数据: {str(habit_data)[:100]}")
                        if isinstance(habit_data, dict) and 'completion_rate' in habit_data and habit_data.get('completion_rate', 0) < 50:
                            behavior_patterns += f"\n- {habit_data.get('habit_name')}的完成率较低，可能需要调整习惯养成策略。"
                else:
                    logger.warning(f"habits_comparison_data不是列表类型，无法处理: {type(child_stats.habits_comparison_data).__name__}")
            except Exception as e:
                logger.error(f"创建行为模式分析失败: {str(e)}")
                import traceback
                logger.error(f"错误详情: {traceback.format_exc()}")
                # 使用默认行为模式
                behavior_patterns = "根据习惯完成情况分析，建议关注习惯养成策略。"
            
            # 处理recommendations字段
            recommendations = child_stats.recommendations
            logger.info(f"原始recommendations类型: {type(recommendations).__name__}")
            logger.info(f"原始recommendations内容: {recommendations[:200] if isinstance(recommendations, str) else str(recommendations)[:200]}")
            
            # 如果recommendations是字符串，尝试提取有用信息
            if isinstance(recommendations, str):
                # 记录原始内容的详细信息
                logger.info(f"原始recommendations类型: {type(recommendations).__name__}")
                logger.info(f"原始recommendations长度: {len(recommendations)}")
                logger.info(f"原始recommendations前100字符: {recommendations[:100]}")
                logger.info(f"原始recommendations是否包含JSON对象标记: {{ 出现 {recommendations.count('{')} 次, }} 出现 {recommendations.count('}')} 次")
                
                # 首先判断是否是纯文本格式(不包含JSON对象标记或只在内容中出现)
                if recommendations.count('{') == 0 or recommendations.count('}') == 0:
                    logger.info("检测到纯文本格式的AI建议，无需JSON解析")
                    # 直接使用纯文本内容，清理一下格式
                    recommendations = recommendations.strip()
                    logger.info(f"纯文本处理后的recommendations: {recommendations[:100]}...")
                else:
                    # 可能是JSON格式，尝试多种方式解析
                    logger.info("检测到可能的JSON格式，尝试解析...")
                    try:
                        # 方法1：尝试使用json.loads解析，处理可能的多行JSON
                        import json
                        import re
                        
                        # 首先尝试清理字符串，移除可能导致解析失败的字符
                        # 1. 移除可能的换行符和多余空格
                        cleaned_str = recommendations.strip().replace('\n', ' ').replace('\r', ' ')
                        while '  ' in cleaned_str:
                            cleaned_str = cleaned_str.replace('  ', ' ')
                        
                        logger.info(f"清理后的字符串: {cleaned_str[:100]}...")
                        
                        # 2. 如果字符串看起来像是多个JSON对象连接在一起，尝试只取第一个
                        if cleaned_str.count('{') > 1 and cleaned_str.count('}') > 1:
                            logger.info("检测到可能存在多个JSON对象，尝试只取第一个")
                            first_json_match = re.search(r'\{[^{}]*\}', cleaned_str)
                            if first_json_match:
                                cleaned_str = first_json_match.group(0)
                                logger.info(f"提取的第一个JSON对象: {cleaned_str}")
                        
                        # 3. 有时候单引号会导致json解析失败，尝试替换为双引号
                        json_compatible_str = cleaned_str.replace("'", '"')
                        logger.info(f"处理后准备解析的JSON字符串: {json_compatible_str}")
                        
                        try:
                            recommendations_dict = json.loads(json_compatible_str)
                            logger.info(f"成功使用json.loads解析recommendations，结果类型: {type(recommendations_dict).__name__}")
                            
                            # 如果包含content字段，使用它
                            if isinstance(recommendations_dict, dict) and 'content' in recommendations_dict:
                                recommendations = recommendations_dict['content']
                                logger.info(f"从字典中提取content字段: {recommendations[:100]}")
                        except json.JSONDecodeError as e:
                            logger.warning(f"使用json.loads解析失败: {str(e)}")
                            logger.info(f"解析失败的字符串: {json_compatible_str}")
                            
                            # 方法2：使用正则表达式提取content字段
                            try:
                                # 尝试匹配 'content': '...' 或 "content": "..."
                                content_match = re.search(r"['\"]content['\"]\s*:\s*['\"]([^'\"]*)['\"]", cleaned_str)
                                if content_match:
                                    recommendations = content_match.group(1)
                                    logger.info(f"使用正则表达式提取content字段: {recommendations[:100]}")
                                else:
                                    # 如果没有找到content字段，尝试匹配更宽松的模式
                                    content_match = re.search(r"['\"]content['\"]\s*:\s*['\"](.+?)['\"]", cleaned_str)
                                    if content_match:
                                        recommendations = content_match.group(1)
                                        logger.info(f"使用宽松正则表达式提取content字段: {recommendations[:100]}")
                                    else:
                                        # 最后尝试直接提取引号之间的内容
                                        content_match = re.search(r"content['\"]?\s*:\s*['\"](.+?)['\"]", cleaned_str)
                                        if content_match:
                                            recommendations = content_match.group(1)
                                            logger.info(f"使用最宽松正则表达式提取content字段: {recommendations[:100]}")
                                        else:
                                            logger.warning("所有正则表达式提取尝试都失败了")
                                            # 如果所有正则尝试都失败，可能是纯文本，直接使用清理后的文本
                                            recommendations = cleaned_str
                                            logger.info(f"使用清理后的文本作为建议: {recommendations[:100]}")
                            except Exception as e:
                                logger.warning(f"使用正则表达式提取失败: {str(e)}")
                                # 如果正则也失败，使用原始文本
                                recommendations = recommendations
                                logger.info("正则提取失败，保留原始文本")
                    except Exception as e:
                        logger.warning(f"所有解析recommendations的尝试都失败了: {str(e)}")
                
                # 如果所有尝试都失败，提供一个默认建议
                if (not recommendations) or (isinstance(recommendations, str) and recommendations.startswith('{') and 'content' in recommendations):
                    logger.info("无法正确解析recommendations，使用默认建议")
                    recommendations = f"根据{child.nickname}的习惯完成情况，建议继续保持良好习惯，对于完成率较低的习惯需要更多关注和鼓励。"
            
            logger.info(f"最终处理后的recommendations类型: {type(recommendations).__name__}")
            logger.info(f"最终处理后的recommendations内容前100字符: {recommendations[:100] if isinstance(recommendations, str) else str(recommendations)[:100]}")
            
            # 创建或更新报告
            logger.info(f"开始创建或更新报告...")
            try:
                # 记录所有参数
                logger.info(f"报告参数: child_id={child_id}, report_type={report_type}, period_start={start_date}, period_end={end_date}")
                logger.info(f"报告内容: summary长度={len(summary)}, key_improvements长度={len(key_improvements)}, attention_areas长度={len(attention_areas)}")
                logger.info(f"behavior_patterns长度={len(behavior_patterns)}, recommendations类型={type(recommendations).__name__}")
                
                # 确保所有字段都是字符串类型
                if not isinstance(summary, str):
                    logger.warning(f"summary不是字符串类型，强制转换: {type(summary).__name__} -> str")
                    summary = str(summary)
                
                if not isinstance(key_improvements, str):
                    logger.warning(f"key_improvements不是字符串类型，强制转换: {type(key_improvements).__name__} -> str")
                    key_improvements = str(key_improvements)
                
                if not isinstance(attention_areas, str):
                    logger.warning(f"attention_areas不是字符串类型，强制转换: {type(attention_areas).__name__} -> str")
                    attention_areas = str(attention_areas)
                
                if not isinstance(behavior_patterns, str):
                    logger.warning(f"behavior_patterns不是字符串类型，强制转换: {type(behavior_patterns).__name__} -> str")
                    behavior_patterns = str(behavior_patterns)
                
                if not isinstance(recommendations, str):
                    logger.warning(f"recommendations不是字符串类型，强制转换: {type(recommendations).__name__} -> str")
                    recommendations = str(recommendations)
                
                # 创建或更新报告
                report, created = StatisticsReport.objects.update_or_create(
                    child_id=child_id,
                    report_type=report_type,
                    period_start=start_date,
                    period_end=end_date,
                    defaults={
                        'summary': summary,
                        'key_improvements': key_improvements,
                        'attention_areas': attention_areas,
                        'behavior_patterns': behavior_patterns,
                        'recommendations': recommendations,
                        'is_deleted': False
                    }
                )
                
                if created:
                    logger.info(f"创建了新的报告: ID={report.id}")
                else:
                    logger.info(f"更新了已有报告: ID={report.id}")
                
                # 记录日志
                logger.info(f"为儿童[{child_id}]{child.nickname}生成{report_type}报告成功")
                
                return report
            except Exception as e:
                logger.error(f"创建或更新报告失败: {str(e)}")
                import traceback
                logger.error(f"错误详情: {traceback.format_exc()}")
                raise
        except Exception as e:
            logger.error(f"构建报告内容失败: {str(e)}")
            import traceback
            logger.error(f"错误详情: {traceback.format_exc()}")
            raise
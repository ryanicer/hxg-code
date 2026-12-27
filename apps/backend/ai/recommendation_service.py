"""
建议生成服务
整合AI分析模块、提示词管理器和LLM服务，生成专业化AI建议
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

from django.db.models import Avg, Count, Q
from django.utils import timezone

from .llm_service import AIRecommendationService
from .analyzers.habit_classifier import HabitClassifier
from .analyzers.completion_analyzer import CompletionPatternAnalyzer

# 配置日志
logger = logging.getLogger(__name__)


class RecommendationService:
    """建议生成服务
    
    整合各个AI组件，为儿童生成专业化AI建议
    """
    
    def __init__(self):
        """初始化服务"""
        self.ai_recommendation_service = AIRecommendationService()
    
    def generate_weekly_report_recommendations(self, child_id: int) -> Dict[str, Any]:
        """
        为周报生成AI建议
        
        参数:
            child_id: 孩子ID
            
        返回:
            包含AI建议的字典
        """
        try:
            # 1. 获取孩子信息
            child_info = self._get_child_info(child_id)
            if not child_info:
                logger.error(f"无法获取ID为{child_id}的孩子信息")
                return {"error": "找不到指定的孩子信息"}
            
            # 2. 统计习惯数据
            statistics_data = self._collect_habit_statistics(child_id)
            
            # 3. 生成AI建议
            recommendations = self.ai_recommendation_service.generate_recommendations(
                child_id=child_id,
                child_name=child_info['name'],
                child_age=child_info['age'],
                statistics_data=statistics_data
            )
            
            # 4. 记录建议生成
            self._log_recommendation_generation(child_id, recommendations)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"生成周报AI建议失败: {str(e)}")
            return {
                "error": "生成建议时发生错误",
                "message": str(e)
            }
    
    def _get_child_info(self, child_id: int) -> Optional[Dict[str, Any]]:
        """
        获取孩子的基本信息
        
        参数:
            child_id: 孩子ID
            
        返回:
            包含孩子信息的字典，如果找不到则返回None
        """
        try:
            # 使用Django ORM获取孩子信息
            from django.apps import apps
            Child = apps.get_model('users', 'Child')
            
            child = Child.objects.filter(id=child_id).first()
            if not child:
                return None
                
            # 计算年龄
            today = timezone.now().date()
            age = today.year - child.birthday.year - ((today.month, today.day) < (child.birthday.month, child.birthday.day)) if child.birthday else 0
            
            return {
                'id': child.id,
                'name': child.nickname,  # 这里改用nickname
                'age': age,
                'gender': child.gender
            }
            
        except Exception as e:
            logger.error(f"获取孩子信息失败: {str(e)}")
            return None
    
    def _collect_habit_statistics(self, child_id: int) -> Dict[str, Any]:
        """
        收集孩子的习惯统计数据
        
        参数:
            child_id: 孩子ID
            
        返回:
            包含习惯统计信息的字典
        """
        try:
            # 使用Django ORM查询习惯数据
            from django.apps import apps
            Habit = apps.get_model('habits', 'Habit')
            HabitRecord = apps.get_model('habits', 'HabitRecord')
            
            # 1. 获取时间范围 - 最近两周
            end_date = timezone.now().date()
            start_date = end_date - timedelta(days=14)
            prev_start_date = start_date - timedelta(days=14)
            
            # 2. 获取孩子的所有习惯
            habits = Habit.objects.filter(child_id=child_id, status=1)
            
            if not habits.exists():
                return {
                    "overall_completion_rate": 0,
                    "completion_trend": "无数据",
                    "best_habit": {"name": "无", "category": "未分类", "difficulty": 1},
                    "concern_habit": {"name": "无", "category": "未分类", "difficulty": 1},
                    "habit_pattern_analysis": "暂无足够数据分析习惯模式"
                }
            
            # 3. 获取本周期完成记录
            completions = HabitRecord.objects.filter(
                habit__in=habits,
                completed_date__gte=start_date,
                completed_date__lte=end_date
            )
            
            # 4. 获取上周期完成记录
            prev_completions = HabitRecord.objects.filter(
                habit__in=habits,
                completed_date__gte=prev_start_date,
                completed_date__lt=start_date
            )
            
            # 5. 计算总体完成率
            total_records = completions.count()
            completed_records = completions.filter(completed=True).count()
            
            overall_completion_rate = 0
            if total_records > 0:
                overall_completion_rate = round((completed_records / total_records) * 100)
            
            # 6. 计算上周期完成率变化趋势
            prev_total_records = prev_completions.count()
            prev_completed_records = prev_completions.filter(completed=True).count()
            
            prev_completion_rate = 0
            if prev_total_records > 0:
                prev_completion_rate = (prev_completed_records / prev_total_records) * 100
            
            if overall_completion_rate > prev_completion_rate + 5:
                completion_trend = "显著提升"
            elif overall_completion_rate > prev_completion_rate:
                completion_trend = "有所提高"
            elif overall_completion_rate < prev_completion_rate - 5:
                completion_trend = "明显下降"
            elif overall_completion_rate < prev_completion_rate:
                completion_trend = "略有下降"
            else:
                completion_trend = "保持稳定"
            
            # 7. 找出表现最佳和最需要关注的习惯
            habit_stats = []
            
            for habit in habits:
                habit_completions = completions.filter(habit=habit)
                total = habit_completions.count()
                completed = habit_completions.filter(completed=True).count()
                
                completion_rate = 0
                if total > 0:
                    completion_rate = (completed / total) * 100
                
                # 使用习惯分类器获取习惯分类信息
                classification = HabitClassifier.classify_habit(habit.name, habit.description)
                
                habit_stats.append({
                    'id': habit.id,
                    'name': habit.name,
                    'category': classification.get('primary_category', '未分类'),
                    'difficulty': classification.get('difficulty', 3),
                    'completion_rate': completion_rate,
                    'total_records': total
                })
            
            # 按完成率排序
            habit_stats.sort(key=lambda x: (-x['completion_rate'], -x['total_records']))
            
            # 获取最佳和最需关注的习惯
            best_habit = habit_stats[0] if habit_stats else {
                "name": "无", "category": "未分类", "difficulty": 1
            }
            
            concern_habit = habit_stats[-1] if len(habit_stats) > 1 else {
                "name": "无", "category": "未分类", "difficulty": 1
            }
            
            # 8. 生成习惯模式分析
            habit_pattern_analysis = "暂无足够数据分析习惯模式"
            
            if total_records > 7:
                # 获取某个习惯的历史数据进行模式分析
                sample_habit = habits.first()
                sample_history = []
                
                for i in range(14):
                    check_date = end_date - timedelta(days=i)
                    completion = HabitRecord.objects.filter(
                        habit=sample_habit,
                        completed_date=check_date
                    ).first()
                    
                    if completion:
                        sample_history.append({
                            'date': check_date.strftime('%Y-%m-%d'),
                            'completed': completion.completed
                        })
                
                if sample_history:
                    pattern_analysis = CompletionPatternAnalyzer.analyze_completion_pattern(sample_history)
                    habit_pattern_analysis = f"习惯一致性: {pattern_analysis.get('consistency')*100:.0f}%, " + \
                                           f"趋势: {pattern_analysis.get('trend')}, " + \
                                           f"模式: {pattern_analysis.get('pattern_description')}"
            
            # 9. 返回统计数据
            return {
                "overall_completion_rate": overall_completion_rate,
                "completion_trend": completion_trend,
                "best_habit": best_habit,
                "concern_habit": concern_habit,
                "habit_pattern_analysis": habit_pattern_analysis
            }
            
        except Exception as e:
            logger.error(f"收集习惯统计数据失败: {str(e)}")
            return {
                "overall_completion_rate": 0,
                "completion_trend": "无数据",
                "best_habit": {"name": "无", "category": "未分类", "difficulty": 1},
                "concern_habit": {"name": "无", "category": "未分类", "difficulty": 1},
                "habit_pattern_analysis": "数据分析过程中发生错误"
            }
    
    def _log_recommendation_generation(self, child_id: int, recommendations: Dict[str, Any]) -> None:
        """
        记录建议生成，可用于后续分析和改进
        
        参数:
            child_id: 孩子ID
            recommendations: 生成的建议
        """
        try:
            # 这里可以实现记录逻辑，例如保存到数据库或日志文件
            logger.info(f"为孩子ID {child_id} 生成AI建议: {len(recommendations.get('recommendations', []))} 条建议")
        except Exception as e:
            logger.error(f"记录建议生成失败: {str(e)}")

    def generate_monthly_report_recommendations(self, child_id: int) -> Dict[str, Any]:
        """
        为月度报告生成AI建议
        
        参数:
            child_id: 孩子ID
            
        返回:
            包含AI建议的字典
        """
        try:
            # 1. 获取孩子信息
            child_info = self._get_child_info(child_id)
            if not child_info:
                logger.error(f"无法获取ID为{child_id}的孩子信息")
                return {"error": "找不到指定的孩子信息"}
            
            # 2. 统计习惯数据 (使用更长的时间范围)
            statistics_data = self._collect_monthly_habit_statistics(child_id)
            
            # 3. 生成AI建议
            recommendations = self.ai_recommendation_service.generate_recommendations(
                child_id=child_id,
                child_name=child_info['name'],
                child_age=child_info['age'],
                statistics_data=statistics_data,
                report_type="monthly"
            )
            
            # 4. 记录建议生成
            self._log_recommendation_generation(child_id, recommendations)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"生成月度报告AI建议失败: {str(e)}")
            return {
                "error": "生成建议时发生错误",
                "message": str(e)
            }

    def _collect_monthly_habit_statistics(self, child_id: int) -> Dict[str, Any]:
        """
        收集孩子的月度习惯统计数据
        
        参数:
            child_id: 孩子ID
            
        返回:
            包含习惯统计信息的字典
        """
        try:
            # 使用Django ORM查询习惯数据
            from django.apps import apps
            Habit = apps.get_model('habits', 'Habit')
            HabitRecord = apps.get_model('habits', 'HabitRecord')
            
            # 1. 获取时间范围 - 最近30天和前30天
            end_date = timezone.now().date()
            start_date = end_date - timedelta(days=30)
            prev_start_date = start_date - timedelta(days=30)
            
            # 2. 获取孩子的所有习惯
            habits = Habit.objects.filter(child_id=child_id, status=1)
            
            if not habits.exists():
                return {
                    "overall_completion_rate": 0,
                    "completion_trend": "无数据",
                    "best_habit": {"name": "无", "category": "未分类", "difficulty": 1},
                    "concern_habit": {"name": "无", "category": "未分类", "difficulty": 1},
                    "habit_pattern_analysis": "暂无足够数据分析习惯模式",
                    "monthly_consistency": 0
                }
            
            # 3. 获取本月完成记录
            completions = HabitRecord.objects.filter(
                habit__in=habits,
                completed_date__gte=start_date,
                completed_date__lte=end_date
            )
            
            # 4. 获取上一个月完成记录
            prev_completions = HabitRecord.objects.filter(
                habit__in=habits,
                completed_date__gte=prev_start_date,
                completed_date__lt=start_date
            )
            
            # 5. 计算总体完成率
            total_records = completions.count()
            completed_records = completions.filter(completed=True).count()
            
            overall_completion_rate = 0
            if total_records > 0:
                overall_completion_rate = round((completed_records / total_records) * 100)
            
            # 6. 计算上一个月完成率变化趋势
            prev_total_records = prev_completions.count()
            prev_completed_records = prev_completions.filter(completed=True).count()
            
            prev_completion_rate = 0
            if prev_total_records > 0:
                prev_completion_rate = (prev_completed_records / prev_total_records) * 100
            
            if overall_completion_rate > prev_completion_rate + 5:
                completion_trend = "显著提升"
            elif overall_completion_rate > prev_completion_rate:
                completion_trend = "有所提高"
            elif overall_completion_rate < prev_completion_rate - 5:
                completion_trend = "明显下降"
            elif overall_completion_rate < prev_completion_rate:
                completion_trend = "略有下降"
            else:
                completion_trend = "保持稳定"
            
            # 7. 找出表现最佳和最需要关注的习惯
            habit_stats = []
            
            for habit in habits:
                habit_completions = completions.filter(habit=habit)
                total = habit_completions.count()
                completed = habit_completions.filter(completed=True).count()
                
                completion_rate = 0
                if total > 0:
                    completion_rate = (completed / total) * 100
                
                # 使用习惯分类器获取习惯分类信息
                classification = HabitClassifier.classify_habit(habit.name, habit.description)
                
                habit_stats.append({
                    'id': habit.id,
                    'name': habit.name,
                    'category': classification.get('primary_category', '未分类'),
                    'difficulty': classification.get('difficulty', 3),
                    'completion_rate': completion_rate,
                    'total_records': total
                })
            
            # 按完成率排序
            habit_stats.sort(key=lambda x: (-x['completion_rate'], -x['total_records']))
            
            # 获取最佳和最需关注的习惯
            best_habit = habit_stats[0] if habit_stats else {
                "name": "无", "category": "未分类", "difficulty": 1
            }
            
            concern_habit = habit_stats[-1] if len(habit_stats) > 1 else {
                "name": "无", "category": "未分类", "difficulty": 1
            }
            
            # 8. 生成习惯模式分析和月度一致性
            habit_pattern_analysis = "暂无足够数据分析习惯模式"
            monthly_consistency = 0
            
            if total_records > 15:  # 至少需要半个月的数据
                # 获取所有习惯的历史数据进行模式分析
                all_habit_patterns = []
                
                for habit in habits:
                    habit_history = []
                    
                    for i in range(30):
                        check_date = end_date - timedelta(days=i)
                        completion = HabitRecord.objects.filter(
                            habit=habit,
                            completed_date=check_date
                        ).first()
                        
                        if completion:
                            habit_history.append({
                                'date': check_date.strftime('%Y-%m-%d'),
                                'completed': completion.completed
                            })
                    
                    if habit_history:
                        pattern_analysis = CompletionPatternAnalyzer.analyze_completion_pattern(habit_history)
                        all_habit_patterns.append(pattern_analysis)
                
                # 计算整体一致性
                if all_habit_patterns:
                    avg_consistency = sum(p.get('consistency', 0) for p in all_habit_patterns) / len(all_habit_patterns)
                    monthly_consistency = round(avg_consistency * 100)
                    
                    # 选择一个主要习惯的模式描述
                    primary_pattern = all_habit_patterns[0] if all_habit_patterns else {}
                    trend = primary_pattern.get('trend', '保持稳定')
                    pattern_desc = primary_pattern.get('pattern_description', '无明显模式')
                    
                    habit_pattern_analysis = f"月度习惯一致性: {monthly_consistency}%, " + \
                                        f"整体趋势: {trend}, " + \
                                        f"主要模式: {pattern_desc}"
            
            # 9. 返回统计数据
            return {
                "overall_completion_rate": overall_completion_rate,
                "completion_trend": completion_trend,
                "best_habit": best_habit,
                "concern_habit": concern_habit,
                "habit_pattern_analysis": habit_pattern_analysis,
                "monthly_consistency": monthly_consistency
            }
            
        except Exception as e:
            logger.error(f"收集月度习惯统计数据失败: {str(e)}")
            return {
                "overall_completion_rate": 0,
                "completion_trend": "无数据",
                "best_habit": {"name": "无", "category": "未分类", "difficulty": 1},
                "concern_habit": {"name": "无", "category": "未分类", "difficulty": 1},
                "habit_pattern_analysis": "数据分析过程中发生错误",
                "monthly_consistency": 0
            }
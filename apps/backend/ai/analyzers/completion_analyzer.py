"""
习惯完成模式分析器
分析儿童习惯完成的模式和特点
"""
from typing import Dict, List, Any
from datetime import datetime, timedelta
import statistics
from collections import Counter


class CompletionPatternAnalyzer:
    """习惯完成模式分析器"""
    
    @classmethod
    def analyze_weekly_completions(cls, completion_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        分析一周的习惯完成情况
        
        参数:
            completion_data: 习惯完成数据列表，每个元素包含日期和完成状态
            
        返回:
            包含各种完成模式分析的字典
        """
        if not completion_data:
            return {
                "overall_completion_rate": 0,
                "completion_trend": "无数据",
                "day_patterns": {},
                "best_day": None,
                "worst_day": None,
                "consistency_score": 0,
                "streak_info": {"current_streak": 0, "max_streak": 0}
            }
        
        # 提取完成率
        completion_counts = {"completed": 0, "missed": 0, "total": len(completion_data)}
        completion_by_day = {}
        
        # 按日期排序数据
        sorted_data = sorted(completion_data, key=lambda x: x.get("date", datetime.now()))
        
        # 分析每日完成情况
        daily_status = []
        for entry in sorted_data:
            completed = entry.get("completed", False)
            date_str = entry.get("date", datetime.now()).strftime("%Y-%m-%d")
            day_of_week = entry.get("date", datetime.now()).strftime("%A")
            
            daily_status.append(1 if completed else 0)
            
            if completed:
                completion_counts["completed"] += 1
            else:
                completion_counts["missed"] += 1
            
            if day_of_week not in completion_by_day:
                completion_by_day[day_of_week] = {"completed": 0, "total": 0}
            
            completion_by_day[day_of_week]["total"] += 1
            if completed:
                completion_by_day[day_of_week]["completed"] += 1
        
        # 计算总体完成率
        overall_completion_rate = (completion_counts["completed"] / completion_counts["total"]) * 100 if completion_counts["total"] > 0 else 0
        
        # 分析完成趋势
        completion_trend = cls._analyze_trend(daily_status)
        
        # 分析每日模式
        day_patterns = {}
        best_day = {"day": None, "rate": 0}
        worst_day = {"day": None, "rate": 100}
        
        for day, data in completion_by_day.items():
            rate = (data["completed"] / data["total"]) * 100 if data["total"] > 0 else 0
            day_patterns[day] = rate
            
            if rate > best_day["rate"]:
                best_day = {"day": day, "rate": rate}
            
            if rate < worst_day["rate"]:
                worst_day = {"day": day, "rate": rate}
        
        # 计算一致性分数
        consistency_score = cls._calculate_consistency(daily_status)
        
        # 分析连续完成情况
        streak_info = cls._analyze_streaks(daily_status)
        
        return {
            "overall_completion_rate": round(overall_completion_rate, 1),
            "completion_trend": completion_trend,
            "day_patterns": day_patterns,
            "best_day": best_day,
            "worst_day": worst_day,
            "consistency_score": consistency_score,
            "streak_info": streak_info
        }
    
    @classmethod
    def _analyze_trend(cls, daily_status: List[int]) -> str:
        """分析习惯完成的趋势"""
        if len(daily_status) < 3:
            return "数据不足"
        
        # 计算变化率
        changes = []
        for i in range(1, len(daily_status)):
            changes.append(daily_status[i] - daily_status[i-1])
        
        # 计算最近三天的平均变化
        recent_trend = sum(changes[-3:]) / 3 if len(changes) >= 3 else sum(changes) / len(changes)
        
        if recent_trend > 0.2:
            return "上升"
        elif recent_trend < -0.2:
            return "下降"
        else:
            return "稳定"
    
    @classmethod
    def _calculate_consistency(cls, daily_status: List[int]) -> float:
        """计算习惯完成的一致性分数"""
        if len(daily_status) < 2:
            return 0.0
        
        # 计算变化次数
        changes = 0
        for i in range(1, len(daily_status)):
            if daily_status[i] != daily_status[i-1]:
                changes += 1
        
        # 变化越少，一致性越高
        max_possible_changes = len(daily_status) - 1
        consistency = 1.0 - (changes / max_possible_changes) if max_possible_changes > 0 else 1.0
        
        # 如果全部未完成，一致性为0
        if sum(daily_status) == 0:
            consistency = 0.0
        
        return round(consistency * 100, 1)
    
    @classmethod
    def _analyze_streaks(cls, daily_status: List[int]) -> Dict[str, int]:
        """分析连续完成的情况"""
        if not daily_status:
            return {"current_streak": 0, "max_streak": 0}
        
        current_streak = 0
        max_streak = 0
        
        # 计算当前连续数和最大连续数
        for status in reversed(daily_status):  # 从最近的记录开始分析
            if status == 1:
                current_streak += 1
            else:
                break
        
        # 计算最大连续数
        streak = 0
        for status in daily_status:
            if status == 1:
                streak += 1
                max_streak = max(max_streak, streak)
            else:
                streak = 0
        
        return {
            "current_streak": current_streak,
            "max_streak": max_streak
        }
    
    @classmethod
    def analyze_habit_progress(cls, historical_data: List[Dict[str, Any]], current_week_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        分析习惯进步情况
        
        参数:
            historical_data: 历史习惯完成数据
            current_week_data: 当前周习惯完成数据
            
        返回:
            包含进步分析的字典
        """
        # 分析历史数据
        historical_analysis = cls.analyze_weekly_completions(historical_data) if historical_data else None
        
        # 分析当前周数据
        current_analysis = cls.analyze_weekly_completions(current_week_data)
        
        # 如果没有历史数据，只返回当前分析
        if not historical_analysis:
            return {
                "is_improved": None,
                "completion_rate_change": 0,
                "current_week": current_analysis,
                "insights": ["这是第一周跟踪此习惯，暂无历史对比数据"]
            }
        
        # 计算完成率变化
        rate_change = current_analysis["overall_completion_rate"] - historical_analysis["overall_completion_rate"]
        
        # 确定是否有改进
        is_improved = rate_change > 0
        
        # 生成见解
        insights = []
        
        if rate_change > 10:
            insights.append(f"习惯完成率显著提高 (+{rate_change:.1f}%)")
        elif rate_change > 0:
            insights.append(f"习惯完成率有所提高 (+{rate_change:.1f}%)")
        elif rate_change < -10:
            insights.append(f"习惯完成率明显下降 ({rate_change:.1f}%)")
        elif rate_change < 0:
            insights.append(f"习惯完成率略有下降 ({rate_change:.1f}%)")
        else:
            insights.append("习惯完成率保持不变")
        
        # 分析连续性
        current_streak = current_analysis["streak_info"]["current_streak"]
        if current_streak > 0:
            insights.append(f"当前已连续完成 {current_streak} 天")
        
        # 分析一致性变化
        consistency_change = current_analysis["consistency_score"] - historical_analysis["consistency_score"]
        if abs(consistency_change) > 15:
            direction = "提高" if consistency_change > 0 else "下降"
            insights.append(f"习惯一致性{direction} ({abs(consistency_change):.1f}分)")
        
        return {
            "is_improved": is_improved,
            "completion_rate_change": round(rate_change, 1),
            "current_week": current_analysis,
            "previous_period": historical_analysis,
            "insights": insights
        }
        
    @classmethod
    def analyze_completion_pattern(cls, completion_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        分析习惯完成模式
        
        参数:
            completion_data: 习惯完成数据列表，每个元素包含日期和完成状态
            
        返回:
            包含分析结果的字典
        """
        if not completion_data:
            return {
                "consistency": 0.0,
                "trend": "无数据",
                "pattern_description": "数据不足，无法分析模式"
            }
        
        # 提取完成状态
        daily_status = []
        for entry in completion_data:
            daily_status.append(1 if entry.get("completed", False) else 0)
        
        # 计算一致性
        consistency = cls._calculate_consistency(daily_status) / 100  # 转换为0-1的比例
        
        # 分析趋势
        trend = cls._analyze_trend(daily_status)
        
        # 分析模式描述
        pattern_description = "规律性完成"
        
        if consistency < 0.3:
            pattern_description = "完成极不规律"
        elif consistency < 0.6:
            pattern_description = "完成较不规律"
        
        # 分析日期模式
        weekday_pattern = cls._analyze_weekday_pattern(completion_data)
        if weekday_pattern:
            pattern_description = weekday_pattern
        
        return {
            "consistency": consistency,
            "trend": trend,
            "pattern_description": pattern_description
        }
    
    @classmethod
    def _analyze_weekday_pattern(cls, completion_data: List[Dict[str, Any]]) -> str:
        """分析星期几完成模式"""
        if len(completion_data) < 4:  # 需要足够的数据来分析
            return ""
        
        # 统计每天的完成情况
        weekday_stats = {
            "周一": {"total": 0, "completed": 0},
            "周二": {"total": 0, "completed": 0},
            "周三": {"total": 0, "completed": 0},
            "周四": {"total": 0, "completed": 0},
            "周五": {"total": 0, "completed": 0},
            "周六": {"total": 0, "completed": 0},
            "周日": {"total": 0, "completed": 0}
        }
        
        for entry in completion_data:
            # 尝试从日期字符串解析日期
            date_str = entry.get("date")
            if isinstance(date_str, str):
                try:
                    date_obj = datetime.strptime(date_str, "%Y-%m-%d")
                    weekday = date_obj.weekday()
                    
                    # 映射到中文星期
                    weekday_map = {
                        0: "周一", 1: "周二", 2: "周三", 3: "周四", 
                        4: "周五", 5: "周六", 6: "周日"
                    }
                    
                    weekday_name = weekday_map[weekday]
                    weekday_stats[weekday_name]["total"] += 1
                    if entry.get("completed", False):
                        weekday_stats[weekday_name]["completed"] += 1
                except ValueError:
                    continue
            elif hasattr(date_str, "weekday"):  # 如果是日期对象
                weekday = date_str.weekday()
                weekday_map = {
                    0: "周一", 1: "周二", 2: "周三", 3: "周四", 
                    4: "周五", 5: "周六", 6: "周日"
                }
                weekday_name = weekday_map[weekday]
                weekday_stats[weekday_name]["total"] += 1
                if entry.get("completed", False):
                    weekday_stats[weekday_name]["completed"] += 1
        
        # 计算每天的完成率
        weekday_rates = {}
        for day, stats in weekday_stats.items():
            if stats["total"] > 0:
                weekday_rates[day] = stats["completed"] / stats["total"]
        
        if not weekday_rates:
            return ""
        
        # 分析工作日和周末
        workdays = ["周一", "周二", "周三", "周四", "周五"]
        weekends = ["周六", "周日"]
        
        workday_rates = [weekday_rates.get(day, 0) for day in workdays if day in weekday_rates]
        weekend_rates = [weekday_rates.get(day, 0) for day in weekends if day in weekday_rates]
        
        if workday_rates and weekend_rates:
            avg_workday = sum(workday_rates) / len(workday_rates)
            avg_weekend = sum(weekend_rates) / len(weekend_rates)
            
            if avg_workday > avg_weekend + 0.2:
                return "工作日表现更好"
            elif avg_weekend > avg_workday + 0.2:
                return "周末表现更好"
        
        # 分析是否有特定的日子表现突出
        best_day = max(weekday_rates.items(), key=lambda x: x[1]) if weekday_rates else (None, 0)
        worst_day = min(weekday_rates.items(), key=lambda x: x[1]) if weekday_rates else (None, 0)
        
        if best_day[1] > 0.8 and best_day[1] - worst_day[1] > 0.4:
            return f"{best_day[0]}表现最佳"
        
        return ""

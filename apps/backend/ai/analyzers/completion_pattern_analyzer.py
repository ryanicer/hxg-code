"""
完成模式分析器
分析儿童习惯完成的模式和趋势
"""
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import math
import numpy as np
from collections import Counter


class CompletionPatternAnalyzer:
    """习惯完成模式分析器"""
    
    @classmethod
    def analyze_completion_pattern(cls, completion_records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        分析习惯完成模式
        
        参数:
            completion_records: 习惯完成记录列表，每个记录包含日期和完成状态
                示例: [
                    {"date": "2025-01-01", "is_completed": True},
                    {"date": "2025-01-02", "is_completed": False},
                    ...
                ]
            
        返回:
            包含习惯完成模式分析结果的字典
        """
        if not completion_records:
            return {
                "completion_rate": 0,
                "trend": "无数据",
                "streak": {"current": 0, "longest": 0},
                "patterns": {},
                "insights": ["数据不足，无法进行有效分析"]
            }
        
        # 确保记录按日期排序
        sorted_records = sorted(completion_records, key=lambda x: x["date"])
        
        # 转换日期格式
        for record in sorted_records:
            if isinstance(record["date"], str):
                record["date"] = datetime.strptime(record["date"], "%Y-%m-%d").date()
        
        # 基本统计
        completion_rate = cls._calculate_completion_rate(sorted_records)
        trend = cls._analyze_trend(sorted_records)
        streaks = cls._analyze_streaks(sorted_records)
        patterns = cls._identify_patterns(sorted_records)
        insights = cls._generate_insights(completion_rate, trend, streaks, patterns)
        
        return {
            "completion_rate": completion_rate,
            "trend": trend["description"],
            "trend_details": trend,
            "streak": streaks,
            "patterns": patterns,
            "insights": insights
        }
    
    @classmethod
    def _calculate_completion_rate(cls, records: List[Dict[str, Any]]) -> float:
        """计算完成率"""
        if not records:
            return 0
        
        completed_count = sum(1 for record in records if record["is_completed"])
        return round(completed_count / len(records) * 100, 2)
    
    @classmethod
    def _analyze_trend(cls, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """分析完成趋势"""
        if len(records) < 7:
            return {
                "description": "数据不足",
                "coefficient": 0,
                "details": "需要至少7天的数据来分析趋势"
            }
        
        # 将记录转换为时间序列数据
        days = list(range(1, len(records) + 1))
        completions = [1 if record["is_completed"] else 0 for record in records]
        
        # 计算移动平均
        window_size = min(7, len(records))
        moving_avgs = []
        
        for i in range(len(completions) - window_size + 1):
            window = completions[i:i + window_size]
            moving_avgs.append(sum(window) / window_size)
        
        # 计算线性趋势 (简化版)
        if len(days) > 1:
            days_mean = sum(days) / len(days)
            completions_mean = sum(completions) / len(completions)
            
            numerator = sum((days[i] - days_mean) * (completions[i] - completions_mean) for i in range(len(days)))
            denominator = sum((days[i] - days_mean) ** 2 for i in range(len(days)))
            
            slope = numerator / denominator if denominator != 0 else 0
            trend_coefficient = slope
        else:
            trend_coefficient = 0
        
        # 判断趋势类型
        if abs(trend_coefficient) < 0.01:
            trend_description = "稳定"
            trend_details = "习惯完成保持稳定，没有明显的上升或下降趋势"
        elif trend_coefficient > 0:
            strength = "轻微" if trend_coefficient < 0.03 else ("明显" if trend_coefficient < 0.07 else "强烈")
            trend_description = f"{strength}上升"
            trend_details = f"习惯完成率呈{strength}上升趋势，表明正在逐渐养成"
        else:
            strength = "轻微" if abs(trend_coefficient) < 0.03 else ("明显" if abs(trend_coefficient) < 0.07 else "强烈")
            trend_description = f"{strength}下降"
            trend_details = f"习惯完成率呈{strength}下降趋势，可能需要关注"
        
        # 计算短期趋势 (最近7天)
        short_term_records = records[-min(7, len(records)):]
        short_term_completions = [1 if record["is_completed"] else 0 for record in short_term_records]
        short_term_completion_rate = sum(short_term_completions) / len(short_term_completions) * 100
        
        # 计算长期趋势 (如果可用)
        long_term_trend = None
        if len(records) >= 14:
            first_half = records[:(len(records) // 2)]
            second_half = records[(len(records) // 2):]
            
            first_half_rate = cls._calculate_completion_rate(first_half)
            second_half_rate = cls._calculate_completion_rate(second_half)
            
            rate_diff = second_half_rate - first_half_rate
            if abs(rate_diff) < 5:
                long_term_trend = "稳定"
            elif rate_diff > 0:
                long_term_trend = "改善"
            else:
                long_term_trend = "退步"
        
        return {
            "description": trend_description,
            "coefficient": trend_coefficient,
            "details": trend_details,
            "recent_rate": round(short_term_completion_rate, 2),
            "long_term_trend": long_term_trend
        }
    
    @classmethod
    def _analyze_streaks(cls, records: List[Dict[str, Any]]) -> Dict[str, int]:
        """分析连续完成情况"""
        if not records:
            return {"current": 0, "longest": 0, "longest_start_date": None, "longest_end_date": None}
        
        current_streak = 0
        longest_streak = 0
        longest_start = None
        longest_end = None
        streak_start = None
        
        # 从最近的记录开始分析当前连续情况
        for i in range(len(records) - 1, -1, -1):
            if records[i]["is_completed"]:
                if current_streak == 0:
                    streak_start = records[i]["date"]
                current_streak += 1
            else:
                break
        
        # 分析最长连续记录
        temp_streak = 0
        for i in range(len(records)):
            if records[i]["is_completed"]:
                if temp_streak == 0:
                    temp_start = records[i]["date"]
                temp_streak += 1
                if temp_streak > longest_streak:
                    longest_streak = temp_streak
                    longest_start = temp_start
                    longest_end = records[i]["date"]
            else:
                temp_streak = 0
        
        return {
            "current": current_streak,
            "longest": longest_streak,
            "longest_start_date": longest_start.strftime("%Y-%m-%d") if longest_start else None,
            "longest_end_date": longest_end.strftime("%Y-%m-%d") if longest_end else None
        }
    
    @classmethod
    def _identify_patterns(cls, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """识别完成模式"""
        if len(records) < 7:
            return {
                "weekday_vs_weekend": {"pattern": "数据不足", "details": {}},
                "time_of_day": {"pattern": "数据不足", "details": {}},
                "periodic_patterns": {"pattern": "数据不足", "details": {}}
            }
        
        patterns = {}
        
        # 工作日 vs 周末模式
        weekday_pattern = cls._analyze_weekday_weekend_pattern(records)
        patterns["weekday_vs_weekend"] = weekday_pattern
        
        # 时间段模式分析 (如果有时间信息)
        time_pattern = cls._analyze_time_of_day_pattern(records)
        if time_pattern:
            patterns["time_of_day"] = time_pattern
        
        # 周期性模式分析
        periodic_pattern = cls._analyze_periodic_pattern(records)
        patterns["periodic_patterns"] = periodic_pattern
        
        return patterns
    
    @classmethod
    def _analyze_weekday_weekend_pattern(cls, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """分析工作日与周末的完成模式"""
        weekday_records = []
        weekend_records = []
        
        for record in records:
            # 获取日期的星期几 (0是周一，6是周日)
            weekday = record["date"].weekday()
            if weekday < 5:  # 周一至周五
                weekday_records.append(record)
            else:  # 周六、周日
                weekend_records.append(record)
        
        weekday_rate = cls._calculate_completion_rate(weekday_records) if weekday_records else 0
        weekend_rate = cls._calculate_completion_rate(weekend_records) if weekend_records else 0
        
        # 判断模式
        if abs(weekday_rate - weekend_rate) < 10:
            pattern = "一致"
            details = "工作日和周末的完成情况相似"
        elif weekday_rate > weekend_rate:
            diff = weekday_rate - weekend_rate
            strength = "略微" if diff < 20 else ("明显" if diff < 40 else "显著")
            pattern = f"工作日{strength}更好"
            details = f"工作日的完成率{strength}高于周末"
        else:
            diff = weekend_rate - weekday_rate
            strength = "略微" if diff < 20 else ("明显" if diff < 40 else "显著")
            pattern = f"周末{strength}更好"
            details = f"周末的完成率{strength}高于工作日"
        
        # 按星期几详细统计
        daily_stats = {}
        for i in range(7):
            day_records = [record for record in records if record["date"].weekday() == i]
            day_rate = cls._calculate_completion_rate(day_records) if day_records else 0
            day_name = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][i]
            daily_stats[day_name] = round(day_rate, 2)
        
        return {
            "pattern": pattern,
            "details": details,
            "weekday_rate": round(weekday_rate, 2),
            "weekend_rate": round(weekend_rate, 2),
            "daily_stats": daily_stats
        }
    
    @classmethod
    def _analyze_time_of_day_pattern(cls, records: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """分析一天中不同时段的完成模式"""
        # 检查记录中是否有时间信息
        has_time_info = False
        for record in records:
            if record.get("time"):
                has_time_info = True
                break
        
        if not has_time_info:
            return None
        
        # 定义时间段
        time_periods = {
            "早晨": (datetime.strptime("06:00", "%H:%M").time(), datetime.strptime("10:00", "%H:%M").time()),
            "中午": (datetime.strptime("10:00", "%H:%M").time(), datetime.strptime("14:00", "%H:%M").time()),
            "下午": (datetime.strptime("14:00", "%H:%M").time(), datetime.strptime("18:00", "%H:%M").time()),
            "晚上": (datetime.strptime("18:00", "%H:%M").time(), datetime.strptime("22:00", "%H:%M").time()),
            "夜间": (datetime.strptime("22:00", "%H:%M").time(), datetime.strptime("06:00", "%H:%M").time())
        }
        
        # 统计各时段完成情况
        period_stats = {period: {"total": 0, "completed": 0} for period in time_periods}
        
        for record in records:
            if not record.get("time"):
                continue
            
            # 解析时间
            if isinstance(record["time"], str):
                record_time = datetime.strptime(record["time"], "%H:%M").time()
            else:
                record_time = record["time"]
            
            # 判断属于哪个时段
            for period, (start_time, end_time) in time_periods.items():
                # 特殊处理夜间时段跨天的情况
                if period == "夜间":
                    if record_time >= start_time or record_time < end_time:
                        period_stats[period]["total"] += 1
                        if record["is_completed"]:
                            period_stats[period]["completed"] += 1
                        break
                else:
                    if start_time <= record_time < end_time:
                        period_stats[period]["total"] += 1
                        if record["is_completed"]:
                            period_stats[period]["completed"] += 1
                        break
        
        # 计算各时段完成率
        period_rates = {}
        best_period = None
        worst_period = None
        best_rate = -1
        worst_rate = 101
        
        for period, stats in period_stats.items():
            if stats["total"] > 0:
                rate = round(stats["completed"] / stats["total"] * 100, 2)
                period_rates[period] = rate
                
                if rate > best_rate:
                    best_rate = rate
                    best_period = period
                
                if rate < worst_rate:
                    worst_rate = rate
                    worst_period = period
        
        # 生成结论
        if not period_rates:
            pattern = "无法分析"
            details = "无足够时间数据进行分析"
        elif max(period_rates.values()) - min(period_rates.values()) < 15:
            pattern = "各时段表现一致"
            details = "习惯完成在一天中的各个时段表现相似"
        else:
            pattern = f"{best_period}时段最佳"
            details = f"{best_period}完成率最高({best_rate}%)，{worst_period}完成率最低({worst_rate}%)"
        
        return {
            "pattern": pattern,
            "details": details,
            "period_rates": period_rates,
            "best_period": best_period,
            "worst_period": worst_period
        }
    
    @classmethod
    def _analyze_periodic_pattern(cls, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """分析周期性模式"""
        if len(records) < 14:
            return {
                "pattern": "数据不足",
                "details": "需要至少14天的数据来分析周期性模式",
                "cycles": {}
            }
        
        # 将记录转换为时间序列
        dates = [record["date"] for record in records]
        completions = [1 if record["is_completed"] else 0 for record in records]
        
        # 计算自相关系数
        max_lag = min(14, len(records) // 2)  # 最大滞后不超过数据长度的一半或14天
        autocorrelations = []
        
        for lag in range(1, max_lag + 1):
            # 计算自相关系数
            n = len(completions) - lag
            lag_data = completions[lag:]
            orig_data = completions[:n]
            
            if not orig_data or not lag_data:
                autocorrelations.append(0)
                continue
            
            # 计算均值
            mean_orig = sum(orig_data) / len(orig_data)
            mean_lag = sum(lag_data) / len(lag_data)
            
            # 计算分子 (协方差)
            numerator = sum((orig_data[i] - mean_orig) * (lag_data[i] - mean_lag) for i in range(n))
            
            # 计算分母 (标准差的乘积)
            std_orig = math.sqrt(sum((x - mean_orig) ** 2 for x in orig_data) / n)
            std_lag = math.sqrt(sum((x - mean_lag) ** 2 for x in lag_data) / n)
            denominator = std_orig * std_lag * n
            
            # 计算自相关系数
            if denominator != 0:
                autocorr = numerator / denominator
            else:
                autocorr = 0
            
            autocorrelations.append(autocorr)
        
        # 寻找峰值 (可能的周期)
        peaks = []
        for i in range(1, len(autocorrelations) - 1):
            if autocorrelations[i] > autocorrelations[i-1] and autocorrelations[i] > autocorrelations[i+1]:
                if autocorrelations[i] > 0.2:  # 只考虑相关性较强的峰值
                    peaks.append((i + 1, autocorrelations[i]))
        
        # 排序峰值
        peaks.sort(key=lambda x: x[1], reverse=True)
        
        # 分析周期性结果
        cycles = {}
        if peaks:
            for period, correlation in peaks[:3]:  # 最多显示前3个周期
                cycles[f"{period}天"] = round(correlation, 3)
        
        # 生成结论
        if not peaks:
            pattern = "无明显周期"
            details = "未检测到明显的周期性模式"
        else:
            main_period, main_corr = peaks[0]
            if main_period == 7 or abs(main_period - 7) <= 1:
                pattern = "每周周期"
                details = "表现出明显的每周周期性，可能与工作日和周末规律相关"
            elif main_period == 14 or abs(main_period - 14) <= 1:
                pattern = "两周周期"
                details = "表现出约两周的周期性波动"
            elif main_period <= 3:
                pattern = "短周期波动"
                details = f"每{main_period}天出现一次规律性波动"
            else:
                pattern = f"{main_period}天周期"
                details = f"大约每{main_period}天完成情况会出现一次规律性变化"
        
        return {
            "pattern": pattern,
            "details": details,
            "cycles": cycles
        }
    
    @classmethod
    def _generate_insights(cls, completion_rate: float, trend: Dict[str, Any], 
                          streak: Dict[str, int], patterns: Dict[str, Any]) -> List[str]:
        """
        根据分析结果生成洞察和建议
        """
        insights = []
        
        # 1. 完成率相关洞察
        if completion_rate >= 80:
            insights.append(f"完成率表现优秀 ({completion_rate}%)，习惯已经形成良好基础")
        elif completion_rate >= 60:
            insights.append(f"完成率良好 ({completion_rate}%)，习惯正在逐步养成中")
        elif completion_rate >= 40:
            insights.append(f"完成率一般 ({completion_rate}%)，建议增加激励措施")
        else:
            insights.append(f"完成率较低 ({completion_rate}%)，可能需要调整习惯设定或增强引导")
        
        # 2. 趋势相关洞察
        if trend["description"] != "数据不足":
            if "上升" in trend["description"]:
                insights.append(f"习惯完成呈{trend['description']}趋势，表明正在逐渐适应并养成此习惯")
            elif "下降" in trend["description"]:
                insights.append(f"习惯完成呈{trend['description']}趋势，建议关注习惯养成的障碍因素")
            elif trend["description"] == "稳定" and completion_rate >= 70:
                insights.append("习惯完成保持稳定且表现良好，已形成稳固的习惯模式")
            elif trend["description"] == "稳定" and completion_rate < 50:
                insights.append("习惯完成率稳定但表现不佳，可能存在持续性障碍因素")
            
            # 近期趋势与长期趋势对比
            if trend.get("long_term_trend") and trend["long_term_trend"] != trend["description"]:
                if trend["long_term_trend"] == "改善":
                    insights.append("建议：保持当前策略")
                elif trend["long_term_trend"] == "退步":
                    insights.append("建议：重新评估习惯难度和激励方式")
        
        # 3. 连续完成相关洞察
        if streak["longest"] >= 21:
            insights.append(f"曾经连续完成{streak['longest']}天，已超过习惯养成黄金期，习惯基础牢固")
        elif streak["longest"] >= 14:
            insights.append(f"曾经连续完成{streak['longest']}天，接近习惯养成阶段，继续保持将形成稳定习惯")
        elif streak["longest"] >= 7:
            insights.append(f"最长连续完成{streak['longest']}天，表现出良好的持续性")
        else:
            insights.append(f"最长连续完成仅{streak['longest']}天，习惯尚未形成稳定性")
        
        if streak["current"] >= 3:
            insights.append(f"当前已连续完成{streak['current']}天，保持良好势头")
        
        # 4. 周期性模式洞察
        weekday_pattern = patterns.get("weekday_vs_weekend", {}).get("pattern")
        if weekday_pattern and weekday_pattern != "数据不足":
            if "工作日" in weekday_pattern and "更好" in weekday_pattern:
                insights.append(f"{weekday_pattern}，可以增强周末的引导与激励")
            elif "周末" in weekday_pattern and "更好" in weekday_pattern:
                insights.append(f"{weekday_pattern}，工作日可能受学校/工作影响，需调整策略")
            elif weekday_pattern == "一致":
                insights.append("工作日和周末表现一致，习惯稳定性良好")
        
        time_pattern = patterns.get("time_of_day", {}).get("pattern")
        if time_pattern and time_pattern not in ["数据不足", "无法分析"]:
            if "时段最佳" in time_pattern:
                best_period = patterns["time_of_day"].get("best_period")
                insights.append(f"{time_pattern}，建议优先在此时段安排习惯活动")
        
        periodic_pattern = patterns.get("periodic_patterns", {}).get("pattern")
        if periodic_pattern and periodic_pattern not in ["数据不足", "无明显周期"]:
            insights.append(f"表现出{periodic_pattern}，可针对性设计习惯引导策略")
        
        # 5. 综合建议
        if completion_rate < 50 and "下降" in trend.get("description", ""):
            insights.append("建议：重新评估习惯难度，考虑简化任务或增加阶段性目标")
        
        if patterns.get("weekday_vs_weekend", {}).get("weekday_rate", 0) - patterns.get("weekday_vs_weekend", {}).get("weekend_rate", 0) > 30:
            insights.append("建议：周末可设计更有趣的引导方式，提高完成动力")
        
        if streak["current"] == 0 and completion_rate > 50:
            insights.append("建议：尝试连续完成挑战，可设置特别奖励提高连续性")
        
        return insights

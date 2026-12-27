"""
习惯分类器测试脚本
"""
import sys
import os
from pprint import pprint

# 添加项目根目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.abspath(os.path.join(current_dir, '../../..'))
if backend_dir not in sys.path:
    sys.path.append(backend_dir)

from ai.analyzers.habit_classifier import HabitClassifier


def test_habit_classification():
    """测试习惯分类功能"""
    print("\n=== 测试习惯分类 ===")
    
    test_habits = [
        "每天阅读15分钟",
        "刷牙洗脸",
        "整理玩具",
        "课后复习笔记",
        "按时完成作业",
        "每天锻炼30分钟",
        "节约用水",
        "和爸爸妈妈聊天分享一天的经历"
    ]
    
    for habit in test_habits:
        habit_info = HabitClassifier.classify_habit(habit)
        
        print(f"\n习惯: {habit}")
        print(f"分类: {habit_info['primary_category']}")
        print(f"难度: {habit_info['difficulty']['level']}")
        print("能力领域:")
        for domain_info in habit_info['capability_domains']:
            print(f"  - {domain_info['domain']}: {', '.join(domain_info['capabilities'])}")
        print("-" * 50)


def test_difficulty_assessment():
    """测试习惯难度评估功能"""
    print("\n=== 测试习惯难度评估 ===")
    
    test_cases = [
        {"habit": "每天阅读5分钟", "age": 5},
        {"habit": "每天阅读30分钟", "age": 5},
        {"habit": "每天阅读30分钟", "age": 10},
        {"habit": "整理书包", "age": 6},
        {"habit": "自己记录作业", "age": 7},
        {"habit": "提前计划一周的学习安排", "age": 9},
        {"habit": "遇到困难先自己尝试解决", "age": 8},
        {"habit": "每周制定学习计划", "age": 12}
    ]
    
    for case in test_cases:
        habit = case["habit"]
        age = case["age"]
        habit_info = HabitClassifier.classify_habit(habit)
        
        # 年龄适合度分析
        age_appropriateness = HabitClassifier.analyze_age_appropriateness(habit_info, age)
        
        print(f"习惯: {habit}, 年龄: {age}岁")
        print(f"  难度: {habit_info['difficulty']['level']}")
        print(f"  年龄组: {age_appropriateness['age_group']}")
        print(f"  适合度: {age_appropriateness['appropriateness']}")
        if 'adjustment_suggestions' in age_appropriateness and age_appropriateness['adjustment_suggestions']:
            print(f"  建议: {age_appropriateness['adjustment_suggestions'][0]}")
        print()


def test_edge_cases():
    """测试边界情况"""
    print("\n=== 测试边界情况 ===")
    
    edge_cases = [
        "",  # 空字符串
        "的",  # 非习惯字符串
        "abcdefg",  # 英文字符串
        "每天吃饭睡觉打豆豆"  # 无法明确分类的习惯
    ]
    
    for habit in edge_cases:
        try:
            habit_info = HabitClassifier.classify_habit(habit)
            print(f"习惯: '{habit}' -> 分类: {habit_info['primary_category']}, 难度: {habit_info['difficulty']['level']}")
        except Exception as e:
            print(f"习惯: '{habit}' -> 错误: {str(e)}")


if __name__ == "__main__":
    # 运行所有测试
    test_habit_classification()
    test_difficulty_assessment()
    test_edge_cases()
    
    print("\n所有测试完成!")

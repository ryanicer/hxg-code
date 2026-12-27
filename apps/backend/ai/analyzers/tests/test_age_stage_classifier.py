"""
年龄阶段分类器测试脚本
"""
import sys
import os
from pprint import pprint

# 添加项目根目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.abspath(os.path.join(current_dir, '../../..'))
if backend_dir not in sys.path:
    sys.path.append(backend_dir)

from ai.analyzers.age_stage_classifier import AgeStageClassifier


def test_age_stage_classification():
    """测试年龄阶段分类功能"""
    print("\n=== 测试年龄阶段分类 ===")
    
    test_ages = [2, 4, 6, 8, 10, 12, 14]
    
    for age in test_ages:
        stage_info = AgeStageClassifier.classify(age)
        characteristics = AgeStageClassifier.get_learning_characteristics(age)
        
        print(f"\n年龄: {age}岁")
        print(f"发展阶段: {stage_info['stage']}")
        print(f"描述: {stage_info['description']}")
        print(f"年龄范围: {stage_info['age_range']}")
        print("特征:")
        for feature in stage_info['features']:
            print(f"  - {feature}")
        print("\n学习特点:")
        for key, value in characteristics.items():
            print(f"  - {key}: {value}")
        print("-" * 50)


def test_edge_cases():
    """测试边界情况"""
    print("\n=== 测试边界情况 ===")
    
    # 测试边界值
    edge_cases = [0, 1, 3, 5, 7, 9, 11, 13, 15, 18]
    
    for age in edge_cases:
        stage_info = AgeStageClassifier.classify(age)
        print(f"年龄: {age}岁 -> 发展阶段: {stage_info['stage']}")


def test_invalid_inputs():
    """测试无效输入"""
    print("\n=== 测试无效输入 ===")
    
    invalid_inputs = [-1, 20, 100]
    
    for age in invalid_inputs:
        try:
            stage_info = AgeStageClassifier.classify(age)
            print(f"年龄: {age}岁 -> 发展阶段: {stage_info['stage']}")
        except ValueError as e:
            print(f"年龄: {age}岁 -> 错误: {str(e)}")


if __name__ == "__main__":
    # 运行所有测试
    test_age_stage_classification()
    test_edge_cases()
    test_invalid_inputs()
    
    print("\n所有测试完成!")

"""
提示词模板管理器的单元测试
"""
import unittest
from unittest.mock import patch

from ..prompt_templates import AIPromptTemplate


class TestAIPromptTemplate(unittest.TestCase):
    """测试提示词模板管理器"""
    
    def test_generate_enhanced_prompt_with_complete_data(self):
        """测试生成完整提示词"""
        # 准备测试数据
        child_data = {
            'id': 1,
            'name': '小明',
            'age': 7,
            'development_stage': '小学初期',
            'development_characteristics': ['具有好奇心', '喜欢探索', '开始形成自我意识'],
            'development_focus': ['学习兴趣培养', '社交能力提升', '基本生活习惯']
        }
        
        statistics_data = {
            'overall_completion_rate': 85,
            'completion_trend': '有所提高',
            'best_habit': {
                'name': '每天阅读20分钟',
                'category': '学习类',
                'difficulty': 3
            },
            'concern_habit': {
                'name': '独立完成家庭作业',
                'category': '学习类',
                'difficulty': 4
            },
            'habit_pattern_analysis': '习惯一致性: 75%, 趋势: 上升, 模式: 周末完成率较低'
        }
        
        # 调用被测函数
        prompt = AIPromptTemplate.generate_enhanced_prompt(child_data, statistics_data)
        
        # 验证结果
        self.assertIn('7岁，处于小学初期', prompt)
        self.assertIn('具有好奇心、喜欢探索、开始形成自我意识', prompt)
        self.assertIn('学习兴趣培养、社交能力提升、基本生活习惯', prompt)
        self.assertIn('总体完成率: 85%', prompt)
        self.assertIn('有所提高', prompt)
        self.assertIn('每天阅读20分钟', prompt)
        self.assertIn('独立完成家庭作业', prompt)
        self.assertIn('习惯一致性: 75%, 趋势: 上升, 模式: 周末完成率较低', prompt)
    
    def test_generate_enhanced_prompt_with_insufficient_data(self):
        """测试数据不完整时生成简化提示词"""
        # 准备测试数据 - 缺少一些关键数据
        child_data = {
            'id': 1,
            'name': '小明',
            'age': 7,
            'development_stage': '小学初期',
            'development_characteristics': ['具有好奇心', '开始形成自我意识']
        }
        
        statistics_data = {
            'overall_completion_rate': 85,
            # 缺少completion_trend
            # 缺少best_habit
            'concern_habit': {
                'name': '独立完成家庭作业',
                'category': '学习类',
                'difficulty': 4
            }
            # 缺少habit_pattern_analysis
        }
        
        # 调用被测函数
        prompt = AIPromptTemplate.generate_enhanced_prompt(child_data, statistics_data)
        
        # 验证生成的是简化版提示词
        self.assertIn('7岁，处于小学初期', prompt)
        self.assertIn('具有好奇心、开始形成自我意识', prompt)
        self.assertIn('总体完成率: 85%', prompt)
        self.assertIn('独立完成家庭作业', prompt)
        
        # 验证不包含专家模板中的特定内容
        self.assertNotIn('本阶段关注重点', prompt)
        self.assertNotIn('表现最佳的习惯', prompt)
        self.assertNotIn('习惯执行模式分析', prompt)
    
    def test_generate_enhanced_prompt_with_empty_data(self):
        """测试数据为空时生成应急提示词"""
        # 调用被测函数 - 传入空数据
        prompt = AIPromptTemplate.generate_enhanced_prompt({}, {})
        
        # 验证生成的是应急版提示词
        self.assertIn('孩子年龄: 7岁', prompt)  # 默认7岁
        self.assertIn('习惯类型: 基础习惯', prompt)
        self.assertIn('请提供3条通用建议', prompt)
    
    def test_generate_enhanced_prompt_with_list_formatting(self):
        """测试列表格式化"""
        # 准备测试数据 - 使用列表类型
        child_data = {
            'age': 9,
            'development_stage': '小学中期',
            'development_characteristics': ['注意力增强', '逻辑思维发展'],
            'development_focus': ['学习习惯', '组织能力']
        }
        
        statistics_data = {
            'overall_completion_rate': 75,
            'completion_trend': '稳定',
            'best_habit': {'name': '整理书包', 'category': '生活自理', 'difficulty': 2},
            'concern_habit': {'name': '按时睡觉', 'category': '生活规律', 'difficulty': 3},
            'habit_pattern_analysis': '无明显模式'
        }
        
        # 调用被测函数
        prompt = AIPromptTemplate.generate_enhanced_prompt(child_data, statistics_data)
        
        # 验证列表被正确格式化
        self.assertIn('注意力增强、逻辑思维发展', prompt)
        self.assertIn('学习习惯、组织能力', prompt)
    
    def test_generate_enhanced_prompt_with_missing_child_data(self):
        """测试缺少孩子数据时的表现"""
        # 准备测试数据 - 只有统计数据，没有孩子数据
        statistics_data = {
            'overall_completion_rate': 80,
            'completion_trend': '上升',
            'best_habit': {'name': '刷牙', 'category': '卫生习惯', 'difficulty': 1},
            'concern_habit': {'name': '早起', 'category': '生活规律', 'difficulty': 3},
            'habit_pattern_analysis': '早晨完成率低'
        }
        
        # 调用被测函数
        prompt = AIPromptTemplate.generate_enhanced_prompt(None, statistics_data)
        
        # 验证生成的是应急版提示词
        self.assertIn('孩子年龄: 7岁', prompt)  # 默认7岁
    
    def test_has_sufficient_data_method(self):
        """测试_has_sufficient_data方法"""
        # 完整数据
        complete_data = {
            'overall_completion_rate': 85,
            'completion_trend': '有所提高',
            'best_habit': {'name': '阅读', 'category': '学习类', 'difficulty': 2},
            'concern_habit': {'name': '写作业', 'category': '学习类', 'difficulty': 4},
            'habit_pattern_analysis': '分析结果'
        }
        
        # 不完整数据
        incomplete_data = {
            'overall_completion_rate': 85,
            'best_habit': {'name': '阅读', 'category': '学习类', 'difficulty': 2}
            # 缺少其他必要字段
        }
        
        # 调用被测方法
        self.assertTrue(AIPromptTemplate._has_sufficient_data(complete_data))
        self.assertFalse(AIPromptTemplate._has_sufficient_data(incomplete_data))


if __name__ == '__main__':
    unittest.main()

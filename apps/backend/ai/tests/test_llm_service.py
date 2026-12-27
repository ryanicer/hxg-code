"""
LLM服务接口的单元测试
"""
import unittest
from unittest.mock import patch, MagicMock

from ..llm_service import AIRecommendationService


class TestAIRecommendationService(unittest.TestCase):
    """测试AI建议服务"""
    
    @patch('ai.llm_service.get_llm_service')
    def test_init(self, mock_get_llm_service):
        """测试初始化"""
        # 设置模拟
        mock_llm_service = MagicMock()
        mock_get_llm_service.return_value = mock_llm_service
        
        # 创建服务实例
        service = AIRecommendationService()
        
        # 验证服务正确初始化
        self.assertEqual(service.llm_service, mock_llm_service)
        mock_get_llm_service.assert_called_once()
    
    @patch('ai.llm_service.get_llm_service')
    @patch('ai.llm_service.AIPromptTemplate.generate_enhanced_prompt')
    def test_generate_recommendations(self, mock_generate_prompt, mock_get_llm_service):
        """测试生成建议"""
        # 设置模拟
        mock_llm_service = MagicMock()
        mock_get_llm_service.return_value = mock_llm_service
        
        # 模拟LLM服务的响应
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message = MagicMock()
        mock_response.choices[0].message.content = """
        根据提供的信息，我为这位7岁孩子提供以下建议：
        
        1. 小学初期阶段的孩子正处于习惯养成的关键期，建议结合孩子的好奇心和探索欲，将学习习惯设计得更加游戏化和有趣味性。
        
        2. 对于"每天阅读20分钟"这一表现良好的习惯，建议逐步增加阅读的深度和广度，可以引导孩子开始做简单的阅读笔记，培养高阶思维能力。
        
        3. 针对"独立完成家庭作业"的困难，可能是因为任务复杂度与孩子当前自我管理能力不匹配，建议将大任务分解为小步骤，并利用积分奖励每完成一个步骤。
        """
        
        mock_llm_service.client.chat.completions.create.return_value = mock_response
        
        # 模拟提示词生成
        test_prompt = "测试提示词"
        mock_generate_prompt.return_value = test_prompt
        
        # 创建服务实例
        service = AIRecommendationService()
        
        # 调用被测方法
        child_data = {
            'id': 1,
            'name': '小明',
            'age': 7
        }
        statistics_data = {
            'overall_completion_rate': 85,
            'best_habit': {'name': '每天阅读20分钟'}
        }
        
        result = service.generate_recommendations(
            child_id=1,
            child_name='小明',
            child_age=7,
            statistics_data=statistics_data
        )
        
        # 验证结果
        self.assertIn('summary', result)
        self.assertIn('recommendations', result)
        self.assertEqual(len(result['recommendations']), 3)
        
        # 验证方法调用
        mock_generate_prompt.assert_called_once()
        mock_llm_service.client.chat.completions.create.assert_called_once()
    
    @patch('ai.llm_service.get_llm_service')
    @patch('ai.llm_service.logger')
    def test_generate_recommendations_with_error(self, mock_logger, mock_get_llm_service):
        """测试生成建议时发生错误"""
        # 设置模拟
        mock_llm_service = MagicMock()
        mock_get_llm_service.return_value = mock_llm_service
        
        # 模拟LLM服务抛出异常
        mock_llm_service.client.chat.completions.create.side_effect = Exception("API调用失败")
        
        # 创建服务实例
        service = AIRecommendationService()
        
        # 调用被测方法
        result = service.generate_recommendations(
            child_id=1,
            child_name='小明',
            child_age=7,
            statistics_data={}
        )
        
        # 验证返回降级建议
        self.assertIn('summary', result)
        self.assertIn('recommendations', result)
        self.assertTrue(len(result['recommendations']) > 0)
        
        # 验证日志记录 - 期望被调用两次
        self.assertEqual(mock_logger.error.call_count, 2)
    
    @patch('ai.llm_service.get_llm_service')
    def test_format_recommendations(self, mock_get_llm_service):
        """测试格式化建议"""
        # 设置模拟
        mock_llm_service = MagicMock()
        mock_get_llm_service.return_value = mock_llm_service
        
        # 创建服务实例
        service = AIRecommendationService()
        
        # 准备测试数据
        raw_text = """这是一个摘要段落。
        
        1. 第一条建议内容。
        
        2. 第二条建议包含更多细节和解释。
        
        3. 第三条是关于某个特定问题的建议。
        
        • 这是一个附加要点。
        """
        
        # 调用被测方法
        result = service._format_recommendations(raw_text)
        
        # 验证结果
        self.assertEqual(result['summary'], '这是一个摘要段落。')
        self.assertEqual(len(result['recommendations']), 4)
        self.assertEqual(result['recommendations'][0]['content'], '第一条建议内容。')
        self.assertEqual(result['recommendations'][1]['content'], '第二条建议包含更多细节和解释。')
        self.assertEqual(result['recommendations'][2]['content'], '第三条是关于某个特定问题的建议。')
        self.assertEqual(result['recommendations'][3]['content'], '这是一个附加要点。')
    
    @patch('ai.llm_service.get_llm_service')
    def test_generate_fallback_recommendations(self, mock_get_llm_service):
        """测试生成降级建议"""
        # 设置模拟
        mock_llm_service = MagicMock()
        mock_get_llm_service.return_value = mock_llm_service
        
        # 创建服务实例
        service = AIRecommendationService()
        
        # 不同年龄段的测试
        age_groups = [4, 8, 14]
        
        for age in age_groups:
            # 调用被测方法
            result = service._generate_fallback_recommendations(age)
            
            # 验证结果
            self.assertIn('summary', result)
            self.assertIn('recommendations', result)
            self.assertEqual(len(result['recommendations']), 3)
            
            # 验证每条建议都有id和content
            for rec in result['recommendations']:
                self.assertIn('id', rec)
                self.assertIn('content', rec)


if __name__ == '__main__':
    unittest.main()

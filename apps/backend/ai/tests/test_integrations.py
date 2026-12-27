"""
AI集成模块的单元测试
"""
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime

from django.utils import timezone

from ..integrations import add_ai_recommendations_to_report, generate_weekly_report_with_ai_recommendations


class TestIntegrations(unittest.TestCase):
    """测试AI集成模块"""
    
    @patch('ai.integrations.apps')
    @patch('ai.integrations.RecommendationService')
    def test_add_ai_recommendations_to_report(self, mock_rec_service_class, mock_apps):
        """测试向报告添加AI建议"""
        # 模拟报告模型
        mock_report_model = MagicMock()
        mock_apps.get_model.return_value = mock_report_model
        
        # 模拟报告对象
        mock_report = MagicMock()
        mock_report.id = 123
        mock_report.child_id = 456
        
        # 模拟查询结果
        mock_report_model.objects.filter.return_value.first.return_value = mock_report
        
        # 模拟建议服务
        mock_rec_service = MagicMock()
        mock_rec_service_class.return_value = mock_rec_service
        
        # 模拟生成建议的结果
        mock_recommendations = {
            'summary': '测试摘要',
            'recommendations': [
                {'id': 1, 'content': '建议1'},
                {'id': 2, 'content': '建议2'}
            ]
        }
        mock_rec_service.generate_weekly_report_recommendations.return_value = mock_recommendations
        
        # 调用被测函数
        result = add_ai_recommendations_to_report(123)
        
        # 验证结果
        self.assertTrue(result['success'])
        self.assertEqual(result['message'], '成功添加AI建议到报告')
        
        # 验证方法调用
        mock_apps.get_model.assert_called_with('reports', 'Report')
        mock_report_model.objects.filter.assert_called_with(id=123)
        mock_rec_service.generate_weekly_report_recommendations.assert_called_with(456)
        
        # 验证报告更新
        self.assertEqual(mock_report.ai_recommendations, mock_recommendations)
        mock_report.save.assert_called_once()
    
    @patch('ai.integrations.apps')
    def test_add_ai_recommendations_to_report_with_error(self, mock_apps):
        """测试向不存在的报告添加AI建议"""
        # 模拟报告模型
        mock_report_model = MagicMock()
        mock_apps.get_model.return_value = mock_report_model
        
        # 模拟查询结果为空
        mock_report_model.objects.filter.return_value.first.return_value = None
        
        # 调用被测函数
        result = add_ai_recommendations_to_report(999)
        
        # 验证结果
        self.assertFalse(result['success'])
        self.assertEqual(result['message'], '找不到指定报告')
    
    @patch('ai.integrations.apps')
    @patch('ai.integrations.add_ai_recommendations_to_report')
    def test_generate_weekly_report_with_ai_recommendations_existing_report(self, mock_add_rec, mock_apps):
        """测试为已存在的报告生成带AI建议的周报"""
        # 模拟Child和Report模型
        mock_child_model = MagicMock()
        mock_report_model = MagicMock()
        
        def get_model_side_effect(app, model):
            if app == 'users' and model == 'Child':
                return mock_child_model
            if app == 'reports' and model == 'Report':
                return mock_report_model
            return MagicMock()
        
        mock_apps.get_model.side_effect = get_model_side_effect
        
        # 模拟Child对象
        mock_child = MagicMock()
        mock_child.id = 456
        
        # 模拟已存在的Report对象
        mock_report = MagicMock()
        mock_report.id = 123
        
        # 模拟查询结果
        mock_child_model.objects.filter.return_value.first.return_value = mock_child
        mock_report_model.objects.filter.return_value.first.return_value = mock_report
        
        # 模拟添加建议的结果
        mock_add_rec.return_value = {'success': True, 'message': '成功添加AI建议到报告'}
        
        # 调用被测函数
        result = generate_weekly_report_with_ai_recommendations(456)
        
        # 验证结果
        self.assertTrue(result['success'])
        self.assertEqual(result['report_id'], 123)
        
        # 验证方法调用
        mock_child_model.objects.filter.assert_called_with(id=456)
        mock_report_model.objects.filter.assert_called_once()
        mock_add_rec.assert_called_with(123)
    
    @patch('ai.integrations.apps')
    @patch('ai.integrations.add_ai_recommendations_to_report')
    @patch('ai.integrations.generate_weekly_statistics')
    def test_generate_weekly_report_with_ai_recommendations_new_report(self, mock_gen_stats, mock_add_rec, mock_apps):
        """测试创建新报告并生成带AI建议的周报"""
        # 模拟Child和Report模型
        mock_child_model = MagicMock()
        mock_report_model = MagicMock()
        
        def get_model_side_effect(app, model):
            if app == 'users' and model == 'Child':
                return mock_child_model
            if app == 'reports' and model == 'Report':
                return mock_report_model
            return MagicMock()
        
        mock_apps.get_model.side_effect = get_model_side_effect
        
        # 模拟Child对象
        mock_child = MagicMock()
        mock_child.id = 456
        
        # 模拟查询结果 - 没有已存在的报告
        mock_child_model.objects.filter.return_value.first.return_value = mock_child
        mock_report_model.objects.filter.return_value.first.return_value = None
        
        # 模拟新创建的Report对象
        mock_new_report = MagicMock()
        mock_new_report.id = 789
        mock_report_model.objects.create.return_value = mock_new_report
        
        # 模拟生成统计数据
        mock_gen_stats.return_value = {'mock_stat': 'value'}
        
        # 模拟添加建议的结果
        mock_add_rec.return_value = {'success': True, 'message': '成功添加AI建议到报告'}
        
        # 调用被测函数
        result = generate_weekly_report_with_ai_recommendations(456)
        
        # 验证结果
        self.assertTrue(result['success'])
        self.assertEqual(result['report_id'], 789)
        
        # 验证方法调用
        mock_child_model.objects.filter.assert_called_with(id=456)
        mock_report_model.objects.filter.assert_called_once()
        mock_gen_stats.assert_called_with(456)
        mock_report_model.objects.create.assert_called_once()
        mock_add_rec.assert_called_with(789)
    
    @patch('ai.integrations.apps')
    def test_generate_weekly_report_with_ai_recommendations_invalid_child(self, mock_apps):
        """测试为不存在的孩子生成带AI建议的周报"""
        # 模拟Child模型
        mock_child_model = MagicMock()
        mock_apps.get_model.return_value = mock_child_model
        
        # 模拟查询结果为空
        mock_child_model.objects.filter.return_value.first.return_value = None
        
        # 调用被测函数
        result = generate_weekly_report_with_ai_recommendations(999)
        
        # 验证结果
        self.assertFalse(result['success'])
        self.assertEqual(result['message'], '找不到指定孩子')


if __name__ == '__main__':
    unittest.main()

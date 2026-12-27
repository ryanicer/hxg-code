"""
建议生成服务的单元测试
"""
import unittest
from unittest.mock import patch, MagicMock, PropertyMock
from datetime import datetime, timedelta

from django.utils import timezone

from ..recommendation_service import RecommendationService
from ..llm_service import AIRecommendationService

class TestRecommendationService(unittest.TestCase):
    """测试建议生成服务"""
    
    @patch('ai.recommendation_service.AIRecommendationService')
    def test_init(self, mock_ai_service_class):
        """测试初始化"""
        # 设置模拟
        mock_ai_service = MagicMock()
        mock_ai_service_class.return_value = mock_ai_service
        
        # 创建服务实例
        service = RecommendationService()
        
        # 验证服务正确初始化
        self.assertEqual(service.ai_recommendation_service, mock_ai_service)
    
    @patch('ai.recommendation_service.logger')
    @patch('ai.recommendation_service.AIRecommendationService')
    @patch('django.apps.apps.get_model')
    def test_generate_weekly_report_recommendations(self, mock_get_model, mock_ai_service_class, mock_logger):
        """测试生成周报建议"""
        # 设置模拟
        mock_ai_service = MagicMock()
        mock_ai_service_class.return_value = mock_ai_service
        
        # 模拟AI服务的响应
        mock_recommendations = {
            'summary': '测试摘要',
            'recommendations': [
                {'id': 1, 'content': '建议1'},
                {'id': 2, 'content': '建议2'}
            ]
        }
        mock_ai_service.generate_recommendations.return_value = mock_recommendations
        
        # 模拟Child对象
        mock_child = MagicMock()
        mock_child.id = 1
        mock_child.name = '小明'
        mock_child.birthday = datetime(2018, 3, 12)
        mock_child.gender = '男'
        
        # 模拟Django模型
        mock_child_model = MagicMock()
        mock_child_model.objects.filter.return_value.first.return_value = mock_child
        
        # 设置get_model返回值
        mock_get_model.return_value = mock_child_model
        
        # 创建服务实例
        service = RecommendationService()
        
        # 模拟_get_child_info方法
        with patch.object(service, '_get_child_info') as mock_get_child_info:
            # 设置_get_child_info的返回值
            mock_get_child_info.return_value = {
                'id': 1,
                'name': '小明',
                'age': 7,
                'gender': '男'
            }
            
            # 模拟_collect_habit_statistics方法
            with patch.object(service, '_collect_habit_statistics') as mock_collect_stats:
                # 设置_collect_habit_statistics的返回值
                mock_collect_stats.return_value = {
                    'overall_completion_rate': 80,
                    'completion_trend': '稳定',
                    'best_habit': {'name': '每天阅读20分钟'},
                    'concern_habit': {'name': '独立完成家庭作业'}
                }
                
                # 调用被测方法
                result = service.generate_weekly_report_recommendations(1)
                
                # 验证结果
                self.assertEqual(result, mock_recommendations)
                
                # 验证方法调用
                mock_get_child_info.assert_called_once_with(1)
                mock_collect_stats.assert_called_once_with(1)
                mock_ai_service.generate_recommendations.assert_called_once()
    
    @patch('ai.recommendation_service.logger')
    @patch('ai.recommendation_service.AIRecommendationService')
    def test_generate_weekly_report_recommendations_with_error(self, mock_ai_service_class, mock_logger):
        """测试生成周报建议时发生错误"""
        # 设置模拟
        mock_ai_service = MagicMock()
        mock_ai_service_class.return_value = mock_ai_service
        
        # 创建服务实例
        service = RecommendationService()
        
        # 模拟_get_child_info方法返回None
        with patch.object(service, '_get_child_info') as mock_get_child_info:
            mock_get_child_info.return_value = None
            
            # 调用被测方法
            result = service.generate_weekly_report_recommendations(1)
            
            # 验证结果
            self.assertIn('error', result)
            self.assertEqual(result['error'], '找不到指定的孩子信息')
            
            # 验证方法调用
            mock_get_child_info.assert_called_once_with(1)
            mock_logger.error.assert_called_once()
    
    @patch('django.apps.apps.get_model')
    def test_get_child_info(self, mock_get_model):
        """测试获取孩子信息"""
        # 模拟Child对象
        mock_child = MagicMock()
        mock_child.id = 1
        mock_child.name = '小明'
        # 设置生日为7年前
        mock_child.birthday = timezone.now().date() - timedelta(days=365 * 7 + 30)
        mock_child.gender = '男'
        
        # 模拟Django模型
        mock_child_model = MagicMock()
        mock_child_model.objects.filter.return_value.first.return_value = mock_child
        
        # 设置get_model返回值
        mock_get_model.return_value = mock_child_model
        
        # 创建服务实例
        service = RecommendationService()
        
        # 调用被测方法
        result = service._get_child_info(1)
        
        # 验证结果
        self.assertEqual(result['id'], 1)
        self.assertEqual(result['name'], '小明')
        self.assertEqual(result['age'], 7)
        self.assertEqual(result['gender'], '男')
        
        # 验证方法调用
        mock_get_model.assert_called_once_with('users', 'Child')
        mock_child_model.objects.filter.assert_called_once_with(id=1)
    
    @patch('django.apps.apps.get_model')
    @patch('ai.recommendation_service.HabitClassifier.classify_habit')
    @patch('ai.recommendation_service.CompletionPatternAnalyzer.analyze_completion_pattern')
    def test_collect_habit_statistics(self, mock_analyze_pattern, mock_classify_habit, mock_get_model):
        """测试收集习惯统计数据"""
        # 设置模拟静态方法的返回值
        mock_classify_habit.return_value = {
            'primary_category': '学习类',
            'difficulty': 3
        }
        
        mock_analyze_pattern.return_value = {
            'consistency': 0.75,
            'trend': '上升',
            'pattern_description': '工作日表现更好'
        }
        
        # 模拟习惯数据
        mock_habit1 = MagicMock()
        mock_habit1.id = 1
        mock_habit1.name = '每天阅读20分钟'
        mock_habit1.description = '培养阅读习惯'
        
        mock_habit2 = MagicMock()
        mock_habit2.id = 2
        mock_habit2.name = '独立完成家庭作业'
        mock_habit2.description = '培养自主学习能力'
        
        # 模拟习惯模型
        mock_habit_model = MagicMock()
        mock_habit_model.objects.filter.return_value.exists.return_value = True
        mock_habit_model.objects.filter.return_value.__iter__.return_value = [mock_habit1, mock_habit2]
        mock_habit_model.objects.filter.return_value.first.return_value = mock_habit1
        
        # 模拟完成记录模型
        mock_completion_model = MagicMock()
        
        # 设置get_model返回值
        def get_model_side_effect(app, model):
            if app == 'habits' and model == 'Habit':
                return mock_habit_model
            elif app == 'habits' and model == 'HabitCompletion':
                return mock_completion_model
            return MagicMock()
        
        mock_get_model.side_effect = get_model_side_effect
        
        # 模拟完成记录的查询和计数
        mock_completions_query = MagicMock()
        mock_completion_model.objects.filter.return_value = mock_completions_query
        mock_completions_query.count.return_value = 10
        mock_completions_query.filter.return_value.count.return_value = 8
        
        # 设置完成记录对象
        mock_completion = MagicMock()
        mock_completion.completed = True
        mock_completion_model.objects.filter.return_value.first.return_value = mock_completion
        
        # 创建服务实例
        service = RecommendationService()
        
        # 调用被测方法
        result = service._collect_habit_statistics(1)
        
        # 验证结果包含所需的字段
        self.assertIn('overall_completion_rate', result)
        self.assertIn('completion_trend', result)
        self.assertIn('best_habit', result)
        self.assertIn('concern_habit', result)
        self.assertIn('habit_pattern_analysis', result)
        
        # 验证方法调用
        mock_get_model.assert_any_call('habits', 'Habit')
        mock_get_model.assert_any_call('habits', 'HabitCompletion')
        mock_classify_habit.assert_called()
    
    @patch('django.apps.apps.get_model')
    def test_collect_habit_statistics_no_habits(self, mock_get_model):
        """测试没有习惯时的统计数据"""
        # 模拟习惯模型
        mock_habit_model = MagicMock()
        mock_habit_model.objects.filter.return_value.exists.return_value = False
        
        # 模拟完成记录模型
        mock_completion_model = MagicMock()
        
        # 设置get_model返回值
        def get_model_side_effect(app, model):
            if app == 'habits' and model == 'Habit':
                return mock_habit_model
            elif app == 'habits' and model == 'HabitCompletion':
                return mock_completion_model
            return MagicMock()
        
        mock_get_model.side_effect = get_model_side_effect
        
        # 创建服务实例
        service = RecommendationService()
        
        # 调用被测方法
        result = service._collect_habit_statistics(1)
        
        # 验证结果
        self.assertEqual(result['overall_completion_rate'], 0)
        self.assertEqual(result['completion_trend'], '无数据')
        self.assertEqual(result['best_habit']['name'], '无')
        self.assertEqual(result['concern_habit']['name'], '无')
        self.assertIn('暂无足够数据', result['habit_pattern_analysis'])
        
        # 验证方法调用
        mock_get_model.assert_any_call('habits', 'Habit')
    
    def test_generate_monthly_report_recommendations(self):
        """测试生成月度报告推荐"""
        # 设置测试环境
        child_id = 1  # 假设的儿童ID
        
        # 模拟HabitClassifier.classify_habit方法
        with patch('ai.analyzers.habit_classifier.HabitClassifier.classify_habit') as mock_classify:
            mock_classify.return_value = {
                'primary_category': '学习习惯',
                'difficulty': 3
            }
            
            # 模拟数据库查询
            with patch('django.apps.apps.get_model') as mock_get_model:
                # 设置模拟的Child模型
                mock_child = MagicMock()
                mock_child.id = 1
                mock_child.name = '测试儿童'
                mock_child.nickname = '小测试'
                mock_child.birthday = timezone.now().date() - timedelta(days=365*7)
                mock_child.gender = 'male'
                
                # 设置模拟的Habit模型
                mock_habit = MagicMock()
                mock_habit.id = 1
                mock_habit.name = '按时完成作业'
                mock_habit.description = '每天按时完成学校作业'
                mock_habit.is_deleted = False
                
                # 设置模拟的HabitCompletion模型
                mock_completion = MagicMock()
                mock_completion.completed = True
                
                # 设置模拟的Child.objects.filter方法
                mock_child_qs = MagicMock()
                mock_child_qs.first.return_value = mock_child
                
                # 设置模拟的Habit.objects.filter方法
                mock_habit_qs = MagicMock()
                mock_habit_qs.first.return_value = mock_habit
                mock_habit_qs.exists.return_value = True
                mock_habit_qs.__iter__.return_value = [mock_habit]
                
                # 设置模拟的HabitCompletion.objects.filter方法
                mock_completion_qs = MagicMock()
                mock_completion_qs.count.return_value = 20
                mock_completion_qs.filter.return_value.count.return_value = 15
                
                def get_model_side_effect(app_label, model_name):
                    if app_label == 'users' and model_name == 'Child':
                        mock_model = MagicMock()
                        mock_model.objects.filter.return_value = mock_child_qs
                        return mock_model
                    elif app_label == 'habits' and model_name == 'Habit':
                        mock_model = MagicMock()
                        mock_model.objects.filter.return_value = mock_habit_qs
                        return mock_model
                    elif app_label == 'habits' and model_name == 'HabitCompletion':
                        mock_model = MagicMock()
                        mock_model.objects.filter.return_value = mock_completion_qs
                        return mock_model
                    return MagicMock()
                
                mock_get_model.side_effect = get_model_side_effect
                
                # 模拟CompletionPatternAnalyzer.analyze_completion_pattern方法
                with patch('ai.analyzers.completion_analyzer.CompletionPatternAnalyzer.analyze_completion_pattern') as mock_analyze:
                    mock_analyze.return_value = {
                        'consistency': 0.85,
                        'trend': '稳步提升',
                        'pattern_description': '工作日完成率高，周末完成率低'
                    }
                    
                    # 模拟AIRecommendationService.generate_recommendations方法
                    with patch.object(AIRecommendationService, 'generate_recommendations') as mock_generate:
                        mock_generate.return_value = {
                            'recommendations': [
                                '继续保持学习习惯的高完成率',
                                '在周末可以适当增加提醒和奖励机制'
                            ]
                        }
                        
                        # 创建要测试的服务实例
                        service = RecommendationService()
                        
                        # 调用要测试的方法
                        result = service.generate_monthly_report_recommendations(child_id)
                        
                        # 验证结果
                        self.assertIn('recommendations', result)
                        self.assertEqual(len(result['recommendations']), 2)
                        self.assertIn('继续保持学习习惯的高完成率', result['recommendations'])

if __name__ == '__main__':
    unittest.main()

import unittest
from unittest.mock import patch, MagicMock
import json
import os
from openai import OpenAIError
from ..ark_service import ArkService, ArkServiceError

class TestArkService(unittest.TestCase):
    def setUp(self):
        """测试前初始化"""
        self.env_patcher = patch.dict(os.environ, {
            'ARK_BASE_URL': 'https://ark.cn-beijing.volces.com/api/v3',
            'ARK_API_KEY': 'test-key',
            'ARK_LLM_MODEL': 'test-model'
        })
        self.env_patcher.start()
        self.service = ArkService()
        
    def tearDown(self):
        """测试后清理"""
        self.env_patcher.stop()
        
    def test_init_success(self):
        """测试成功初始化"""
        self.assertIsNotNone(self.service.client)
        self.assertEqual(self.service.model, 'test-model')
        
    def test_init_missing_config(self):
        """测试缺少配置项时的错误处理"""
        self.env_patcher.stop()  # 停止当前的环境变量patch
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ArkServiceError) as context:
                ArkService()
            self.assertIn("缺少必要的配置项", str(context.exception))
        self.env_patcher.start()  # 恢复环境变量patch
        
    @patch('openai.OpenAI')
    def test_analyze_rule_points(self, mock_openai):
        """测试积分类规则解析"""
        # 创建模拟客户端
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        # 设置API响应
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(
                message=MagicMock(
                    content=json.dumps({
                        "category": "points",
                        "rule_type": "multiply",
                        "value": 2.0,
                        "unit": "分",
                        "operation": "积分翻倍",
                        "duration": 24
                    })
                )
            )
        ]
        mock_client.chat.completions.create.return_value = mock_response
        
        # 执行测试
        result = self.service.analyze_rule("完成任务可以获得双倍积分，持续一天")
        
        # 验证结果
        self.assertEqual(result["category"], "points")
        self.assertEqual(result["rule_type"], "multiply")
        self.assertEqual(result["value"], 2.0)
        self.assertEqual(result["duration"], 24)
        
        # 验证API调用
        mock_client.chat.completions.create.assert_called_once()
        call_args = mock_client.chat.completions.create.call_args[1]
        self.assertEqual(call_args["model"], "test-model")
        self.assertEqual(len(call_args["messages"]), 2)
        self.assertEqual(call_args["temperature"], 0.3)
        
    @patch('openai.OpenAI')
    def test_analyze_rule_reward(self, mock_openai):
        """测试奖励类规则解析"""
        # 创建模拟客户端
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        # 设置API响应
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(
                message=MagicMock(
                    content=json.dumps({
                        "category": "reward",
                        "rule_type": "game_time",
                        "value": 30,
                        "unit": "分钟",
                        "operation": "获得30分钟游戏时间",
                        "duration": 0
                    })
                )
            )
        ]
        mock_client.chat.completions.create.return_value = mock_response
        
        # 执行测试
        result = self.service.analyze_rule("完成任务可以玩30分钟游戏")
        
        # 验证结果
        self.assertEqual(result["category"], "reward")
        self.assertEqual(result["rule_type"], "game_time")
        self.assertEqual(result["value"], 30)
        self.assertEqual(result["unit"], "分钟")
        
    @patch('openai.OpenAI')
    def test_analyze_rule_invalid_json(self, mock_openai):
        """测试无效JSON响应处理"""
        # 创建模拟客户端
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        # 设置API响应
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content="这不是一个有效的JSON"))
        ]
        mock_client.chat.completions.create.return_value = mock_response
        
        # 验证异常抛出
        with self.assertRaises(ArkServiceError) as context:
            self.service.analyze_rule("测试规则")
        self.assertIn("不是有效的JSON格式", str(context.exception))
        
    @patch('openai.OpenAI')
    def test_analyze_rule_api_error(self, mock_openai):
        """测试API错误处理"""
        # 创建模拟客户端
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        # 设置API错误
        mock_client.chat.completions.create.side_effect = OpenAIError("认证失败")
        
        # 验证异常抛出
        with self.assertRaises(ArkServiceError) as context:
            self.service.analyze_rule("测试规则")
        self.assertIn("API调用失败", str(context.exception))
        
    @patch('openai.OpenAI')
    def test_analyze_rule_missing_fields(self, mock_openai):
        """测试返回数据缺少必要字段的处理"""
        # 创建模拟客户端
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        # 设置API响应（缺少必要字段）
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(
                message=MagicMock(
                    content=json.dumps({
                        "category": "points",
                        "value": 2.0
                    })
                )
            )
        ]
        mock_client.chat.completions.create.return_value = mock_response
        
        # 验证异常抛出
        with self.assertRaises(ArkServiceError) as context:
            self.service.analyze_rule("测试规则")
        self.assertIn("缺少必要字段", str(context.exception))
        
    def test_analyze_rule_empty_description(self):
        """测试空规则描述的处理"""
        with self.assertRaises(ValueError) as context:
            self.service.analyze_rule("")
        self.assertIn("规则描述不能为空", str(context.exception))

if __name__ == '__main__':
    unittest.main()

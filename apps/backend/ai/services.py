from datetime import datetime
from django.db import transaction
from django.db.models import Q
from django.conf import settings
from .models import (
    AiHabitRecognition, 
    AiRecognitionRecord, 
    AiRecognitionImage, 
    AiRuleDefinition, 
    AiRuleExecution
)
from habits.models import HabitRecord
from habits.services import HabitRecordService
import os
import requests
import json
from openai import OpenAI

class DeepSeekService:
    """DeepSeek API 服务"""
    
    def __init__(self):
        """初始化 OpenAI 客户端"""
        # 原有的 DeepSeek API
        self.api_key = os.getenv('DEEPSEEK_API_KEY', os.getenv('DEEPSEEK_LEGACY_API_KEY'))
        self.base_url = os.getenv('DEEPSEEK_BASE_URL', os.getenv('DEEPSEEK_LEGACY_BASE_URL'))
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
        
        # 潞晨云 DeepSeek API
        self.luchen_api_key = os.getenv('LUCHEN_DEEPSEEK_API_KEY')
        self.luchen_base_url = os.getenv('LUCHEN_DEEPSEEK_BASE_URL')
        
    def analyze_rule(self, description):
        """
        分析规则描述，返回结构化的规则定义
        
        Args:
            description (str): 规则的自然语言描述
            
        Returns:
            dict: 包含规则类型、值和操作的字典
        """
        try:
            # 构建系统提示词
            system_prompt = """
            你是一个规则解析助手，负责将自然语言描述的规则转换为结构化数据。
            规则分为两大类：
            
            1. 积分类规则（影响积分计算的规则）：
            - multiply - 积分倍数，如"双倍积分"、"积分乘以1.5倍"等
            - add - 增加积分，如"额外加5分"
            - subtract - 减少积分，如"扣5分"
            
            2. 奖励类规则（可兑换的实物或权益）：
            - game_time - 游戏时间奖励，如"30分钟游戏时间"
            - snack - 零食奖励，如"30元零食"
            - custom - 自定义奖励，需要家长确认
            
            判断规则类型的关键点：
            - 如果规则涉及到积分的计算（如倍数、加减积分），就是积分类规则
            - 如果规则涉及到实物奖励或特权，就是奖励类规则
            
            请严格按照以下JSON格式输出，不要添加任何其他内容：
            {
                "category": "积分类规则的输出 points，奖励类规则输出 reward",
                "rule_type": "规则类型（multiply/add/subtract 或 game_time/snack/custom）",
                "value": 具体数值（整数或小数）,
                "unit": "数值单位（分/元/分钟）",
                "operation": "操作描述",
                "duration": 持续时间（小时，如果没有则为0）
            }
            
            示例输出1（积分类）：
            {
                "category": "points",
                "rule_type": "multiply",
                "value": 1.5,
                "unit": "分",
                "operation": "积分乘以1.5倍",
                "duration": 24
            }
            
            示例输出2（奖励类）：
            {
                "category": "reward",
                "rule_type": "game_time",
                "value": 30,
                "unit": "分钟",
                "operation": "30分钟游戏时间",
                "duration": 0
            }
            """
            
            # 构建用户提示词
            user_prompt = f"请解析以下规则描述并仅返回JSON格式数据：{description}"
            
            # 调用 DeepSeek API
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # 解析返回结果
            result = response.choices[0].message.content.strip()
            print(f"DeepSeek API 返回结果: {result}")
            
            # 尝试解析 JSON 字符串
            try:
                rule_data = json.loads(result)
                return rule_data
            except json.JSONDecodeError as e:
                print(f"JSON 解析错误: {str(e)}")
                raise ValueError("AI 返回的结果不是有效的 JSON 格式")
            
        except Exception as e:
            print(f"调用 DeepSeek API 失败: {str(e)}")
            raise

    def analyze_rule_with_luchen(self, description):
        """
        使用潞晨云的 DeepSeek 模型分析规则描述
        
        Args:
            description (str): 规则的自然语言描述
            
        Returns:
            dict: 包含规则类型、值和操作的字典
        """
        if not description:
            raise ValueError("规则描述不能为空")
            
        if not self.luchen_api_key or not self.luchen_base_url:
            raise ValueError("潞晨云 API 配置不完整: 请设置 LUCHEN_DEEPSEEK_API_KEY 与 LUCHEN_DEEPSEEK_BASE_URL")
            
        try:
            # 先尝试本地规则解析
            rule_data = self._analyze_rule_locally(description)
            if rule_data:
                print(f"使用本地规则解析结果: {rule_data}")
                return rule_data
                
            # 如果本地解析失败，再尝试 API 调用
            # 构建系统提示词
            system_prompt = """
            你是一个规则解析助手，负责将自然语言描述的规则转换为结构化数据。
            规则分为两大类：
            
            1. 积分类规则（影响积分计算的规则）：
            - multiply - 积分倍数，如"双倍积分"、"积分乘以1.5倍"等
            - add - 增加积分，如"额外加5分"
            - subtract - 减少积分，如"扣5分"
            
            2. 奖励类规则（可兑换的实物或权益）：
            - game_time - 游戏时间奖励，如"30分钟游戏时间"
            - snack - 零食奖励，如"30元零食"
            - custom - 自定义奖励，需要家长确认
            
            判断规则类型的关键点：
            - 如果规则涉及到积分的计算（如倍数、加减积分），就是积分类规则
            - 如果规则涉及到实物奖励或特权，就是奖励类规则
            
            请严格按照以下JSON格式输出，不要添加任何其他内容：
            {
                "category": "积分类规则的输出 points，奖励类规则输出 reward",
                "rule_type": "规则类型（multiply/add/subtract 或 game_time/snack/custom）",
                "value": 具体数值（整数或小数）,
                "unit": "数值单位（分/元/分钟）",
                "operation": "操作描述",
                "duration": 持续时间（小时，如果没有则为0）
            }
            
            示例输出1（积分类）：
            {
                "category": "points",
                "rule_type": "multiply",
                "value": 1.5,
                "unit": "分",
                "operation": "积分乘以1.5倍",
                "duration": 24
            }
            
            示例输出2（奖励类）：
            {
                "category": "reward",
                "rule_type": "game_time",
                "value": 30,
                "unit": "分钟",
                "operation": "30分钟游戏时间",
                "duration": 0
            }
            """
            
            # 构建用户提示词
            user_prompt = f"请解析以下规则描述并仅返回JSON格式数据：{description}"
            
            # 使用 requests 直接调用 API
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self.luchen_api_key}'
            }
            
            payload = {
                "model": "deepseek_r1",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "max_tokens": 500,
                "stream": False
            }
            
            print(f"请求体: {payload}")
            
            response = requests.post(
                self.luchen_base_url,
                headers=headers,
                json=payload,
                timeout=30  # 设置超时时间
            )
            
            print(f"响应状态码: {response.status_code}")
            print(f"响应内容: {response.text}")
            
            # 如果是余额不足错误，尝试使用原有的 DeepSeek API
            if response.status_code == 402:
                print("潞晨云 API 余额不足，尝试使用原有的 DeepSeek API")
                return self.analyze_rule(description)
            
            if response.status_code != 200:
                error_msg = f"API 调用失败: {response.status_code}"
                try:
                    error_msg += f" - {response.json()}"
                except:
                    error_msg += f" - {response.text}"
                raise ValueError(error_msg)
            
            result = response.json()
            if not result.get('choices') or not result['choices'][0].get('message') or not result['choices'][0]['message'].get('content'):
                raise ValueError(f"API 返回的响应格式不正确: {result}")
            
            # 解析 JSON 响应
            content = result['choices'][0]['message']['content']
            print(f"API 返回的内容: {content}")
            
            rule_data = json.loads(content)
            print(f"解析后的规则数据: {rule_data}")
            
            return rule_data
            
        except json.JSONDecodeError as e:
            print(f"JSON 解析错误: {str(e)}")
            raise ValueError(f"API 返回的结果不是有效的 JSON 格式: {str(e)}")
        except requests.RequestException as e:
            print(f"HTTP 请求错误: {str(e)}")
            raise ValueError(f"API 请求失败: {str(e)}")
        except Exception as e:
            print(f"调用潞晨云 DeepSeek API 失败: {str(e)}")
            # 如果 API 调用失败，使用本地规则解析
            rule_data = self._analyze_rule_locally(description)
            if rule_data:
                print(f"API 调用失败，使用本地规则解析结果: {rule_data}")
                return rule_data
            raise
            
    def _analyze_rule_locally(self, description):
        """
        本地规则解析逻辑
        
        Args:
            description (str): 规则的自然语言描述
            
        Returns:
            dict: 包含规则类型、值和操作的字典，如果无法解析则返回 None
        """
        import re
        
        # 匹配乘以/乘/倍数等表达式
        multiply_pattern = r'(?:乘以|乘|×|x|\*)\s*(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*倍'
        multiply_match = re.search(multiply_pattern, description, re.IGNORECASE)
        
        # 匹配持续时间
        duration_pattern = r'持续\s*(\d+)\s*(?:天|日|小时|时)'
        duration_match = re.search(duration_pattern, description)
        
        # 匹配加减分
        add_pattern = r'(?:加|增加|奖励)\s*(\d+(?:\.\d+)?)\s*分'
        subtract_pattern = r'(?:减|扣除|扣)\s*(\d+(?:\.\d+)?)\s*分'
        add_match = re.search(add_pattern, description)
        subtract_match = re.search(subtract_pattern, description)
        
        # 匹配游戏时间
        game_time_pattern = r'(\d+)\s*分钟.*(?:游戏|玩游戏)'
        game_time_match = re.search(game_time_pattern, description)
        
        # 匹配零食
        snack_pattern = r'(\d+)\s*元.*(?:零食|小吃|食品)'
        snack_match = re.search(snack_pattern, description)
        
        duration_hours = 0
        if duration_match:
            days = int(duration_match.group(1))
            duration_hours = days * 24
        
        # 根据匹配结果返回规则
        if multiply_match:
            value = float(multiply_match.group(1) or multiply_match.group(2))
            return {
                "category": "points",
                "rule_type": "multiply",
                "value": value,
                "unit": "分",
                "operation": f"积分乘以{value}倍",
                "duration": duration_hours
            }
        elif add_match:
            value = float(add_match.group(1))
            return {
                "category": "points",
                "rule_type": "add",
                "value": value,
                "unit": "分",
                "operation": f"增加{value}分",
                "duration": duration_hours
            }
        elif subtract_match:
            value = float(subtract_match.group(1))
            return {
                "category": "points",
                "rule_type": "subtract",
                "value": value,
                "unit": "分",
                "operation": f"扣除{value}分",
                "duration": duration_hours
            }
        elif game_time_match:
            value = int(game_time_match.group(1))
            return {
                "category": "reward",
                "rule_type": "game_time",
                "value": value,
                "unit": "分钟",
                "operation": f"{value}分钟游戏时间",
                "duration": duration_hours
            }
        elif snack_match:
            value = int(snack_match.group(1))
            return {
                "category": "reward",
                "rule_type": "snack",
                "value": value,
                "unit": "元",
                "operation": f"{value}元零食",
                "duration": duration_hours
            }
        
        # 如果没有匹配到任何规则，返回 None
        return None

class AiRecognitionService:
    """AI识别服务"""
    
    @staticmethod
    def create_recognition_record(recognition_config, habit_record, result, confidence, details=None):
        """
        创建识别记录
        """
        with transaction.atomic():
            # 创建识别记录
            record = AiRecognitionRecord.objects.create(
                recognition=recognition_config,
                habit_record=habit_record,
                result=result,
                confidence=confidence,
                details=details,
                recognition_time=datetime.now()
            )
            
            # 如果识别成功，更新习惯记录状态
            if result and confidence >= 0.7:  # 可配置的置信度阈值
                HabitRecordService.update_record_status(
                    habit_record.id,
                    'completed',
                    confidence
                )
                
            return record
            
    @staticmethod
    def add_recognition_images(record_id, image_urls):
        """
        为识别记录添加图片
        """
        record = AiRecognitionRecord.objects.get(id=record_id)
        images = []
        
        for url in image_urls:
            image = AiRecognitionImage.objects.create(
                recognition_record=record,
                image_url=url
            )
            images.append(image)
            
        return images
        
    @staticmethod
    def get_recognition_config(habit_id):
        """
        获取习惯的识别配置
        """
        return AiHabitRecognition.objects.filter(
            habit_id=habit_id,
            status=1  # 启用状态
        ).first()

class AiRuleService:
    """AI规则服务"""
    
    def __init__(self):
        """初始化服务"""
        # 2024-02-09: 从DeepSeek切换到火山引擎，通过LLM_PROVIDER环境变量控制
        # self.deepseek_service = DeepSeekService()
        self.llm_service = get_llm_service()
        
    def get_active_rules(self, habit_id):
        """
        获取习惯的有效规则
        """
        return AiRuleDefinition.objects.filter(
            habit_id=habit_id,
            status=1  # 启用状态
        )
        
    def execute_rules(self, recognition_record):
        """
        执行规则并计算积分
        """
        rules = AiRuleService.get_active_rules(
            recognition_record.recognition.habit_id
        )
        
        base_points = recognition_record.recognition.habit.points
        final_points = base_points
        
        executions = []
        for rule in rules:
            calculation = []
            
            # 根据规则类型计算积分
            if rule.rule_type == 'time_bonus':
                # 时间奖励：提前完成习惯
                if recognition_record.recognition_time.time() < recognition_record.habit_record.end_time:
                    bonus = base_points * (rule.value / 100)  # value为百分比
                    final_points += bonus
                    calculation.append(f"时间奖励: +{bonus}")
                    
            elif rule.rule_type == 'streak_bonus':
                # 连续完成奖励
                streak = HabitRecordService.get_completion_streak(
                    recognition_record.habit_record.habit_id
                )
                if streak >= rule.value:  # value为所需的连续天数
                    bonus = base_points * 0.5  # 50%奖励
                    final_points += bonus
                    calculation.append(f"连续{streak}天完成奖励: +{bonus}")
                    
            elif rule.rule_type == 'quality_bonus':
                # 质量奖励：基于AI识别的置信度
                if recognition_record.confidence >= rule.value:  # value为所需的置信度
                    bonus = base_points * 0.3  # 30%奖励
                    final_points += bonus
                    calculation.append(f"质量奖励: +{bonus}")
                    
            # 创建规则执行记录
            execution = AiRuleExecution.objects.create(
                recognition_record=recognition_record,
                rule=rule,
                base_points=base_points,
                final_points=final_points,
                calculation='\n'.join(calculation),
                execution_time=datetime.now()
            )
            executions.append(execution)
            
        return executions

    def analyze_description(self, description, source='coupon'):
        """
        分析规则描述
        
        Args:
            description (str): 规则描述
            source (str): 规则来源，如 'coupon' 或 'habit'
            
        Returns:
            dict: 解析后的规则定义
        """
        try:
            # 调用LLM服务分析规则
            return self.llm_service.analyze_rule(description)
        except Exception as e:
            print(f"分析规则描述失败: {str(e)}")
            raise

class AiService:
    """AI服务整合"""
    
    @staticmethod
    def process_habit_recognition(habit_record_id, image_urls=None):
        """
        处理习惯识别
        1. 获取识别配置
        2. 进行AI识别
        3. 创建识别记录
        4. 执行规则计算积分
        """
        habit_record = HabitRecord.objects.get(id=habit_record_id)
        
        # 获取识别配置
        recognition_config = AiRecognitionService.get_recognition_config(
            habit_record.habit_id
        )
        if not recognition_config:
            raise ValueError("未找到有效的识别配置")
            
        # TODO: 调用实际的AI服务进行识别
        # 这里模拟AI识别结果
        result = True
        confidence = 0.85
        details = "模拟的AI识别结果"
        
        # 创建识别记录
        record = AiRecognitionService.create_recognition_record(
            recognition_config,
            habit_record,
            result,
            confidence,
            details
        )
        
        # 添加识别图片
        if image_urls:
            AiRecognitionService.add_recognition_images(record.id, image_urls)
            
        # 执行规则
        executions = AiRuleService.execute_rules(record)
        
        return {
            'recognition_record': record,
            'rule_executions': executions
        }
        
    @staticmethod
    def get_recognition_history(habit_id, start_date=None, end_date=None):
        """
        获取习惯的识别历史
        """
        query = Q(recognition__habit_id=habit_id)
        
        if start_date:
            query &= Q(recognition_time__date__gte=start_date)
        if end_date:
            query &= Q(recognition_time__date__lte=end_date)
            
        return AiRecognitionRecord.objects.filter(query).order_by('-recognition_time')

def get_llm_service():
    """
    根据配置获取LLM服务实例
    
    Returns:
        DeepSeekService 或 ArkService: LLM服务实例
    """
    from .ark_service import ArkService
    
    # 从环境变量获取LLM提供商配置
    llm_provider = os.environ.get('LLM_PROVIDER', 'volcengine').lower()
    
    if llm_provider == 'volcengine':
        return ArkService()
    else:
        return DeepSeekService()

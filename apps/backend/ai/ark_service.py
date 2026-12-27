from openai import OpenAI, OpenAIError
import os
import json

class ArkServiceError(Exception):
    """火山引擎服务错误"""
    pass

class ArkService:
    """火山引擎 API 服务"""
    
    def __init__(self):
        """初始化 OpenAI 客户端"""
        self.api_key = os.environ.get('ARK_API_KEY')
        self.base_url = os.environ.get('ARK_BASE_URL')
        self.model = os.environ.get('ARK_LLM_MODEL')
        
        if not all([self.api_key, self.base_url, self.model]):
            raise ArkServiceError("缺少必要的配置项：ARK_API_KEY, ARK_BASE_URL, ARK_LLM_MODEL")
            
        self.client = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key
        )
        
    def analyze_rule(self, description):
        """
        分析规则描述，返回结构化的规则定义
        
        Args:
            description (str): 规则的自然语言描述
            
        Returns:
            dict: 包含规则类型、值和操作的字典
            
        Raises:
            ValueError: 当输入参数无效时
            ArkServiceError: 当API调用失败或返回结果无效时
        """
        if not description:
            raise ValueError("规则描述不能为空")
            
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
        
        持续时间处理规则：
        - duration 字段必须以小时为单位
        - 如果描述中提到"X天"，需要将其转换为小时（1天=24小时）
        - 如果描述中提到"X周"，需要将其转换为小时（1周=7天=168小时）
        - 例如："持续2天" 应该设置 duration=48
        - 例如："持续1周" 应该设置 duration=168
        
        请严格按照以下JSON格式输出，不要添加任何其他内容：
        {
            "category": "积分类规则的输出 points，奖励类规则输出 reward",
            "rule_type": "规则类型（multiply/add/subtract 或 game_time/snack/custom）",
            "value": 具体数值（整数或小数）,
            "unit": "数值单位（分/元/分钟）",
            "operation": "操作描述",
            "duration": 持续时间（小时，如果没有则为0）
        }
        """
        
        # 构建用户提示词
        user_prompt = f"请解析以下规则描述并仅返回JSON格式数据：{description}"
        
        try:
            # 调用火山引擎 API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,  # 降低随机性
                max_tokens=500    # 限制输出长度
            )
            
            # 解析返回结果
            result = response.choices[0].message.content.strip()
            print(f"火山引擎 API 返回结果: {result}")
            
        except OpenAIError as e:
            print(f"火山引擎 API 调用失败: {str(e)}")
            raise ArkServiceError(f"API调用失败: {str(e)}")
            
        # 尝试解析 JSON 字符串
        try:
            rule_data = json.loads(result)
        except json.JSONDecodeError as e:
            print(f"JSON 解析错误: {str(e)}")
            raise ArkServiceError("不是有效的JSON格式")
            
        # 验证返回的数据结构
        required_fields = ["category", "rule_type", "value", "unit", "operation", "duration"]
        missing_fields = [field for field in required_fields if field not in rule_data]
        if missing_fields:
            error_msg = f"缺少必要字段: {', '.join(missing_fields)}"
            print(error_msg)
            raise ArkServiceError(error_msg)
            
        return rule_data

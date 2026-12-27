from openai import OpenAI, OpenAIError
import os
import json
import logging

logger = logging.getLogger(__name__)

class HabitAdviceServiceError(Exception):
    """习惯建议服务错误"""
    pass

class HabitAdviceService:
    """习惯建议生成服务"""
    
    def __init__(self):
        """初始化 OpenAI 客户端"""
        self.api_key = os.environ.get('ARK_API_KEY')
        self.base_url = os.environ.get('ARK_BASE_URL')
        self.model = os.environ.get('ARK_LLM_MODEL')
        
        if not all([self.api_key, self.base_url, self.model]):
            raise HabitAdviceServiceError("缺少必要的配置项：ARK_API_KEY, ARK_BASE_URL, ARK_LLM_MODEL")
            
        self.client = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key
        )
        
    def generate_habit_advice(self, child_name, stats_data, period_type):
        """
        生成习惯建议
        
        Args:
            child_name (str): 儿童姓名
            stats_data (dict): 统计数据，包含以下字段：
                - overall_completion_rate: 总体完成率
                - change_rate: 变化率
                - best_habit: 最佳习惯信息 (dict 或 None)
                - concern_habit: 需关注习惯信息 (dict 或 None)
                - breakthrough_habit: 突破习惯信息 (dict 或 None)
                - habits_data: 所有习惯的详细数据
            period_type (str): 周期类型 ('weekly' 或 'monthly')
            
        Returns:
            list: 包含建议的列表，每个建议是一个字典，包含 type 和 content 字段
            
        Raises:
            ValueError: 当输入参数无效时
            HabitAdviceServiceError: 当API调用失败或返回结果无效时
        """
        if not child_name:
            raise ValueError("儿童姓名不能为空")
            
        if not stats_data:
            raise ValueError("统计数据不能为空")
            
        # 构建系统提示词
        system_prompt = """
        你是一个儿童习惯养成顾问，负责根据儿童的习惯完成情况生成个性化的建议。
        
        请根据提供的统计数据，为家长生成关于如何帮助孩子培养良好习惯的建议。建议应该：
        1. 针对性强，基于具体的数据和情况
        2. 实用可行，提供具体的方法和步骤
        3. 积极鼓励，强调进步和潜力
        4. 语言亲切，易于理解
        
        建议类型包括：
        - overall: 总体评价和建议
        - change: 针对变化趋势的建议
        - best_habit: 针对表现最佳习惯的建议
        - concern_habit: 针对需要关注习惯的建议
        - breakthrough_habit: 针对有突破的习惯的建议
        - general: 通用建议
        
        请严格按照以下JSON格式输出，不要添加任何其他内容：
        [
            {
                "type": "建议类型",
                "content": "建议内容"
            },
            ...
        ]
        
        每种类型的建议最多生成一条，总共不超过6条建议。
        """
        
        # 准备统计数据
        period_name = "本周" if period_type == "weekly" else "本月"
        
        # 提取习惯数据
        best_habit_info = ""
        if stats_data.get('best_habit'):
            habit = stats_data['best_habit']
            best_habit_info = f"最佳习惯：{habit.get('name', '')}，完成率：{habit.get('completion_rate', 0):.1f}%"
            
        concern_habit_info = ""
        if stats_data.get('concern_habit'):
            habit = stats_data['concern_habit']
            concern_habit_info = f"需关注习惯：{habit.get('name', '')}，完成率：{habit.get('completion_rate', 0):.1f}%"
            
        breakthrough_habit_info = ""
        if stats_data.get('breakthrough_habit'):
            habit = stats_data['breakthrough_habit']
            breakthrough_habit_info = f"突破习惯：{habit.get('name', '')}，提升：{habit.get('improvement', 0):.1f}%"
        
        # 构建用户提示词
        user_prompt = f"""
        儿童姓名：{child_name}
        周期：{period_name}
        总体完成率：{stats_data.get('overall_completion_rate', 0):.1f}%
        相比上一周期变化：{stats_data.get('change_rate', 0):.1f}%
        {best_habit_info}
        {concern_habit_info}
        {breakthrough_habit_info}
        
        请根据以上数据，生成针对性的习惯养成建议。
        """
        
        logger.info(f"发送到LLM的提示词: {user_prompt}")
        
        try:
            # 调用火山引擎 API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,  # 适当提高创造性
                max_tokens=800    # 允许更长的输出
            )
            
            # 解析返回结果
            result = response.choices[0].message.content.strip()
            logger.info(f"LLM原始返回结果: {result}")
            
            # 尝试解析 JSON 字符串
            try:
                # 清理可能的非JSON内容
                result = result.strip()
                if result.startswith('```json'):
                    result = result[7:]
                if result.endswith('```'):
                    result = result[:-3]
                result = result.strip()
                
                logger.info(f"清理后的JSON字符串: {result}")
                advice_data = json.loads(result)
                logger.info(f"成功解析JSON数据: {json.dumps(advice_data, ensure_ascii=False)}")
                
                # 验证返回的数据结构
                if not isinstance(advice_data, list):
                    error_msg = "返回数据不是列表格式"
                    logger.error(error_msg)
                    raise HabitAdviceServiceError(error_msg)
                    
                # 验证每个建议项的格式
                for item in advice_data:
                    if not isinstance(item, dict) or 'type' not in item or 'content' not in item:
                        error_msg = "建议项格式不正确，缺少type或content字段"
                        logger.error(error_msg)
                        raise HabitAdviceServiceError(error_msg)
                        
                return advice_data
                
            except json.JSONDecodeError as e:
                logger.error(f"JSON 解析错误: {str(e)}")
                # 尝试使用模板建议作为备选
                return self._generate_fallback_advice(child_name, stats_data, period_type)
            
        except OpenAIError as e:
            logger.error(f"习惯建议生成失败: {str(e)}")
            raise HabitAdviceServiceError(f"API调用失败: {str(e)}")
    
    def _generate_fallback_advice(self, child_name, stats_data, period_type):
        """生成备选建议（当LLM返回结果无法解析时使用）"""
        logger.info("使用备选方案生成建议")
        
        recommendations = []
        
        # 根据总体完成率生成建议
        overall_completion_rate = stats_data.get('overall_completion_rate', 0)
        if overall_completion_rate >= 90:
            recommendations.append({
                'type': 'overall',
                'content': f'恭喜{child_name}！本周期的习惯养成表现非常优秀，继续保持这种良好的状态。'
            })
        elif overall_completion_rate >= 70:
            recommendations.append({
                'type': 'overall',
                'content': f'{child_name}在本周期的习惯养成中表现良好，继续努力可以达到更高的水平。'
            })
        elif overall_completion_rate >= 50:
            recommendations.append({
                'type': 'overall',
                'content': f'{child_name}在本周期的习惯养成中表现一般，建议家长多关注和鼓励，帮助提高完成率。'
            })
        else:
            recommendations.append({
                'type': 'overall',
                'content': f'{child_name}在本周期的习惯养成中需要更多关注，建议家长制定更合理的计划并提供更多的指导和支持。'
            })
        
        # 根据变化率生成建议
        change_rate = stats_data.get('change_rate', 0)
        if change_rate > 10:
            recommendations.append({
                'type': 'change',
                'content': f'相比上一周期，{child_name}的习惯完成率有显著提升，表明所采取的方法是有效的，请继续坚持。'
            })
        elif change_rate > 0:
            recommendations.append({
                'type': 'change',
                'content': f'相比上一周期，{child_name}的习惯完成率有小幅提升，继续保持这种进步的势头。'
            })
        elif change_rate == 0:
            recommendations.append({
                'type': 'change',
                'content': f'相比上一周期，{child_name}的习惯完成率保持稳定，建议尝试一些新的激励方法来促进进步。'
            })
        else:
            recommendations.append({
                'type': 'change',
                'content': f'相比上一周期，{child_name}的习惯完成率有所下降，建议家长找出原因并调整策略。'
            })
        
        # 针对最佳习惯的建议
        if stats_data.get('best_habit'):
            habit_name = stats_data['best_habit'].get('name', '')
            recommendations.append({
                'type': 'best_habit',
                'content': f'在"{habit_name}"这个习惯上，{child_name}表现最为出色，可以适当增加难度或拓展相关习惯。'
            })
        
        # 针对需关注习惯的建议
        if stats_data.get('concern_habit'):
            habit_name = stats_data['concern_habit'].get('name', '')
            recommendations.append({
                'type': 'concern_habit',
                'content': f'在"{habit_name}"这个习惯上，{child_name}的表现需要改进，建议家长提供更多的指导和支持。'
            })
        
        # 针对突破习惯的建议
        if stats_data.get('breakthrough_habit'):
            habit_name = stats_data['breakthrough_habit'].get('name', '')
            recommendations.append({
                'type': 'breakthrough_habit',
                'content': f'在"{habit_name}"这个习惯上，{child_name}取得了显著的进步，请给予充分的肯定和鼓励。'
            })
        
        return recommendations

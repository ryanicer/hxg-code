"""
提示词模板管理器
管理不同类型的提示词模板和根据分析结果生成优化的提示词
"""
from typing import Dict, Any
import json
import logging

logger = logging.getLogger(__name__)

class AIPromptTemplate:
    """AI提示词模板管理器"""
    
    # 专家建议提示词模板 - 完整版
    EXPERT_ADVICE_TEMPLATE = """作为一位富有经验的儿童心理发展专家，请分析以下孩子的习惯养成情况并给出温暖、实用的建议：

孩子信息：
- 年龄: {child_age}岁，处于{development_stage}
- 发展特点: {development_characteristics}
- 本阶段关注重点: {development_focus}

习惯执行情况：
- 总体完成率: {overall_completion_rate}%，与上期相比{completion_trend}
- 表现最佳的习惯: "{best_habit}"（{best_habit_category}类）
- 需要关注的习惯: "{concern_habit}"（{concern_habit_category}类）

请给出针对性的建议，注意以下要求：
1. 使用温暖、亲切的语言，避免生硬的专业术语
2. 不要使用markdown标记（如###、**等）
3. 建议应当连贯流畅，像跟家长聊天一样自然
4. 具体包含：
   - 对孩子当前习惯表现的简短肯定
   - 关于最佳习惯的一点建议（如何保持和深化）
   - 关于需要关注习惯的改进方法（简单易操作）
   - 1-2个利用积分和奖励卡券的具体激励方法

回答要简明温暖，总共不超过6句话，像一位有经验的育儿顾问在耐心交谈。"""

    # 简化版提示词模板 - 当数据不完整时使用
    SIMPLE_ADVICE_TEMPLATE = """作为一位有爱心的儿童成长顾问，请根据以下有限的信息给出温暖实用的建议：

孩子信息：
- 年龄: {child_age}岁，处于{development_stage}
- 发展特点: {development_characteristics}

习惯执行情况：
- 总体完成率: {overall_completion_rate}%
- 需要关注的习惯: "{concern_habit}"

请给出2-3条简洁温暖的建议，帮助家长更好地培养孩子的习惯。注意：
1. 使用亲切自然的语言，像朋友间的对话
2. 不要使用标记符号（如###、**等）
3. 内容连贯流畅，逻辑清晰
4. 至少提供一个具体的积分激励方法

整体语气要充满理解和支持，让家长感到被鼓励而非指责。"""

    # 应急提示词模板 - 当API不可用或分析数据极少时使用
    FALLBACK_TEMPLATE = """作为一位富有经验的儿童教育专家，请提供一些针对{child_age}岁孩子的习惯养成建议：

请给出3点简短温暖的建议，注意：
1. 使用亲切、鼓励的语言，避免生硬的专业术语
2. 不要使用任何标记符号（如###、**等）
3. 建议要具体可行，易于家长实施
4. 包含一个简单的积分奖励方法

整体语气要像一位经验丰富的幼儿园老师在与家长交流经验，自然流畅。"""

    @classmethod
    def generate_enhanced_prompt(cls, child_data: Dict, statistics_data: Dict) -> str:
        """生成增强的提示词模板"""
        
        prompt = f"""请分析{child_data['name']}（{child_data['age']}岁）的习惯养成情况。

统计数据：
{json.dumps(statistics_data, ensure_ascii=False, indent=2)}

请从以下几个方面进行分析并给出建议：

1. 总体评价：
- 基于皮亚杰认知发展理论，分析孩子当前的发展阶段特点
- 结合统计数据，评估习惯养成的整体情况
- 突出关键的成长点和潜在机会

2. 进步最大：
- 分析进步显著的习惯背后的心理学原理
- 总结成功经验，探讨可以迁移到其他习惯的方法
- 强调这些进步对认知和行为发展的积极影响

3. 需要关注：
- 从发展心理学角度解释需要关注的行为
- 结合年龄特点，分析可能的原因
- 提供基于行为心理学的具体改进策略

4. 行为模式发现：
- 分析习惯养成的规律和模式
- 探讨环境因素和内在动机的影响
- 提供基于模式的个性化建议

5. 下一步建议：
- 设定符合发展阶段的目标
- 运用支架式教学法设计渐进式的改进步骤
- 提供具体的强化策略和监督方法

请确保建议专业且实用，使用家长容易理解的语言。"""
        
        # 记录生成的提示词
        logger.info("生成提示词模板：")
        logger.info("孩子信息：\n%s", json.dumps(child_data, ensure_ascii=False, indent=2))
        logger.info("完整提示词：\n%s", prompt)
        
        return prompt

    @classmethod
    def _has_sufficient_data(cls, statistics_data: Dict) -> bool:
        """
        检查统计数据是否足够完整
        
        参数:
            statistics_data: 习惯统计数据
            
        返回:
            数据是否足够生成完整提示词
        """
        required_keys = [
            'overall_completion_rate', 'completion_trend', 
            'best_habit', 'concern_habit', 'habit_pattern_analysis'
        ]
        
        return all(key in statistics_data for key in required_keys)
    
    @classmethod
    def _generate_expert_prompt(cls, child_data: Dict, statistics_data: Dict) -> str:
        """
        生成专家级提示词
        
        参数:
            child_data: 孩子的基本信息
            statistics_data: 习惯统计数据
            
        返回:
            格式化后的专家提示词
        """
        # 提取数据并设置默认值
        child_age = child_data.get('age', 0)
        development_stage = child_data.get('development_stage', '未知阶段')
        development_characteristics = child_data.get('development_characteristics', ['正常发展'])
        development_focus = child_data.get('development_focus', ['全面发展'])
        
        # 统计数据
        overall_completion_rate = statistics_data.get('overall_completion_rate', 0)
        completion_trend = statistics_data.get('completion_trend', '保持稳定')
        
        # 最佳习惯
        best_habit = statistics_data.get('best_habit', {})
        best_habit_name = best_habit.get('name', '无')
        best_habit_category = best_habit.get('category', '未分类')
        
        # 需关注习惯
        concern_habit = statistics_data.get('concern_habit', {})
        concern_habit_name = concern_habit.get('name', '无')
        concern_habit_category = concern_habit.get('category', '未分类')
        
        # 格式化特征和焦点
        if isinstance(development_characteristics, list):
            development_characteristics = '、'.join(development_characteristics)
        
        if isinstance(development_focus, list):
            development_focus = '、'.join(development_focus)
        
        # 使用模板格式化
        return cls.EXPERT_ADVICE_TEMPLATE.format(
            child_age=child_age,
            development_stage=development_stage,
            development_characteristics=development_characteristics,
            development_focus=development_focus,
            overall_completion_rate=overall_completion_rate,
            completion_trend=completion_trend,
            best_habit=best_habit_name,
            best_habit_category=best_habit_category,
            concern_habit=concern_habit_name,
            concern_habit_category=concern_habit_category
        )
    
    @classmethod
    def _generate_simple_prompt(cls, child_data: Dict, statistics_data: Dict) -> str:
        """
        生成简化版提示词
        
        参数:
            child_data: 孩子的基本信息
            statistics_data: 习惯统计数据
            
        返回:
            格式化后的简化提示词
        """
        # 提取数据并设置默认值
        child_age = child_data.get('age', 0)
        development_stage = child_data.get('development_stage', '未知阶段')
        development_characteristics = child_data.get('development_characteristics', ['正常发展'])
        
        if isinstance(development_characteristics, list):
            development_characteristics = '、'.join(development_characteristics)
        
        # 统计数据
        overall_completion_rate = statistics_data.get('overall_completion_rate', 0)
        
        # 需关注习惯
        concern_habit = statistics_data.get('concern_habit', {})
        concern_habit_name = concern_habit.get('name', '无')
        
        # 使用简化模板格式化
        return cls.SIMPLE_ADVICE_TEMPLATE.format(
            child_age=child_age,
            development_stage=development_stage,
            development_characteristics=development_characteristics,
            overall_completion_rate=overall_completion_rate,
            concern_habit=concern_habit_name
        )
    
    @classmethod
    def _generate_fallback_prompt(cls, child_data: Dict) -> str:
        """
        生成应急提示词
        
        参数:
            child_data: 孩子的基本信息
            
        返回:
            格式化后的应急提示词
        """
        # 提取最基本的数据
        child_age = child_data.get('age', 7)  # 默认7岁
        
        # 使用应急模板格式化
        return cls.FALLBACK_TEMPLATE.format(
            child_age=child_age
        )

    @classmethod
    def generate_prompt(cls, child_data: Dict, statistics_data: Dict) -> str:
        """
        生成提示词
        
        参数:
            child_data: 孩子的基本信息
            statistics_data: 习惯统计数据
            
        返回:
            格式化后的提示词
        """
        # 检查数据完整性，选择合适的模板
        if not child_data or not statistics_data:
            return cls._generate_fallback_prompt(child_data or {})
            
        # 检查关键数据是否存在
        if not cls._has_sufficient_data(statistics_data):
            return cls._generate_simple_prompt(child_data, statistics_data)
            
        # 使用完整模板
        return cls.generate_enhanced_prompt(child_data, statistics_data)

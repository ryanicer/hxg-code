"""
LLM服务接口
集成Volcengine Ark SDK，提供AI模型接口调用功能
"""
import os
import json
import logging
from typing import Dict, List, Any, Optional

from .services import get_llm_service
from .prompt_templates import AIPromptTemplate

# 配置日志
logger = logging.getLogger(__name__)


class AIRecommendationService:
    """AI建议生成服务"""
    
    def __init__(self):
        """初始化服务"""
        # 使用已有的LLM服务
        self.llm_service = get_llm_service()
        
    def generate_recommendations(self, 
                              child_id: int, 
                              child_name: str, 
                              child_age: int, 
                              statistics_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成专业化AI建议
        
        参数:
            child_id: 孩子ID
            child_name: 孩子姓名
            child_age: 孩子年龄
            statistics_data: 习惯统计数据
            
        返回:
            包含建议内容的字典
        """
        try:
            # 1. 准备孩子数据
            child_data = self._prepare_child_data(child_id, child_name, child_age)
            
            # 2. 生成提示词
            prompt = AIPromptTemplate.generate_enhanced_prompt(child_data, statistics_data)
            
            # 3. 调用LLM服务
            recommendations = self._call_llm_service(prompt)
            
            # 4. 解析并格式化返回结果
            return self._format_recommendations(recommendations)
            
        except Exception as e:
            logger.error(f"生成AI建议失败: {str(e)}")
            # 返回简单的降级建议
            return self._generate_fallback_recommendations(child_age)
    
    def _prepare_child_data(self, child_id: int, child_name: str, child_age: int) -> Dict[str, Any]:
        """
        准备孩子数据，包括发展阶段信息
        
        参数:
            child_id: 孩子ID
            child_name: 孩子姓名
            child_age: 孩子年龄
            
        返回:
            包含孩子信息的字典
        """
        from .analyzers.age_stage_classifier import AgeStageClassifier
        
        # 获取发展阶段信息
        development_info = AgeStageClassifier.get_development_stage(child_age)
        
        return {
            'id': child_id,
            'name': child_name,
            'age': child_age,
            'development_stage': development_info.get('stage', '未知阶段'),
            'development_characteristics': development_info.get('characteristics', []),
            'development_focus': development_info.get('development_focus', [])
        }
        
    def _call_llm_service(self, prompt: str) -> str:
        """
        调用LLM服务获取建议
        
        参数:
            prompt: 格式化的提示词
            
        返回:
            LLM生成的建议文本
        """
        try:
            # 创建系统提示词
            system_prompt = """你是一位专业的儿童心理学家和发展专家。
请基于以下专业视角分析儿童习惯：
1. 发展心理学理论（如皮亚杰认知发展理论）
2. 行为心理学原理（如正强化、负强化）
3. 教育心理学方法（如支架式教学法）

分析要点：
1. 结合年龄特点解释行为表现
2. 给出具体可行的改进建议
3. 使用专业但易懂的语言"""
            
            # 构建聊天消息列表
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ]
            
            # 记录请求日志
            logger.info("发送LLM请求，详细信息：")
            logger.info("系统提示词：\n%s", system_prompt)
            logger.info("用户提示词：\n%s", prompt)
            
            # 调用山火引擎API
            response = self.llm_service.client.chat.completions.create(
                model=os.environ.get('ARK_LLM_MODEL'),
                messages=messages,
                temperature=float(os.environ.get('ARK_TEMPERATURE', 0.3)),
                max_tokens=1000
            )
            
            # 获取返回结果
            result = response.choices[0].message.content.strip()
            
            # 记录返回结果
            logger.info("收到LLM响应，详细信息：")
            logger.info("原始响应：\n%s", result)
            
            return result
            
        except Exception as e:
            logger.error(f"调用LLM服务失败: {str(e)}")
            raise
    
    def _format_recommendations(self, raw_text: str) -> Dict[str, Any]:
        """
        格式化建议文本
        
        参数:
            raw_text: LLM生成的原始文本
            
        返回:
            格式化后的建议字典
        """
        try:
            # 检查是否为空
            if not raw_text or raw_text.strip() == "":
                return {
                    "error": "收到空回复",
                    "recommendations": "暂无可用建议"
                }
            
            # 直接返回处理后的文本
            return {
                "error": None,
                "recommendations": raw_text.strip()
            }
        except Exception as e:
            logger.error(f"格式化推荐失败: {str(e)}")
            return {
                "error": f"格式化失败: {str(e)}",
                "recommendations": "系统暂时无法提供个性化建议，请稍后再试。"
            }
    
    def _generate_fallback_recommendations(self, child_age: int) -> Dict[str, Any]:
        """
        生成降级建议，当LLM服务不可用时使用
        
        参数:
            child_age: 孩子年龄
            
        返回:
            包含降级建议的字典
        """
        # 根据年龄段提供通用建议
        if child_age < 6:
            recommendations = [
                "在学前阶段，通过游戏化方式培养基础生活习惯效果更好。",
                "适合这个年龄段的习惯包括整理玩具、刷牙洗脸和简单的礼貌用语。",
                "保持耐心和一致性，使用积分和小奖励来鼓励孩子坚持好习惯。"
            ]
        elif child_age < 12:
            recommendations = [
                "小学阶段的孩子开始形成学习习惯，适当引导孩子培养阅读和规划时间的能力。",
                "鼓励孩子参与家务劳动，培养责任感和独立性。",
                "利用积分系统和成就记录，帮助孩子建立内在激励机制。"
            ]
        else:
            recommendations = [
                "青少年阶段应支持孩子发展自我管理和批判性思考能力。",
                "尊重孩子的自主性，共同商定习惯目标和奖励方式。",
                "引导孩子反思习惯培养过程中的成功和挑战，培养元认知能力。"
            ]
        
        # 构建降级建议结构
        structured_recommendations = {
            'summary': "系统生成的通用建议（基于孩子年龄特点）",
            'recommendations': []
        }
        
        for i, rec in enumerate(recommendations):
            structured_recommendations['recommendations'].append({
                'id': i + 1,
                'content': rec
            })
        
        return structured_recommendations

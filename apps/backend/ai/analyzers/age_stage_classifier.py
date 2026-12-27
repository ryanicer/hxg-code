"""
年龄阶段分析器
根据儿童年龄分析其所处的心理发展阶段
"""
from typing import Dict, Any


class AgeStageClassifier:
    """年龄阶段分析器"""
    
    # 年龄阶段划分参考皮亚杰认知发展理论和儿童心理学研究
    AGE_STAGES = {
        (0, 2): {
            "stage": "感知运动阶段",
            "description": "婴幼儿通过感官和行动认识世界，开始发展基本信任感和依恋关系。",
            "features": [
                "通过感官和动作了解世界",
                "开始形成物体永存概念",
                "依赖基本的感官刺激",
                "情感依恋关系的建立期"
            ]
        },
        (2, 7): {
            "stage": "前运算阶段",
            "description": "儿童开始使用符号思维，但逻辑思维尚未发展完全，自我中心思维明显。",
            "features": [
                "符号功能的发展",
                "自我中心思维明显",
                "直觉思维为主",
                "想象力丰富",
                "开始发展自我意识"
            ]
        },
        (7, 12): {
            "stage": "具体运算阶段",
            "description": "儿童开始能够进行逻辑思考，但主要局限于具体情境，能够理解守规则的重要性。",
            "features": [
                "具体逻辑思维的发展",
                "能够理解守规则的重要性",
                "具备分类和排序能力",
                "能够理解可逆性",
                "社会性和责任感开始发展"
            ]
        },
        (12, 18): {
            "stage": "形式运算阶段",
            "description": "青少年开始能够进行抽象思维和假设推理，开始形成自我认同。",
            "features": [
                "抽象思维能力发展",
                "能够进行假设推理",
                "自我认同感的建立",
                "价值观和道德观的形成",
                "独立性增强"
            ]
        }
    }
    
    @classmethod
    def classify(cls, age: int) -> Dict[str, Any]:
        """
        根据年龄分析发展阶段
        
        参数:
            age: 儿童年龄
            
        返回:
            包含发展阶段信息的字典
        """
        for age_range, stage_info in cls.AGE_STAGES.items():
            min_age, max_age = age_range
            if min_age <= age < max_age:
                result = stage_info.copy()
                result["age_range"] = f"{min_age}-{max_age}岁"
                return result
        
        # 如果年龄超出预定义范围
        return {
            "stage": "未定义阶段",
            "description": "该年龄段超出了常规儿童心理发展阶段划分",
            "features": [],
            "age_range": f"{age}岁"
        }
    
    @classmethod
    def get_learning_characteristics(cls, age: int) -> Dict[str, Any]:
        """
        获取特定年龄儿童的学习特点
        
        参数:
            age: 儿童年龄
            
        返回:
            包含学习特点的字典
        """
        stage_info = cls.classify(age)
        
        # 根据不同阶段返回学习特点
        stage = stage_info["stage"]
        
        learning_characteristics = {
            "感知运动阶段": {
                "learning_style": "体验式学习",
                "motivation": "好奇心和即时反馈",
                "attention_span": "极短，通常不超过几分钟",
                "recommended_approaches": [
                    "简单、重复的感官刺激",
                    "亲子互动游戏",
                    "安全探索环境的机会"
                ]
            },
            "前运算阶段": {
                "learning_style": "模仿学习和游戏学习",
                "motivation": "兴趣和表扬激励",
                "attention_span": "短，约5-15分钟",
                "recommended_approaches": [
                    "故事和角色扮演",
                    "简单的视觉辅助工具",
                    "结构化但有趣的活动",
                    "正面强化"
                ]
            },
            "具体运算阶段": {
                "learning_style": "实践学习和规则导向",
                "motivation": "成就感和社会认可",
                "attention_span": "中等，约15-30分钟",
                "recommended_approaches": [
                    "清晰的规则和期望",
                    "实际操作的学习活动",
                    "团队合作机会",
                    "目标设定和进度跟踪"
                ]
            },
            "形式运算阶段": {
                "learning_style": "抽象思考和自主学习",
                "motivation": "内在动机和长期目标",
                "attention_span": "较长，可持续30分钟以上",
                "recommended_approaches": [
                    "开放式问题和讨论",
                    "自主选择和决策机会",
                    "批判性思维挑战",
                    "与现实生活相关的应用"
                ]
            },
            "未定义阶段": {
                "learning_style": "未定义",
                "motivation": "未定义",
                "attention_span": "未定义",
                "recommended_approaches": []
            }
        }
        
        return {
            "stage_info": stage_info,
            "learning_characteristics": learning_characteristics.get(stage, {})
        }
    
    @classmethod
    def get_habit_development_focus(cls, age: int) -> Dict[str, Any]:
        """
        获取特定年龄段习惯培养的关注点
        
        参数:
            age: 儿童年龄
            
        返回:
            习惯培养关注点的字典
        """
        stage_info = cls.classify(age)
        stage = stage_info["stage"]
        
        habit_focus = {
            "感知运动阶段": {
                "priority_areas": ["基本生活规律", "安全意识", "社交互动"],
                "challenges": ["注意力非常有限", "因果理解有限", "自控能力弱"],
                "effective_strategies": [
                    "建立规律作息",
                    "简单、一致的指令",
                    "积极示范和引导",
                    "环境设计辅助习惯养成"
                ]
            },
            "前运算阶段": {
                "priority_areas": ["生活自理", "情绪管理", "基本礼仪", "学前准备"],
                "challenges": ["自我中心思维", "理解长期收益困难", "情绪波动大"],
                "effective_strategies": [
                    "图像化提示和视觉计划表",
                    "故事和角色游戏教学",
                    "建立简单奖励系统",
                    "分解任务为小步骤"
                ]
            },
            "具体运算阶段": {
                "priority_areas": ["学习习惯", "责任意识", "时间管理", "人际交往"],
                "challenges": ["同伴压力增强", "开始挑战权威", "多任务协调能力有限"],
                "effective_strategies": [
                    "明确的规则和期望",
                    "自我监控工具的使用",
                    "适当的自主决策空间",
                    "习惯培养与兴趣结合"
                ]
            },
            "形式运算阶段": {
                "priority_areas": ["自我管理", "目标设定", "健康生活方式", "价值观塑造"],
                "challenges": ["寻求独立", "同伴影响显著", "情绪波动", "身份探索"],
                "effective_strategies": [
                    "尊重自主性的引导",
                    "理性讨论而非命令",
                    "提供选择和决策空间",
                    "成为顾问而非指挥者"
                ]
            },
            "未定义阶段": {
                "priority_areas": [],
                "challenges": [],
                "effective_strategies": []
            }
        }
        
        return {
            "stage_info": stage_info,
            "habit_development_focus": habit_focus.get(stage, {})
        }

    @classmethod
    def get_development_stage(cls, age: int) -> Dict[str, Any]:
        """
        获取儿童发展阶段信息，包括阶段特点和发展关注点
        
        参数:
            age: 儿童年龄
            
        返回:
            包含发展阶段信息的字典
        """
        # 获取基本阶段信息
        stage_info = cls.classify(age)
        stage = stage_info["stage"]
        
        # 获取习惯发展关注点
        habit_focus = cls.get_habit_development_focus(age)
        
        # 获取学习特点
        learning_info = cls.get_learning_characteristics(age)
        
        # 组合成完整的发展信息
        development_info = {
            'stage': stage,
            'characteristics': stage_info.get("features", []),
            'development_focus': habit_focus.get("priority_areas", []),
            'effective_strategies': habit_focus.get("effective_strategies", []),
            'learning_style': learning_info.get("learning_characteristics", {}).get("learning_style", ""),
            'attention_span': learning_info.get("learning_characteristics", {}).get("attention_span", "")
        }
        
        return development_info

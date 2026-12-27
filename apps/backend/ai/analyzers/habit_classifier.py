"""
习惯分类器
根据习惯的名称和描述，对习惯进行分类和难度评估
"""
from typing import Dict, List, Any
import re


class HabitClassifier:
    """习惯分类器"""
    
    # 习惯类别及其关键词映射
    HABIT_CATEGORIES = {
        "学习类": [
            "学习", "读书", "阅读", "写作", "作业", "听课", "专注", "复习", 
            "记忆", "笔记", "思考", "提问", "计算", "背诵", "预习"
        ],
        "生活自理类": [
            "穿衣", "洗漱", "吃饭", "整理", "收纳", "叠被子", "铺床", "清洁", 
            "洗手", "刷牙", "洗脸", "洗澡", "穿鞋", "系鞋带", "上厕所"
        ],
        "健康类": [
            "运动", "锻炼", "饮食", "睡眠", "作息", "早睡", "早起", "喝水", 
            "营养", "户外", "散步", "跑步", "健身", "体育", "防病"
        ],
        "社交类": [
            "沟通", "合作", "分享", "礼貌", "关心", "倾听", "交流", "团队", 
            "友谊", "帮助", "尊重", "同理心", "感恩", "道歉", "表达"
        ],
        "情绪管理类": [
            "情绪", "耐心", "冷静", "挫折", "控制", "宣泄", "表达", "调节", 
            "认知", "接纳", "理解", "压力", "焦虑", "愤怒", "沮丧"
        ],
        "时间管理类": [
            "计划", "安排", "提前", "准时", "期限", "优先级", "拖延", "效率", 
            "日程", "目标", "进度", "截止", "时间", "管理", "按时"
        ],
        "责任意识类": [
            "责任", "担当", "承诺", "信用", "诚实", "完成", "坚持", "兑现", 
            "义务", "职责", "任务", "约定", "信守", "可靠", "守信"
        ],
        "创造力类": [
            "创造", "想象", "创新", "艺术", "绘画", "音乐", "设计", "动手", 
            "制作", "建构", "探索", "发明", "创意", "思维", "灵感"
        ]
    }
    
    # 难度评估标准
    DIFFICULTY_FACTORS = {
        "需要持续时间": {
            "短时间": 1, # 不超过10分钟
            "中等时间": 2, # 10-30分钟
            "长时间": 3  # 超过30分钟
        },
        "注意力要求": {
            "较低": 1, # 可以分心进行的活动
            "中等": 2, # 需要部分专注
            "较高": 3  # 需要全神贯注
        },
        "意志控制": {
            "简单": 1, # 无需克服明显内在阻力
            "适中": 2, # 需要一定自制力
            "困难": 3  # 需要较强的自制力
        },
        "技能复杂度": {
            "基础": 1, # 基本技能即可完成
            "进阶": 2, # 需要一定技能熟练度
            "复杂": 3  # 需要复杂技能组合
        }
    }
    
    # 能力领域映射
    CAPABILITY_DOMAINS = {
        "认知能力": ["专注力", "记忆力", "理解力", "分析力", "逻辑思维", "创造性思维"],
        "执行功能": ["规划能力", "时间管理", "目标设定", "自我监控", "灵活性", "抑制控制"],
        "情绪能力": ["情绪识别", "情绪调节", "挫折忍受力", "延迟满足", "冲动控制"],
        "社交能力": ["沟通表达", "倾听理解", "合作共享", "解决冲突", "同理心", "社交礼仪"],
        "自理能力": ["生活技能", "个人卫生", "环境整理", "安全意识", "健康习惯"]
    }
    
    @classmethod
    def classify_habit(cls, habit_name: str, habit_description: str = "") -> Dict[str, Any]:
        """
        对习惯进行分类和评估
        
        参数:
            habit_name: 习惯名称
            habit_description: 习惯描述(可选)
            
        返回:
            包含分类和评估信息的字典
        """
        text = f"{habit_name} {habit_description}".lower()
        
        # 习惯分类
        categories = cls._identify_categories(text)
        
        # 难度评估
        difficulty_level, difficulty_factors = cls._assess_difficulty(text)
        
        # 培养的能力领域
        capability_domains = cls._identify_capability_domains(text)
        
        return {
            "categories": categories,
            "primary_category": categories[0] if categories else "未分类",
            "difficulty": {
                "level": difficulty_level,
                "score": sum(difficulty_factors.values()),
                "factors": difficulty_factors
            },
            "capability_domains": capability_domains
        }
    
    @classmethod
    def _identify_categories(cls, text: str) -> List[str]:
        """
        识别习惯属于哪些类别
        
        参数:
            text: 习惯名称和描述的组合文本
            
        返回:
            匹配度从高到低排序的类别列表
        """
        category_scores = {}
        
        for category, keywords in cls.HABIT_CATEGORIES.items():
            score = 0
            for keyword in keywords:
                if keyword in text:
                    score += text.count(keyword)
            if score > 0:
                category_scores[category] = score
        
        # 按得分从高到低排序
        sorted_categories = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)
        return [category for category, _ in sorted_categories]
    
    @classmethod
    def _assess_difficulty(cls, text: str) -> tuple:
        """
        评估习惯的难度
        
        参数:
            text: 习惯名称和描述的组合文本
            
        返回:
            (难度等级, 各难度因素得分)
        """
        # 简化的难度评估逻辑
        # 实际应用中可能需要更复杂的NLP分析或规则引擎
        
        difficulty_factors = {
            "需要持续时间": 1,  # 默认为短时间
            "注意力要求": 1,  # 默认为较低
            "意志控制": 1,  # 默认为简单
            "技能复杂度": 1   # 默认为基础
        }
        
        # 持续时间评估
        time_keywords = {
            "长时间": ["长时间", "一小时", "小时以上", "持续", "长期"],
            "中等时间": ["半小时", "20分钟", "几十分钟"],
            "短时间": ["几分钟", "10分钟", "快速", "短暂"]
        }
        
        for level, keywords in time_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    difficulty_factors["需要持续时间"] = cls.DIFFICULTY_FACTORS["需要持续时间"][level]
                    break
        
        # 注意力要求评估
        attention_keywords = {
            "较高": ["专注", "集中注意力", "全神贯注", "不能分心", "仔细"],
            "中等": ["关注", "注意", "观察"],
            "较低": ["轻松", "简单", "容易"]
        }
        
        for level, keywords in attention_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    difficulty_factors["注意力要求"] = cls.DIFFICULTY_FACTORS["注意力要求"][level]
                    break
        
        # 意志控制评估
        willpower_keywords = {
            "困难": ["克制", "抵抗", "忍住", "控制自己", "毅力", "坚持", "克服"],
            "适中": ["调整", "管理", "规律", "习惯"],
            "简单": ["愉快", "喜欢", "享受", "乐于"]
        }
        
        for level, keywords in willpower_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    difficulty_factors["意志控制"] = cls.DIFFICULTY_FACTORS["意志控制"][level]
                    break
        
        # 技能复杂度评估
        skill_keywords = {
            "复杂": ["熟练", "技巧", "复杂", "高级", "精通"],
            "进阶": ["提高", "进步", "发展", "技能"],
            "基础": ["基本", "入门", "简单", "基础"]
        }
        
        for level, keywords in skill_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    difficulty_factors["技能复杂度"] = cls.DIFFICULTY_FACTORS["技能复杂度"][level]
                    break
        
        # 计算总难度分数
        total_score = sum(difficulty_factors.values())
        
        # 难度等级划分
        if total_score <= 5:
            difficulty_level = "简单"
        elif total_score <= 8:
            difficulty_level = "中等"
        else:
            difficulty_level = "困难"
        
        return difficulty_level, difficulty_factors
    
    @classmethod
    def _identify_capability_domains(cls, text: str) -> List[Dict[str, Any]]:
        """
        识别习惯可以培养的能力领域
        
        参数:
            text: 习惯名称和描述的组合文本
            
        返回:
            能力领域及其具体能力的列表
        """
        results = []
        
        for domain, capabilities in cls.CAPABILITY_DOMAINS.items():
            matched_capabilities = []
            for capability in capabilities:
                # 简单的关键词匹配，实际应用中可使用更复杂的语义匹配
                if capability.lower() in text or any(keyword in text for keyword in re.split(r'[,，\s]', capability.lower())):
                    matched_capabilities.append(capability)
            
            if matched_capabilities:
                results.append({
                    "domain": domain,
                    "capabilities": matched_capabilities
                })
        
        return results
    
    @classmethod
    def analyze_age_appropriateness(cls, habit_info: Dict[str, Any], age: int) -> Dict[str, Any]:
        """
        分析习惯对特定年龄段的适合度
        
        参数:
            habit_info: 习惯分类信息
            age: 儿童年龄
            
        返回:
            包含适合度分析的字典
        """
        difficulty = habit_info["difficulty"]["level"]
        primary_category = habit_info["primary_category"]
        
        # 年龄段适合度分析
        if age < 3:
            age_group = "幼儿期"
            appropriate_categories = ["生活自理类", "健康类"]
            appropriate_difficulty = "简单"
        elif age < 7:
            age_group = "学前期"
            appropriate_categories = ["生活自理类", "健康类", "社交类", "创造力类"]
            appropriate_difficulty = ["简单", "中等"]
        elif age < 12:
            age_group = "学龄期"
            appropriate_categories = ["学习类", "生活自理类", "健康类", "社交类", "时间管理类", "责任意识类", "创造力类"]
            appropriate_difficulty = ["简单", "中等", "困难"]
        else:
            age_group = "青少年期"
            appropriate_categories = ["学习类", "健康类", "社交类", "情绪管理类", "时间管理类", "责任意识类", "创造力类"]
            appropriate_difficulty = ["中等", "困难"]
        
        # 判断类别是否适合
        category_appropriate = primary_category in appropriate_categories
        
        # 判断难度是否适合
        if isinstance(appropriate_difficulty, list):
            difficulty_appropriate = difficulty in appropriate_difficulty
        else:
            difficulty_appropriate = difficulty == appropriate_difficulty
        
        # 总体适合度评估
        if category_appropriate and difficulty_appropriate:
            appropriateness = "非常适合"
        elif category_appropriate and not difficulty_appropriate:
            appropriateness = "类别适合但难度需调整"
        elif not category_appropriate and difficulty_appropriate:
            appropriateness = "难度适合但类别可能超前"
        else:
            appropriateness = "不太适合当前年龄段"
        
        return {
            "age_group": age_group,
            "appropriateness": appropriateness,
            "appropriate_categories": appropriate_categories,
            "appropriate_difficulty": appropriate_difficulty,
            "adjustment_suggestions": cls._generate_adjustment_suggestions(
                category_appropriate, 
                difficulty_appropriate, 
                primary_category, 
                difficulty, 
                age_group
            )
        }
    
    @classmethod
    def _generate_adjustment_suggestions(cls, category_appropriate: bool, difficulty_appropriate: bool, 
                                        primary_category: str, difficulty: str, age_group: str) -> List[str]:
        """
        生成习惯调整建议
        
        参数:
            category_appropriate: 类别是否适合
            difficulty_appropriate: 难度是否适合
            primary_category: 主要类别
            difficulty: 难度等级
            age_group: 年龄段
            
        返回:
            调整建议列表
        """
        suggestions = []
        
        if not category_appropriate:
            if age_group == "幼儿期":
                suggestions.append(f"考虑将{primary_category}转换为更基础的生活自理或健康类习惯")
                suggestions.append("专注于简单、重复性的行为培养")
            elif age_group == "学前期":
                suggestions.append(f"可以保留{primary_category}的元素，但增加游戏化和创造性元素")
                suggestions.append("通过故事和角色扮演增强习惯的吸引力")
            elif age_group == "学龄期":
                suggestions.append("结合学校学习内容，使习惯更有实际意义")
                suggestions.append("增加一定的自主选择空间")
            else:  # 青少年期
                suggestions.append("与青少年共同讨论习惯的价值和意义")
                suggestions.append("赋予更多自主权和决策空间")
        
        if not difficulty_appropriate:
            if difficulty == "困难" and (age_group == "幼儿期" or age_group == "学前期"):
                suggestions.append("将复杂任务分解为更小、更简单的步骤")
                suggestions.append("降低持续时间和专注度要求")
                suggestions.append("提供更多指导和协助")
            elif difficulty == "简单" and (age_group == "学龄期" or age_group == "青少年期"):
                suggestions.append("适当增加习惯的挑战性")
                suggestions.append("加入自我监控和评估环节")
                suggestions.append("设置进阶目标和阶段性挑战")
        
        if not suggestions:
            suggestions.append("当前习惯设置合理，可以继续保持")
            
        return suggestions

"""
AI集成模块
将AI建议功能集成到现有的报告系统中
"""
import logging
from typing import Dict, Any

from django.utils import timezone

from .recommendation_service import RecommendationService

# 配置日志
logger = logging.getLogger(__name__)


def add_ai_recommendations_to_report(report_id: int) -> Dict[str, Any]:
    """
    为指定报告添加AI建议
    
    参数:
        report_id: 报告ID
        
    返回:
        处理结果
    """
    try:
        # 获取报告信息
        from django.apps import apps
        Report = apps.get_model('reports', 'Report')
        
        report = Report.objects.filter(id=report_id).first()
        if not report:
            logger.error(f"找不到ID为{report_id}的报告")
            return {"success": False, "message": "找不到指定报告"}
        
        # 获取孩子ID
        child_id = report.child_id
        
        # 初始化建议服务
        recommendation_service = RecommendationService()
        
        # 生成AI建议
        recommendations = recommendation_service.generate_weekly_report_recommendations(child_id)
        
        # 更新报告中的AI建议字段
        report.ai_recommendations = recommendations
        report.modified_time = timezone.now()
        report.save()
        
        return {"success": True, "message": "成功添加AI建议到报告"}
        
    except Exception as e:
        logger.error(f"添加AI建议到报告失败: {str(e)}")
        return {"success": False, "message": f"处理失败: {str(e)}"}


def generate_weekly_report_with_ai_recommendations(child_id: int) -> Dict[str, Any]:
    """
    生成带AI建议的周报
    
    参数:
        child_id: 孩子ID
        
    返回:
        生成结果
    """
    try:
        from django.apps import apps
        Child = apps.get_model('users', 'Child')
        Report = apps.get_model('reports', 'Report')
        
        # 检查孩子是否存在
        child = Child.objects.filter(id=child_id).first()
        if not child:
            logger.error(f"找不到ID为{child_id}的孩子")
            return {"success": False, "message": "找不到指定孩子"}
        
        # 确定报告日期和类型
        report_date = timezone.now().date()
        report_type = 'weekly'
        
        # 查询是否已存在同一天的周报
        existing_report = Report.objects.filter(
            child_id=child_id,
            report_date=report_date,
            report_type=report_type
        ).first()
        
        if existing_report:
            # 已存在报告，添加或更新AI建议
            result = add_ai_recommendations_to_report(existing_report.id)
            result["report_id"] = existing_report.id
            return result
            
        else:
            # 创建新报告
            # 这里假设我们已经有了周报生成统计数据的逻辑
            # 实际项目中需要调用相应的统计模块
            from reports.services import generate_weekly_statistics
            statistics_data = generate_weekly_statistics(child_id)
            
            # 创建报告
            new_report = Report.objects.create(
                child_id=child_id,
                report_date=report_date,
                report_type=report_type,
                statistics_data=statistics_data
            )
            
            # 添加AI建议
            result = add_ai_recommendations_to_report(new_report.id)
            result["report_id"] = new_report.id
            return result
            
    except Exception as e:
        logger.error(f"生成带AI建议的周报失败: {str(e)}")
        return {"success": False, "message": f"处理失败: {str(e)}"}

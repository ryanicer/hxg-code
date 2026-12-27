from django.shortcuts import render
from django.db.models import Avg, Count, Sum, F, Q
from django.utils import timezone
from rest_framework import viewsets, status, mixins
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from datetime import datetime, timedelta

from .models import ChildStatistics, HabitStatistics, StatisticsReport
from .serializers import (
    ChildStatisticsSerializer, HabitStatisticsSerializer, StatisticsReportSerializer,
    ChildStatisticsDetailSerializer, HabitStatisticsDetailSerializer, StatisticsReportDetailSerializer
)
from habits.models import Habit, HabitRecord
from .services import StatisticsService
from users.models.child import Child


class ChildStatisticsViewSet(viewsets.ModelViewSet):
    """儿童统计数据视图集"""
    serializer_class = ChildStatisticsSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """获取当前用户的儿童统计数据"""
        return ChildStatistics.objects.filter(
            child__parent=self.request.user,
            is_deleted=False
        ).order_by('-end_date')
    
    def get_serializer_class(self):
        """根据操作类型返回不同的序列化器"""
        if self.action == 'retrieve':
            return ChildStatisticsDetailSerializer
        return ChildStatisticsSerializer
    
    @action(detail=False, methods=['get'])
    def latest(self, request):
        """获取最新的儿童统计数据"""
        child_id = request.query_params.get('child_id')
        period_type = request.query_params.get('period_type', 'weekly')
        
        if not child_id:
            return Response({"error": "必须提供child_id参数"}, status=status.HTTP_400_BAD_REQUEST)
        
        # 获取最新的统计数据
        latest_stats = ChildStatistics.objects.filter(
            child_id=child_id,
            period_type=period_type,
            is_deleted=False
        ).order_by('-end_date').first()
        
        if not latest_stats:
            return Response({"error": "未找到统计数据"}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = ChildStatisticsDetailSerializer(latest_stats)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def generate(self, request):
        """生成儿童统计数据"""
        child_id = request.data.get('child_id')
        period_type = request.data.get('period_type', 'weekly')
        end_date = request.data.get('end_date')
        
        if not child_id:
            return Response({"error": "必须提供child_id参数"}, status=status.HTTP_400_BAD_REQUEST)
        
        # 设置默认结束日期为昨天
        if not end_date:
            end_date = (timezone.now().date() - timedelta(days=1)).isoformat()
        
        # 根据周期类型确定开始日期
        end_date = datetime.fromisoformat(end_date).date()
        if period_type == 'weekly':
            start_date = end_date - timedelta(days=6)  # 一周7天
        elif period_type == 'monthly':
            # 获取上个月的同一天
            if end_date.month == 1:
                start_date = end_date.replace(year=end_date.year-1, month=12, day=1)
            else:
                start_date = end_date.replace(month=end_date.month-1, day=1)
        else:
            return Response({"error": "不支持的周期类型"}, status=status.HTTP_400_BAD_REQUEST)
        
        # 调用统计数据生成服务
        try:
            # 这里应该调用实际的统计服务
            # 暂时返回成功消息
            return Response({"message": "统计数据生成任务已提交"}, status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class HabitStatisticsViewSet(viewsets.ModelViewSet):
    """习惯统计数据视图集"""
    serializer_class = HabitStatisticsSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """获取当前用户的习惯统计数据"""
        return HabitStatistics.objects.filter(
            child__parent=self.request.user,
            is_deleted=False
        ).order_by('-end_date')
    
    def get_serializer_class(self):
        """根据操作类型返回不同的序列化器"""
        if self.action == 'retrieve':
            return HabitStatisticsDetailSerializer
        return HabitStatisticsSerializer
    
    @action(detail=False, methods=['get'])
    def by_child(self, request):
        """获取指定儿童的习惯统计数据"""
        child_id = request.query_params.get('child_id')
        period_type = request.query_params.get('period_type', 'weekly')
        
        if not child_id:
            return Response({"error": "必须提供child_id参数"}, status=status.HTTP_400_BAD_REQUEST)
        
        # 获取指定儿童的习惯统计数据
        habit_stats = HabitStatistics.objects.filter(
            child_id=child_id,
            period_type=period_type,
            is_deleted=False
        ).order_by('-end_date')
        
        serializer = HabitStatisticsDetailSerializer(habit_stats, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def by_habit(self, request):
        """获取指定习惯的统计数据"""
        habit_id = request.query_params.get('habit_id')
        period_type = request.query_params.get('period_type', 'weekly')
        
        if not habit_id:
            return Response({"error": "必须提供habit_id参数"}, status=status.HTTP_400_BAD_REQUEST)
        
        # 获取指定习惯的统计数据
        habit_stats = HabitStatistics.objects.filter(
            habit_id=habit_id,
            period_type=period_type,
            is_deleted=False
        ).order_by('-end_date')
        
        serializer = HabitStatisticsDetailSerializer(habit_stats, many=True)
        return Response(serializer.data)


class StatisticsReportViewSet(viewsets.ModelViewSet):
    """统计报告视图集"""
    serializer_class = StatisticsReportSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """获取当前用户的统计报告"""
        return StatisticsReport.objects.filter(
            child__parent=self.request.user,
            is_deleted=False
        ).order_by('-created_at')
    
    def get_serializer_class(self):
        """根据操作类型返回不同的序列化器"""
        if self.action == 'retrieve':
            return StatisticsReportDetailSerializer
        return StatisticsReportSerializer
    
    @action(detail=False, methods=['get'])
    def by_child(self, request):
        """获取指定儿童的统计报告"""
        child_id = request.query_params.get('child_id')
        report_type = request.query_params.get('report_type')
        
        if not child_id:
            return Response({"error": "必须提供child_id参数"}, status=status.HTTP_400_BAD_REQUEST)
        
        # 构建查询条件
        query = Q(child_id=child_id, is_deleted=False)
        if report_type:
            query &= Q(report_type=report_type)
        
        # 获取指定儿童的统计报告
        reports = StatisticsReport.objects.filter(query).order_by('-created_at')
        
        serializer = StatisticsReportDetailSerializer(reports, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        """标记报告为已读"""
        report = self.get_object()
        report.is_read = True
        report.save(update_fields=['is_read', 'updated_at'])
        return Response({"message": "报告已标记为已读"}, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'])
    def unread(self, request):
        """获取未读报告"""
        child_id = request.query_params.get('child_id')
        
        # 构建查询条件
        query = Q(is_read=False, is_deleted=False)
        if child_id:
            query &= Q(child_id=child_id)
        
        # 获取未读报告
        unread_reports = StatisticsReport.objects.filter(
            query,
            child__parent=request.user
        ).order_by('-created_at')
        
        serializer = StatisticsReportDetailSerializer(unread_reports, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def generate(self, request):
        """生成统计报告"""
        child_id = request.data.get('child_id')
        report_type = request.data.get('report_type')
        
        if not child_id:
            return Response({"error": "必须提供child_id参数"}, status=status.HTTP_400_BAD_REQUEST)
        
        if not report_type or report_type not in ['weekly', 'monthly', 'quarterly', 'yearly', 'custom']:
            return Response({"error": "必须提供有效的report_type参数"}, status=status.HTTP_400_BAD_REQUEST)
        
        # 验证儿童是否属于当前用户
        try:
            child = Child.objects.get(id=child_id, parent=request.user, is_deleted=False)
        except Child.DoesNotExist:
            return Response({"error": "未找到指定的儿童"}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            # 调用服务生成报告
            report = StatisticsService.generate_statistics_report(
                child_id=child_id,
                report_type=report_type
            )
            
            # 返回生成的报告
            serializer = StatisticsReportDetailSerializer(report)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"生成报告失败: {str(e)}")
            return Response({"error": f"生成报告失败: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

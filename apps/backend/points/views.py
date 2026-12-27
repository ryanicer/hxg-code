from django.db.models import Sum, Q
from django.db.models.functions import TruncDate
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import PointAccount, PointTransaction
from .serializers import (
    PointAccountSerializer, 
    PointTransactionSerializer,
    PointsStatisticsSummarySerializer
)
from users.models import Child
from datetime import datetime, timedelta

class PointsViewSet(viewsets.ModelViewSet):
    """积分视图集"""
    queryset = PointAccount.objects.all()
    serializer_class = PointAccountSerializer

    @action(detail=False, methods=['get'], url_path='daily-summary', url_name='daily_summary')
    def daily_summary(self, request):
        """获取每日积分汇总"""
        try:
            date = request.query_params.get('date')
            child_id = request.query_params.get('child')
            
            if not date or not child_id:
                return Response({'error': '缺少必要参数'}, status=400)
            
            child = Child.objects.get(pk=child_id)
            account = PointAccount.objects.get(child=child)
            
            # 查询指定日期的积分流水
            transactions = PointTransaction.objects.filter(
                account=account,
                created_at__date=date
            )
            
            # 计算获得和消耗的积分
            gain_points = transactions.filter(points__gt=0).aggregate(total=Sum('points'))['total'] or 0
            loss_points = abs(transactions.filter(points__lt=0).aggregate(total=Sum('points'))['total'] or 0)
            
            data = {
                'gain_points': gain_points,
                'loss_points': loss_points
            }
            
            return Response(data)
        except Child.DoesNotExist:
            return Response({'error': '找不到指定的孩子'}, status=404)
        except PointAccount.DoesNotExist:
            return Response({'error': '找不到积分账户'}, status=404)

    @action(detail=False, methods=['get'], url_path='child/(?P<child_id>[^/.]+)', url_name='child_points')
    def child_points(self, request, child_id=None):
        """获取孩子的积分信息"""
        try:
            child = Child.objects.get(pk=child_id)
            # 获取或创建积分账户
            account, created = PointAccount.objects.get_or_create(
                child=child,
                defaults={
                    'total_points': 0,
                    'available_points': 0,
                    'frozen_points': 0
                }
            )
            serializer = PointAccountSerializer(account)
            return Response(serializer.data)
        except Child.DoesNotExist:
            return Response({'error': '找不到指定的孩子'}, status=404)

    @action(detail=False, methods=['get'], url_path='(?P<child_id>[^/.]+)/statistics')
    def points_statistics(self, request, child_id=None):
        """获取孩子的积分统计信息"""
        try:
            child = Child.objects.get(pk=child_id)
            account = PointAccount.objects.get(child=child)

            # 获取查询参数
            start_date = request.query_params.get('start_date', None)
            end_date = request.query_params.get('end_date', None)
            period = request.query_params.get('period', 'day')  # day/week/month

            # 如果没有指定日期范围，默认查询最近30天
            if not start_date:
                start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
            if not end_date:
                end_date = datetime.now().strftime('%Y-%m-%d')

            # 查询积分流水
            transactions = PointTransaction.objects.filter(
                account=account,
                created_at__date__range=[start_date, end_date]
            )

            # 按日期统计
            daily_stats = transactions.annotate(
                date=TruncDate('created_at')
            ).values('date').annotate(
                earned=Sum('points', filter=Q(points__gt=0)),
                spent=Sum('points', filter=Q(points__lt=0)),
                balance=Sum('points')
            ).order_by('date')

            # 计算汇总数据
            summary = {
                'total_earned': transactions.filter(points__gt=0).aggregate(total=Sum('points'))['total'] or 0,
                'total_spent': abs(transactions.filter(points__lt=0).aggregate(total=Sum('points'))['total'] or 0),
                'current_balance': account.available_points
            }

            data = {
                'daily_points': daily_stats,
                'summary': summary
            }

            serializer = PointsStatisticsSummarySerializer(data)
            return Response(serializer.data)
        except Child.DoesNotExist:
            return Response({'error': '找不到指定的孩子'}, status=404)
        except PointAccount.DoesNotExist:
            return Response({'error': '找不到积分账户'}, status=404)

    @action(detail=False, methods=['get'], url_path='(?P<child_id>[^/.]+)/transactions')
    def list_transactions(self, request, child_id=None):
        """获取孩子的积分流水记录"""
        try:
            child = Child.objects.get(pk=child_id)
            account = PointAccount.objects.get(child=child)
            
            # 获取最近的积分流水
            transactions = PointTransaction.objects.filter(
                account=account
            ).order_by('-created_at')[:10]  # 最近10条记录
            
            serializer = PointTransactionSerializer(transactions, many=True)
            return Response(serializer.data)
            
        except (Child.DoesNotExist, PointAccount.DoesNotExist):
            return Response({'error': '找不到指定的孩子或积分账户'}, status=404)

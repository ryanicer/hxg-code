from django.shortcuts import render
from rest_framework import viewsets, status, serializers
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from datetime import datetime, timedelta
from django.utils import timezone
from .models import Habit, HabitRecord
from .serializers import HabitSerializer, HabitRecordSerializer
from .services import HabitService, HabitRecordService
import logging

class HabitViewSet(viewsets.ModelViewSet):
    """
    习惯管理视图集
    提供习惯的增删改查功能
    """
    serializer_class = HabitSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'put', 'patch', 'delete']
    logger = logging.getLogger('habits.views')

    def get_queryset(self):
        """
        获取当前用户关联的儿童的所有习惯
        可以通过status参数过滤状态
        可以通过child参数过滤特定儿童的习惯
        """
        self.logger.info('开始获取习惯列表')
        self.logger.info('请求参数: %s', self.request.query_params)
        
        queryset = Habit.objects.all()
        self.logger.debug('初始查询集数量: %d', queryset.count())
        
        # 获取当前用户关联的儿童
        user_children = self.request.user.children.all()
        children_ids = list(user_children.values_list('id', flat=True))
        self.logger.info('用户关联的儿童IDs: %s', children_ids)
        
        queryset = queryset.filter(child__in=user_children)
        self.logger.info('按用户儿童过滤后的数量: %d', queryset.count())

        # 状态过滤
        status = self.request.query_params.get('status', None)
        if status is not None:
            self.logger.info('应用状态过滤，status=%s', status)
            queryset = queryset.filter(status=status)
            self.logger.info('状态过滤后的数量: %d', queryset.count())
            self.logger.debug('SQL: %s', str(queryset.query))
            
        # 儿童过滤
        child_id = self.request.query_params.get('child', None)
        if child_id:
            self.logger.info('应用儿童过滤，child_id=%s', child_id)
            queryset = queryset.filter(child_id=child_id)
            self.logger.info('儿童过滤后的数量: %d', queryset.count())
            self.logger.debug('SQL: %s', str(queryset.query))

        # 如果是列表请求，添加今天的执行记录信息
        if self.action == 'list':
            self.logger.info('处理列表请求，最终查询SQL：%s', str(queryset.query))
            # 获取日期参数，默认为今天
            date_str = self.request.query_params.get('date')
            try:
                target_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else datetime.now().date()
            except ValueError:
                target_date = datetime.now().date()
                
            # 获取习惯列表，保持过滤条件
            habits = list(queryset.order_by('start_time'))
            
            # 获取每个习惯的执行记录（如果存在）
            for habit in habits:
                # 检查今天是否需要执行这个习惯
                if HabitService.get_habit_schedule(habit, target_date):
                    # 只获取记录，不自动创建
                    record = HabitRecord.objects.filter(
                        habit=habit,
                        execution_date=target_date
                    ).first()
                    
                    # 如果找到记录，添加到习惯数据中
                    if record:
                        habit.record_id = record.id
                        habit.record_status = record.status
                        habit.ai_confidence = record.ai_confidence
                        self.logger.info(f"添加记录信息: record_id={record.id}, status={record.status}, ai_confidence={record.ai_confidence}")
                    else:
                        habit.record_id = None
                        habit.record_status = None
                        habit.ai_confidence = None
                        self.logger.info("没有找到执行记录")
                else:
                    habit.record_id = None
                    habit.record_status = None
                    habit.ai_confidence = None
                    self.logger.info("这个习惯在这一天不需要执行")
            
            return habits
        
        self.logger.info('返回查询集，最终数量: %d', queryset.count())
        return queryset.order_by('start_time')

    def create(self, request, *args, **kwargs):
        """创建习惯"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def perform_create(self, serializer):
        """创建习惯时检查时间冲突"""
        data = serializer.validated_data
        child_id = data['child'].id
        start_time = data['start_time']
        end_time = data['end_time']
        
        # 检查时间冲突
        if HabitService.validate_time_conflict(child_id, start_time, end_time):
            raise serializers.ValidationError("该时间段已有其他习惯")
            
        habit = serializer.save()

    def perform_update(self, serializer):
        """更新习惯时检查时间冲突"""
        data = serializer.validated_data
        instance = serializer.instance
        
        # 只有当时间真的发生变化时，才检查时间冲突
        if ('start_time' in data and data['start_time'] != instance.start_time) or \
           ('end_time' in data and data['end_time'] != instance.end_time):
            child_id = instance.child.id
            start_time = data.get('start_time', instance.start_time)
            end_time = data.get('end_time', instance.end_time)
            
            # 检查时间冲突，排除当前习惯
            if HabitService.validate_time_conflict(child_id, start_time, end_time, instance.id):
                raise serializers.ValidationError("该时间段已有其他习惯")
                
        habit = serializer.save()

    @action(detail=True, methods=['get'])
    def today_records(self, request, pk=None):
        """获取今天的习惯记录"""
        habit = self.get_object()
        today = datetime.now().date()

        record = HabitRecord.objects.filter(
            habit=habit,
            execution_date=today
        ).first()

        if record:
            serializer = HabitRecordSerializer(record)
            return Response(serializer.data)
        else:
            return Response(None)

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """打卡：标记习惯完成/未完成（对齐前端 completeHabit 契约）"""
        habit = self.get_object()
        completed = request.data.get('completed', False)
        today = datetime.now().date()

        record, created = HabitRecord.objects.get_or_create(
            habit=habit,
            execution_date=today,
            defaults={
                'start_time': timezone.now(),
                'end_time': timezone.now(),
                'status': 'completed' if completed else 'pending',
            }
        )
        if not created:
            record.status = 'completed' if completed else 'pending'
            record.save()

        return Response({
            'habit_id': habit.id,
            'completed': completed,
            'date': today.isoformat(),
        })

class HabitRecordViewSet(viewsets.ModelViewSet):
    """
    习惯记录视图集
    提供习惯执行记录的增删改查功能
    """
    serializer_class = HabitRecordSerializer
    permission_classes = [IsAuthenticated]
    logger = logging.getLogger('habits.views')

    def get_queryset(self):
        """
        获取当前用户关联的儿童的所有习惯记录
        可以通过habit参数过滤特定习惯的记录
        可以通过date_start和date_end参数过滤日期范围
        可以通过status参数过滤状态
        """
        self.logger.info('开始获取习惯记录列表')
        self.logger.info('请求参数: %s', self.request.query_params)
        
        queryset = HabitRecord.objects.all()
        
        # 获取当前用户关联的儿童
        user_children = self.request.user.children.all()
        queryset = queryset.filter(habit__child__in=user_children)
        
        # 习惯过滤
        habit_id = self.request.query_params.get('habit', None)
        if habit_id:
            self.logger.info('应用习惯过滤，habit_id=%s', habit_id)
            queryset = queryset.filter(habit_id=habit_id)
            
        # 日期范围过滤
        date_start = self.request.query_params.get('date_start', None)
        date_end = self.request.query_params.get('date_end', None)
        if date_start:
            self.logger.info('应用日期范围过滤，date_start=%s', date_start)
            queryset = queryset.filter(execution_date__gte=date_start)
        if date_end:
            self.logger.info('应用日期范围过滤，date_end=%s', date_end)
            queryset = queryset.filter(execution_date__lte=date_end)
            
        # 状态过滤
        status = self.request.query_params.get('status', None)
        if status:
            self.logger.info('应用状态过滤，status=%s', status)
            queryset = queryset.filter(status=status)
            
        self.logger.info('返回查询集，最终数量: %d', queryset.count())
        return queryset.select_related('habit', 'habit__child').order_by('-execution_date', '-start_time')

    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """更新习惯记录状态"""
        self.logger.info('开始更新习惯记录状态')
        self.logger.info('请求参数: %s', request.data)
        
        new_status = request.data.get('status')
        ai_confidence = request.data.get('ai_confidence')
        confirmed_by = request.data.get('confirmed_by', 'parent')  # 默认为家长确认
        habit_id = request.data.get('habit_id')
        
        self.logger.info(f"收到更新状态请求: record_id={pk}, new_status={new_status}, habit_id={habit_id}")
        
        try:
            # 先尝试通过ID查找记录
            try:
                record = HabitRecord.objects.get(id=pk)
                self.logger.info(f"通过ID找到记录: {record.id}")
            except HabitRecord.DoesNotExist:
                # 如果记录不存在，尝试通过习惯ID和日期查找
                if habit_id:
                    record = HabitRecord.objects.filter(
                        habit_id=habit_id,
                        execution_date=timezone.now().date()
                    ).first()
                    if record:
                        self.logger.info(f"通过habit_id找到记录: {record.id}")
                    else:
                        self.logger.warning(f"找不到记录: habit_id={habit_id}, date={timezone.now().date()}")
                        return Response(
                            {'error': 'Record not found'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                else:
                    self.logger.warning("缺少habit_id参数")
                    return Response(
                        {'error': 'Record not found'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # 更新记录状态
            try:
                record = HabitRecordService.update_record_status(
                    record_id=record.id,
                    new_status=new_status,
                    ai_confidence=ai_confidence,
                    confirmed_by=confirmed_by
                )
                serializer = self.get_serializer(record)
                return Response(serializer.data)
            except ValueError as e:
                self.logger.error(f"更新状态失败: {str(e)}")
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )
        except Exception as e:
            self.logger.exception("更新状态时发生异常")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'])
    def today(self, request):
        """获取今天的所有习惯记录"""
        child_id = request.query_params.get('child')
        if not child_id:
            return Response(
                {'error': '必须指定child参数'},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        records = HabitRecordService.get_today_records(child_id)
        serializer = self.get_serializer(records, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def weekly_summary(self, request):
        """获取周统计数据"""
        child_id = request.query_params.get('child')
        if not child_id:
            return Response(
                {'error': '必须指定child参数'},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        # 获取开始日期，默认为本周一
        start_date = request.query_params.get('start_date', None)
        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            
        # 获取日期范围内的记录
        records = HabitRecordService.get_records_by_date_range(
            child_id=child_id,
            start_date=start_date,
            end_date=start_date + timedelta(days=6) if start_date else None
        )
        
        # 统计数据
        total_count = len(records)
        completed_count = sum(1 for r in records if r.status == 'completed')
        failed_count = sum(1 for r in records if r.status == 'failed')
        executing_count = sum(1 for r in records if r.status == 'executing')
        pending_count = sum(1 for r in records if r.status == 'pending')
        
        return Response({
            'total': total_count,
            'completed': completed_count,
            'failed': failed_count,
            'executing': executing_count,
            'pending': pending_count,
            'completion_rate': round(completed_count / total_count * 100, 2) if total_count > 0 else 0
        })

    @action(detail=False, methods=['get'], url_path='unconfirmed_dates')
    def unconfirmed_dates(self, request):
        """获取待确认的日期列表"""
        child_id = request.query_params.get('child')
        if not child_id:
            return Response(
                {'error': '必须提供child参数'},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        # 获取日期范围参数
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        try:
            if start_date:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            if end_date:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': '日期格式错误，应为YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        # 获取待确认日期列表
        dates = HabitRecordService.get_unconfirmed_dates(
            child_id=child_id,
            start_date=start_date,
            end_date=end_date
        )
        
        return Response(dates)


@api_view(['GET'])
def habit_completions_list(request):
    """GET /api/habit-completions — 查询习惯完成记录（对齐前端 getHabitCompletions 契约）"""
    habit_id = request.query_params.get('habit_id')
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')
    page = int(request.query_params.get('page', 1))
    per_page = int(request.query_params.get('per_page', 20))

    queryset = HabitRecord.objects.all()
    user_children = request.user.children.all()
    queryset = queryset.filter(habit__child__in=user_children)

    if habit_id:
        queryset = queryset.filter(habit_id=habit_id)
    if start_date:
        queryset = queryset.filter(execution_date__gte=start_date)
    if end_date:
        queryset = queryset.filter(execution_date__lte=end_date)

    total = queryset.count()
    offset = (page - 1) * per_page
    records = queryset[offset:offset + per_page]

    results = []
    for r in records:
        results.append({
            'habit_id': r.habit_id,
            'completed': r.status == 'completed',
            'date': r.execution_date.isoformat(),
        })

    return Response({
        'count': total,
        'next': f'?page={page + 1}&per_page={per_page}' if offset + per_page < total else None,
        'previous': f'?page={page - 1}&per_page={per_page}' if page > 1 else None,
        'results': results,
    })

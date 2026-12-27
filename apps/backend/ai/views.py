from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from datetime import datetime
from .models import (
    AiHabitRecognition, 
    AiRecognitionRecord, 
    AiRecognitionImage, 
    AiRuleDefinition, 
    AiRuleExecution
)
from .serializers import (
    AiHabitRecognitionSerializer,
    AiRecognitionRecordSerializer,
    AiRecognitionImageSerializer,
    AiRuleDefinitionSerializer,
    AiRuleExecutionSerializer
)
from .services import AiService, AiRecognitionService, AiRuleService

class AiHabitRecognitionViewSet(viewsets.ModelViewSet):
    """习惯识别配置视图集"""
    serializer_class = AiHabitRecognitionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """
        获取当前用户关联的儿童的所有习惯识别配置
        """
        queryset = AiHabitRecognition.objects.all()
        
        # 获取当前用户关联的儿童
        user_children = self.request.user.children.all()
        queryset = queryset.filter(habit__child__in=user_children)
        
        # 状态过滤
        status = self.request.query_params.get('status')
        if status is not None:
            queryset = queryset.filter(status=status)
            
        # 习惯过滤
        habit_id = self.request.query_params.get('habit')
        if habit_id:
            queryset = queryset.filter(habit_id=habit_id)
            
        return queryset.order_by('-created_at')

class AiRecognitionRecordViewSet(viewsets.ModelViewSet):
    """识别记录视图集"""
    serializer_class = AiRecognitionRecordSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """
        获取当前用户关联的儿童的所有识别记录
        """
        queryset = AiRecognitionRecord.objects.all()
        
        # 获取当前用户关联的儿童
        user_children = self.request.user.children.all()
        queryset = queryset.filter(recognition__habit__child__in=user_children)
        
        # 习惯过滤
        habit_id = self.request.query_params.get('habit')
        if habit_id:
            queryset = queryset.filter(recognition__habit_id=habit_id)
            
        # 日期范围过滤
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        if start_date:
            queryset = queryset.filter(recognition_time__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(recognition_time__date__lte=end_date)
            
        return queryset.order_by('-recognition_time')
        
    @action(detail=False, methods=['post'])
    def recognize_habit(self, request):
        """
        识别习惯
        """
        habit_record_id = request.data.get('habit_record_id')
        image_urls = request.data.get('image_urls', [])
        
        if not habit_record_id:
            return Response(
                {'error': '必须提供habit_record_id'},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        try:
            result = AiService.process_habit_recognition(
                habit_record_id,
                image_urls
            )
            
            return Response({
                'recognition_record': AiRecognitionRecordSerializer(
                    result['recognition_record']
                ).data,
                'rule_executions': AiRuleExecutionSerializer(
                    result['rule_executions'],
                    many=True
                ).data
            })
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

class AiRuleDefinitionViewSet(viewsets.ModelViewSet):
    """规则定义视图集"""
    serializer_class = AiRuleDefinitionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """
        获取当前用户关联的儿童的所有规则定义
        """
        queryset = AiRuleDefinition.objects.all()
        
        # 获取当前用户关联的儿童
        user_children = self.request.user.children.all()
        queryset = queryset.filter(habit__child__in=user_children)
        
        # 状态过滤
        status = self.request.query_params.get('status')
        if status is not None:
            queryset = queryset.filter(status=status)
            
        # 习惯过滤
        habit_id = self.request.query_params.get('habit')
        if habit_id:
            queryset = queryset.filter(habit_id=habit_id)
            
        return queryset.order_by('-created_at')
        
    @action(detail=False, methods=['post'])
    def analyze_rule(self, request):
        """
        分析规则描述
        """
        description = request.data.get('description')
        source = request.data.get('source', 'coupon')
        
        if not description:
            return Response(
                {'error': '必须提供规则描述'},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        try:
            rule_service = AiRuleService()
            result = rule_service.analyze_description(description, source)
            
            return Response({
                'success': True,
                'data': result
            })
            
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class AiRuleExecutionViewSet(viewsets.ModelViewSet):
    """规则执行记录视图集"""
    serializer_class = AiRuleExecutionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """
        获取当前用户关联的儿童的所有规则执行记录
        """
        queryset = AiRuleExecution.objects.all()
        
        # 获取当前用户关联的儿童
        user_children = self.request.user.children.all()
        queryset = queryset.filter(
            recognition_record__recognition__habit__child__in=user_children
        )
        
        # 习惯过滤
        habit_id = self.request.query_params.get('habit')
        if habit_id:
            queryset = queryset.filter(
                recognition_record__recognition__habit_id=habit_id
            )
            
        # 日期范围过滤
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        if start_date:
            queryset = queryset.filter(execution_time__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(execution_time__date__lte=end_date)
            
        return queryset.order_by('-execution_time')

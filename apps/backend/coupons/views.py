from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django.utils import timezone
from users.models import Child
from points.models import PointAccount
import json
import logging

from .models import CouponType, CouponInstance
from .serializers import CouponTypeSerializer, CouponInstanceSerializer


# 获取日志记录器
logger = logging.getLogger('coupons')


class StandardResultsSetPagination(PageNumberPagination):
    """标准分页类"""
    page_size = 50  # 默认每页显示50条数据
    page_size_query_param = 'page_size'
    max_page_size = 100


class CouponTypeViewSet(viewsets.ModelViewSet):
    """卡券类型视图集"""
    queryset = CouponType.objects.all()
    serializer_class = CouponTypeSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        """根据请求参数返回不同的查询集"""
        # 基础查询集，不返回已删除的卡券类型
        queryset = CouponType.objects.exclude(status=3)
        
        # 如果是列表查询，需要指定 child_id
        if self.action == 'list':
            child_id = self.request.query_params.get('child_id')
            if child_id:
                # 获取儿童已兑换的卡券类型ID列表
                redeemed_types = CouponInstance.objects.filter(
                    child_id=child_id
                ).values_list('type_id', flat=True)
                
                # 排除已兑换的卡券类型
                queryset = queryset.exclude(id__in=redeemed_types)
        
        return queryset

    def _analyze_and_save_rule(self, instance, description):
        """分析并保存规则"""
        from ai.services import get_llm_service
        import threading
        
        def analyze_rule():
            try:
                # 调用 LLM 服务解析规则
                service = get_llm_service()
                rule_data = service.analyze_rule(description)
                
                # 将规则数据保存到 effect_rule 字段，确保中文正确显示
                instance.effect_rule = json.dumps(rule_data, ensure_ascii=False)
                instance.save()
                logger.info(f"规则解析成功并保存: {rule_data}")
                
            except Exception as e:
                logger.error(f"规则解析失败: {str(e)}")
                # 即使规则解析失败，也不影响卡券的保存
                pass
        
        # 在新线程中异步执行规则解析
        thread = threading.Thread(target=analyze_rule)
        thread.start()

    def create(self, request, *args, **kwargs):
        """创建卡券类型"""
        logger.info(f'创建卡券类型，接收到的数据: {request.data}')
        try:
            response = super().create(request, *args, **kwargs)
            
            # 获取创建的实例
            instance = self.get_queryset().get(id=response.data['id'])
            
            # 异步解析并保存规则
            self._analyze_and_save_rule(instance, request.data.get('description', ''))
            
            logger.info(f'创建成功，返回数据: {response.data}')
            return response
        except Exception as e:
            logger.error(f'创建失败，错误: {str(e)}')
            raise

    def update(self, request, *args, **kwargs):
        """更新卡券类型"""
        try:
            # 获取更新前的实例
            instance = self.get_object()
            old_description = instance.description
            
            # 获取请求中的描述
            new_description = request.data.get('description', old_description)
            
            # 调用父类的更新方法
            response = super().update(request, *args, **kwargs)
            
            # 只有当描述发生变化时，才重新解析规则
            if new_description != old_description:
                logger.info(f'卡券描述已变更，旧描述: {old_description}, 新描述: {new_description}')
                # 获取更新后的实例
                updated_instance = self.get_object()
                # 异步解析并保存规则
                self._analyze_and_save_rule(updated_instance, new_description)
            else:
                logger.info(f'卡券描述未变更，跳过LLM解析')
            
            return response
        except Exception as e:
            logger.error(f'更新失败，错误: {str(e)}')
            raise

    def partial_update(self, request, *args, **kwargs):
        """部分更新卡券类型"""
        try:
            # 获取更新前的实例
            instance = self.get_object()
            old_description = instance.description
            
            # 获取请求中的描述，如果没有则使用原描述
            new_description = request.data.get('description', old_description)
            
            # 调用父类的部分更新方法
            response = super().partial_update(request, *args, **kwargs)
            
            # 只有当请求包含描述字段且描述发生变化时，才重新解析规则
            if 'description' in request.data and new_description != old_description:
                logger.info(f'卡券描述已变更，旧描述: {old_description}, 新描述: {new_description}')
                # 获取更新后的实例
                updated_instance = self.get_object()
                # 异步解析并保存规则
                self._analyze_and_save_rule(updated_instance, new_description)
            else:
                logger.info(f'卡券描述未变更或未包含在请求中，跳过LLM解析')
            
            return response
        except Exception as e:
            logger.error(f'部分更新失败，错误: {str(e)}')
            raise

    @action(detail=False, methods=['post'])
    def analyze_description(self, request, *args, **kwargs):
        """分析卡券描述"""
        try:
            description = request.data.get('description', '')
            if not description:
                return Response({'error': '描述不能为空'}, status=400)
                
            # 2024-02-09: 从DeepSeek切换到火山引擎，通过LLM_PROVIDER环境变量控制
            from ai.services import get_llm_service
            service = get_llm_service()
            
            # 分析规则
            rule_data = service.analyze_rule(description)
            
            return Response(rule_data)
            
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    def destroy(self, request, *args, **kwargs):
        """删除卡券类型（软删除）"""
        instance = self.get_object()
        instance.status = 3  # 标记为删除状态
        instance.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CouponInstanceViewSet(viewsets.ModelViewSet):
    """卡券实例视图集"""
    serializer_class = CouponInstanceSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        """获取卡券实例查询集"""
        logger.info(f'CouponInstanceViewSet.get_queryset - 请求参数: {self.request.query_params}')
        logger.info(f'CouponInstanceViewSet.get_queryset - action: {self.action}')
        
        # 基础查询集
        queryset = CouponInstance.objects.select_related('type').order_by('-created_at')
        
        # 如果是列表查询，需要指定 child_id
        if self.action == 'list':
            child_id = self.request.query_params.get('child_id')
            logger.info(f'CouponInstanceViewSet.get_queryset - child_id: {child_id}')
            
            if not child_id:
                logger.info(f'CouponInstanceViewSet.get_queryset - 列表查询未指定儿童ID，返回空查询集')
                return CouponInstance.objects.none()
                
            queryset = queryset.filter(child_id=child_id)
            
            # 过滤状态，支持多状态
            status = self.request.query_params.get('status')
            if status:
                logger.info(f'CouponInstanceViewSet.get_queryset - 按状态过滤: {status}')
                status_list = status.split(',')
                queryset = queryset.filter(status__in=status_list)
        
        logger.info(f'CouponInstanceViewSet.get_queryset - 查询结果数量: {queryset.count()}')
        return queryset

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """激活卡券"""
        instance = self.get_object()
        try:
            instance.activate()
            serializer = self.get_serializer(instance)
            return Response(serializer.data)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """完成卡券使用"""
        instance = self.get_object()
        proof_url = request.data.get('proof_url')
        
        try:
            instance.complete(proof_url)
            serializer = self.get_serializer(instance)
            return Response(serializer.data)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def create(self, request, *args, **kwargs):
        """创建卡券实例（兑换卡券）"""
        try:
            # 获取请求数据
            child_id = request.data.get('child_id')
            type_id = request.data.get('type')
            quantity = int(request.data.get('quantity', 1))  # 获取数量，默认为1
            
            # 验证参数
            if not child_id or not type_id:
                return Response({'error': '缺少必要参数'}, status=status.HTTP_400_BAD_REQUEST)
                
            # 获取卡券类型
            try:
                coupon_type = CouponType.objects.get(id=type_id, status=1)
            except CouponType.DoesNotExist:
                return Response({'error': '卡券类型不存在或已停用'}, status=status.HTTP_404_NOT_FOUND)
                
            # 计算所需总积分
            total_points_required = coupon_type.points_required * quantity
            
            # 获取儿童信息和积分账户
            try:
                child = Child.objects.get(id=child_id)
                point_account = PointAccount.objects.get(child=child)
                
                if point_account.available_points < total_points_required:
                    return Response({'error': '积分不足'}, status=status.HTTP_400_BAD_REQUEST)
            except Child.DoesNotExist:
                return Response({'error': '儿童不存在'}, status=status.HTTP_404_NOT_FOUND)
            except PointAccount.DoesNotExist:
                return Response({'error': '积分账户不存在'}, status=status.HTTP_404_NOT_FOUND)
                
            # 创建指定数量的卡券实例
            instances = []
            for _ in range(quantity):
                instance = CouponInstance.objects.create(
                    child_id=child_id,
                    type=coupon_type
                )
                instances.append(instance)
                
            # 扣除积分
            point_account.deduct_points(
                total_points_required,
                'coupon_redeem',
                f'兑换{quantity}张{coupon_type.name}卡券',
                source_id=instances[0].id
            )
            
            # 序列化并返回第一个实例（作为代表）
            serializer = self.get_serializer(instances[0])
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            print('创建卡券实例失败，错误:', str(e))
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def retrieve(self, request, *args, **kwargs):
        """获取单个卡券实例"""
        try:
            # 获取 child_id 参数
            child_id = request.query_params.get('child_id')
            if not child_id:
                return Response({'error': '缺少必要参数 child_id'}, status=status.HTTP_400_BAD_REQUEST)
                
            # 获取卡券实例
            instance = self.get_object()
            
            # 验证卡券是否属于该儿童
            if str(instance.child_id) != str(child_id):
                return Response({'error': '无权访问此卡券'}, status=status.HTTP_403_FORBIDDEN)
                
            serializer = self.get_serializer(instance)
            return Response(serializer.data)
            
        except Exception as e:
            print('获取卡券实例失败，错误:', str(e))
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def active(self, request):
        """获取当前生效的卡券"""
        try:
            # 获取 child_id 参数
            child_id = request.query_params.get('child_id')
            if not child_id:
                return Response({'error': '缺少必要参数 child_id'}, status=status.HTTP_400_BAD_REQUEST)
            
            # 获取当前生效的积分类卡券
            from .models import CouponInstance
            active_coupon = CouponInstance.get_active_point_effect_coupon(child_id)
            
            if not active_coupon:
                return Response({}, status=status.HTTP_200_OK)
            
            serializer = self.get_serializer(active_coupon)
            return Response(serializer.data)
            
        except Exception as e:
            print('获取当前生效卡券失败，错误:', str(e))
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

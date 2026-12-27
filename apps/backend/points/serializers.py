from rest_framework import serializers
from .models import PointAccount, PointTransaction

class PointTransactionSerializer(serializers.ModelSerializer):
    """积分流水序列化器"""
    class Meta:
        model = PointTransaction
        fields = ['id', 'points', 'type', 'source_id', 'description', 'balance', 'created_at']


class PointAccountSerializer(serializers.ModelSerializer):
    """积分账户序列化器"""
    recent_transactions = PointTransactionSerializer(many=True, read_only=True, source='transactions')

    class Meta:
        model = PointAccount
        fields = ['id', 'total_points', 'available_points', 'frozen_points', 'recent_transactions']


class PointsStatisticsSerializer(serializers.Serializer):
    """积分统计序列化器"""
    date = serializers.DateField()
    earned = serializers.IntegerField()  # 当日获得积分
    spent = serializers.IntegerField()   # 当日消费积分
    balance = serializers.IntegerField() # 当日结余

class PointsStatisticsSummarySerializer(serializers.Serializer):
    """积分统计汇总序列化器"""
    daily_points = PointsStatisticsSerializer(many=True)
    summary = serializers.DictField(
        child=serializers.IntegerField(),
        default={'total_earned': 0, 'total_spent': 0, 'current_balance': 0}
    )

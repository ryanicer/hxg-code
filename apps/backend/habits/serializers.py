from rest_framework import serializers
from .models import Habit, HabitRecord
from users.models.child import Child

class HabitSerializer(serializers.ModelSerializer):
    child_nickname = serializers.CharField(source='child.nickname', read_only=True)
    custom_days = serializers.ListField(child=serializers.IntegerField(min_value=1, max_value=7), required=False, write_only=True)
    ai_confidence = serializers.FloatField(read_only=True)
    record_id = serializers.IntegerField(read_only=True)
    record_status = serializers.CharField(read_only=True)
    
    class Meta:
        model = Habit
        fields = ['id', 'child', 'child_nickname', 'name', 'description', 'category', 
                 'points', 'start_time', 'end_time', 'repeat_type', 'repeat_detail', 
                 'status', 'created_at', 'updated_at', 'custom_days', 'ai_confidence',
                 'record_id', 'record_status']
        read_only_fields = ['created_at', 'updated_at', 'ai_confidence', 'record_id', 'record_status']

    def validate(self, data):
        if data.get('repeat_type') == 'custom':
            custom_days = data.get('custom_days', [])
            if not custom_days:
                raise serializers.ValidationError({"custom_days": "自定义重复类型必须提供重复详情"})
            # 将 custom_days 赋值给 repeat_detail
            data['repeat_detail'] = sorted(custom_days)
        
        # 验证时间范围
        if data.get('start_time'):
            start_hour = data['start_time'].hour
            if start_hour < 5:
                raise serializers.ValidationError({"start_time": "开始时间不能早于5:00"})
        
        if data.get('end_time'):
            end_hour = data['end_time'].hour
            if end_hour > 23:
                raise serializers.ValidationError({"end_time": "结束时间不能晚于23:00"})
            
            # 验证结束时间必须晚于开始时间
            if data.get('start_time') and data['end_time'] <= data['start_time']:
                raise serializers.ValidationError({"end_time": "结束时间必须晚于开始时间"})
        
        return data

    def validate_repeat_detail(self, value):
        if value and not isinstance(value, list):
            raise serializers.ValidationError("重复详情必须是列表格式")
        if value:
            for day in value:
                if not isinstance(day, int) or day < 1 or day > 7:
                    raise serializers.ValidationError("重复详情必须是1-7的数字列表")
        return value

    def create(self, validated_data):
        # 移除 custom_days 字段，因为它不是模型的字段
        custom_days = validated_data.pop('custom_days', None)
        # 如果是自定义重复类型，将 custom_days 赋值给 repeat_detail
        if validated_data.get('repeat_type') == 'custom' and custom_days:
            validated_data['repeat_detail'] = sorted(custom_days)
        return super().create(validated_data)

class HabitRecordSerializer(serializers.ModelSerializer):
    habit_name = serializers.CharField(source='habit.name', read_only=True)
    child_nickname = serializers.CharField(source='habit.child.nickname', read_only=True)
    
    class Meta:
        model = HabitRecord
        fields = ['id', 'habit', 'habit_name', 'child_nickname', 'execution_date', 
                 'start_time', 'end_time', 'status', 'ai_confidence', 
                 'confirmed_by', 'created_at']
        read_only_fields = ['created_at']
        extra_kwargs = {
            'execution_date': {'required': True},
            'start_time': {'required': True},
            'end_time': {'required': True},
            'status': {'required': True},
            'habit': {'required': True}
        }

    def validate(self, data):
        # 验证结束时间必须晚于开始时间
        if data.get('end_time') and data.get('start_time'):
            if data['end_time'] < data['start_time']:
                raise serializers.ValidationError("结束时间不能早于开始时间")

        # 验证状态值
        if data.get('status') and data['status'] not in ['pending', 'executing', 'completed', 'failed']:
            raise serializers.ValidationError("无效的状态值")

        return data

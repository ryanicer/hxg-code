from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import PointAccount, PointTransaction
from coupons.models import CouponInstance
import logging

# 使用专门的积分日志记录器
logger = logging.getLogger('points')

class PointService:
    @staticmethod
    def ensure_account(child):
        """
        确保儿童有积分账户，如果没有则创建
        
        Args:
            child: 儿童实例
            
        Returns:
            PointAccount: 积分账户实例
        """
        account, created = PointAccount.objects.get_or_create(
            child=child,
            defaults={
                'total_points': 0,
                'available_points': 0,
                'frozen_points': 0
            }
        )
        if created:
            logger.info(f"为儿童创建积分账户: child_id={child.id}")
        return account

    @staticmethod
    def add_points_for_habit(habit_record):
        """
        为完成习惯添加积分，包括基础积分和卡券加成
        
        Args:
            habit_record: 习惯执行记录实例
            
        Returns:
            bool: 是否成功添加积分
            
        Raises:
            ValidationError: 当积分账户数据验证失败时
            ValueError: 当积分计算或更新失败时
        """
        logger.info(f"========== 开始添加习惯积分 ==========\n习惯记录原始数据: {habit_record.__dict__}")
        logger.info(f"习惯记录信息: id={habit_record.id}, 习惯名称={habit_record.habit.name}, 基础积分={habit_record.habit.points}, 执行日期={habit_record.execution_date}, 开始时间={habit_record.start_time}, 结束时间={habit_record.end_time}, 状态={habit_record.status}")

        # 使用事务确保数据一致性
        with transaction.atomic():
            # 1. 获取积分账户
            try:
                account = PointAccount.objects.select_for_update().get(child=habit_record.habit.child)
            except PointAccount.DoesNotExist:
                account = PointService.ensure_account(habit_record.habit.child)
                
            logger.info(f"当前账户状态: id={account.id}, child_id={account.child.id}, 总积分={account.total_points}, 可用积分={account.available_points}")

            # 2. 计算基础积分
            base_points = habit_record.habit.points
            if not isinstance(base_points, (int, float)) or base_points < 0:
                logger.error(f"基础积分无效: {base_points}，类型: {type(base_points)}")
                raise ValueError(f"基础积分必须是非负数: {base_points}")
            logger.info(f"基础积分: {base_points}")

            # 3. 查找生效的积分卡
            active_coupon = None
            bonus_points = 0
            now = timezone.now()
            
            try:
                active_coupon = CouponInstance.objects.get(
                    child=habit_record.habit.child,
                    status='active',
                    type__type='point_effect',
                    start_time__lte=now,
                    end_time__gte=now
                )
                logger.info(f"找到生效的积分卡: id={active_coupon.id}, 类型={active_coupon.type.name}")
                
                # 4. 计算加成积分
                if active_coupon:
                    try:
                        total_with_bonus = active_coupon.type.calculate_points(base_points, habit_date=habit_record.start_time)
                        if not isinstance(total_with_bonus, (int, float)) or total_with_bonus < base_points:
                            logger.error(f"加成后积分计算错误: {total_with_bonus}，类型: {type(total_with_bonus)}")
                            raise ValueError(f"加成后积分必须大于等于基础积分: {total_with_bonus} < {base_points}")
                        bonus_points = total_with_bonus - base_points
                        logger.info(f"计算加成积分: 基础积分={base_points}, 加成后总积分={total_with_bonus}, 加成部分={bonus_points}")
                    except Exception as e:
                        logger.error(f"计算加成积分时发生错误: {str(e)}")
                        raise ValueError(f"计算加成积分失败: {str(e)}")
            except CouponInstance.DoesNotExist:
                logger.info("未找到生效的积分卡")
            
            # 5. 计算总积分
            total_points = base_points + bonus_points
            logger.info(f"最终积分: 基础={base_points}, 加成={bonus_points}, 总计={total_points}")
            
            # 6. 记录基础积分交易
            initial_balance = account.total_points  # 记录初始余额
            base_transaction = PointTransaction.objects.create(
                account=account,
                points=base_points,
                type='habit_complete',
                source_id=habit_record.id,
                description=f'完成习惯：{habit_record.habit.name}',
                balance=initial_balance + base_points  # 初始余额 + 这笔交易的积分
            )
            logger.info(f"记录基础积分: transaction_id={base_transaction.id}, points={base_points}, balance={base_transaction.balance}")
            
            # 7. 记录加成积分交易（如果有）
            if active_coupon and bonus_points > 0:
                current_balance = initial_balance + base_points  # 使用初始余额 + 基础积分
                bonus_transaction = PointTransaction.objects.create(
                    account=account,
                    points=bonus_points,
                    type='coupon_effect',
                    source_id=active_coupon.id,
                    description=f'使用{active_coupon.type.name}：{habit_record.habit.name} +{bonus_points}积分',
                    balance=current_balance + bonus_points  # 当前余额 + 这笔交易的积分
                )
                logger.info(f"记录加成积分: transaction_id={bonus_transaction.id}, points={bonus_points}, balance={bonus_transaction.balance}")
            
            # 8. 更新账户总积分（使用初始余额）
            try:
                account.total_points = initial_balance + total_points
                account.available_points = initial_balance + total_points
                # 验证账户数据
                account.clean()
                account.save()
                logger.info(f"账户积分更新: 总积分 {initial_balance}->{account.total_points}, 可用积分 {initial_balance}->{account.available_points}")
            except Exception as e:
                logger.error(f"更新账户积分时发生错误: initial_balance={initial_balance}, total_points={total_points}, error={str(e)}")
                raise ValueError(f"更新账户积分失败: {str(e)}")
            
            logger.info("========== 积分添加完成 ==========")
            return True

    @staticmethod
    def use_points(child_id, points, usage_type, source_id, description):
        """
        使用积分（如兑换卡券、奖品等）
        
        Args:
            child_id: 儿童ID
            points: 使用的积分数量（正数）
            usage_type: 使用类型（coupon_redeem等）
            source_id: 关联ID
            description: 使用描述
            
        Returns:
            bool: 是否成功使用积分
            
        Raises:
            ValidationError: 当积分不足或账户数据验证失败时
        """
        logger.info(f"开始使用积分: child_id={child_id}, points={points}")
        
        if points <= 0:
            raise ValueError("使用的积分数量必须大于0")
            
        try:
            with transaction.atomic():
                # 获取并锁定账户
                account = PointAccount.objects.select_for_update().get(child_id=child_id)
                
                # 检查积分是否足够
                if account.available_points < points:
                    raise ValidationError("可用积分不足")
                
                # 扣减积分
                account.total_points -= points
                account.available_points -= points
                # 验证账户数据
                account.clean()
                account.save()
                
                # 记录使用明细
                PointTransaction.objects.create(
                    account=account,
                    points=-points,  # 使用积分记为负数
                    type=usage_type,
                    source_id=source_id,
                    description=description,
                    balance=account.total_points
                )
                
                logger.info(f"积分使用成功: account_id={account.id}, points={points}")
                return True
                
        except Exception as e:
            logger.error(f"使用积分失败: {str(e)}")
            raise
    
    @staticmethod
    def freeze_points(child_id, points, source_id, description):
        """
        冻结积分（如兑换等待确认）
        
        Args:
            child_id: 儿童ID
            points: 冻结的积分数量（正数）
            source_id: 关联ID
            description: 冻结描述
            
        Raises:
            ValidationError: 当积分不足或账户数据验证失败时
        """
        logger.info(f"开始冻结积分: child_id={child_id}, points={points}")
        
        if points <= 0:
            raise ValueError("冻结的积分数量必须大于0")
            
        try:
            with transaction.atomic():
                account = PointAccount.objects.select_for_update().get(child_id=child_id)
                
                if account.available_points < points:
                    raise ValidationError("可用积分不足")
                    
                # 更新账户积分
                account.available_points -= points
                account.frozen_points += points
                # 验证账户数据
                account.clean()
                account.save()
                
                # 记录冻结明细
                PointTransaction.objects.create(
                    account=account,
                    points=0,  # 冻结不改变总积分
                    type='points_freeze',
                    source_id=source_id,
                    description=description,
                    balance=account.total_points
                )
                
                logger.info(f"积分冻结成功: account_id={account.id}, points={points}")
                
        except Exception as e:
            logger.error(f"冻结积分失败: {str(e)}")
            raise
    
    @staticmethod
    def _calculate_coupon_bonus(base_points, coupon):
        """
        计算卡券加成积分
        
        Args:
            base_points: 基础积分
            coupon: 卡券实例
            
        Returns:
            int: 加成积分数量
        """
        # TODO: 根据卡券的具体规则计算加成
        # 这里暂时简单实现，假设所有积分卡券都是双倍积分
        return base_points

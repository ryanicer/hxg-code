from django.test import TestCase
from django.db import transaction
from points.models import PointAccount, PointTransaction
from users.models import Child, UserParent

class TransactionTest(TestCase):
    def setUp(self):
        # 创建一个家长
        self.parent = UserParent.objects.create(
            phone='13800000000',
            password='test123',
            nickname='测试家长'
        )
        # 创建一个孩子
        self.child = Child.objects.create(
            parent=self.parent,
            nickname="Test Child",
            gender=1
        )
        # 创建积分账户
        self.account = PointAccount.objects.create(
            child=self.child,
            total_points=100,
            available_points=100
        )
    
    def test_transaction_balance(self):
        """测试在事务中更新账户和创建交易记录"""
        print("\n=== 测试1：基本事务操作 ===")
        with transaction.atomic():
            # 1. 获取账户
            account = PointAccount.objects.select_for_update().get(id=self.account.id)
            initial_balance = account.total_points
            print(f"初始账户状态: {initial_balance}")
            
            # 2. 更新账户
            points_to_add = 50
            account.total_points += points_to_add
            account.available_points += points_to_add
            account.save()
            print(f"更新后账户状态: {account.total_points}")
            
            # 3. 创建交易记录
            tx = PointTransaction.objects.create(
                account=account,
                points=points_to_add,
                type='test',
                description='测试交易',
                balance=initial_balance + points_to_add  # 使用交易前余额 + 本次积分
            )
            print(f"交易记录: points={tx.points}, balance={tx.balance}")
    
    def test_multiple_transactions(self):
        """测试多次更新账户和创建交易记录"""
        print("\n=== 测试2：多次更新 ===")
        with transaction.atomic():
            # 第一次更新
            account = PointAccount.objects.select_for_update().get(id=self.account.id)
            initial_balance = account.total_points
            print(f"初始账户状态: {initial_balance}")
            
            # 第一笔交易
            points1 = 30
            account.total_points += points1
            account.available_points += points1
            account.save()
            
            tx1 = PointTransaction.objects.create(
                account=account,
                points=points1,
                type='test1',
                description='测试交易1',
                balance=initial_balance + points1  # 初始余额 + 第一笔积分
            )
            print(f"第一笔交易: points={points1}, balance={tx1.balance}")
            
            # 第二笔交易
            points2 = 20
            current_balance = account.total_points  # 第一笔交易后的余额
            account.total_points += points2
            account.available_points += points2
            account.save()
            
            tx2 = PointTransaction.objects.create(
                account=account,
                points=points2,
                type='test2',
                description='测试交易2',
                balance=current_balance + points2  # 当前余额 + 第二笔积分
            )
            print(f"第二笔交易: points={points2}, balance={tx2.balance}")
            
            print(f"最终账户状态: {account.total_points}")

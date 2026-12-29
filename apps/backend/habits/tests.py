from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.utils import timezone
from datetime import datetime, timedelta
from django.contrib.auth import get_user_model

from .models import Habit, HabitRecord
from users.models.child import Child

UserParent = get_user_model()


class HabitRouteOrderTestCase(TestCase):
    """HXG-23: 验证 routes 注册顺序修复后 records 列表端点可达"""

    def setUp(self):
        self.user = UserParent.objects.create_user(
            phone='13800000010',
            password='password123'
        )
        self.child = Child.objects.create(
            parent=self.user,
            nickname='测试儿童'
        )
        self.habit = Habit.objects.create(
            child=self.child,
            name='阅读',
            category='学习',
            points=10,
            start_time=datetime.strptime('07:00', '%H:%M').time(),
            end_time=datetime.strptime('08:00', '%H:%M').time(),
            repeat_type='daily',
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_records_list_endpoint_reachable(self):
        """GET /api/habits/records/ 应返回 200 而非 404（路由遮蔽修复）"""
        url = '/api/habits/records/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_records_list_endpoint_not_shadowed_by_detail(self):
        """records 不应被 HabitViewSet 的 detail 路由吞掉"""
        url = '/api/habits/records/'
        response = self.client.get(url)
        self.assertNotEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class HabitCompleteActionTestCase(TestCase):
    """HXG-23: 验证 POST /api/habits/{id}/complete 契约对齐"""

    def setUp(self):
        self.user = UserParent.objects.create_user(
            phone='13800000011',
            password='password123'
        )
        self.child = Child.objects.create(
            parent=self.user,
            nickname='测试儿童'
        )
        self.habit = Habit.objects.create(
            child=self.child,
            name='运动',
            category='健康',
            points=5,
            start_time=datetime.strptime('06:00', '%H:%M').time(),
            end_time=datetime.strptime('07:00', '%H:%M').time(),
            repeat_type='daily',
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_complete_habit_post(self):
        """POST /api/habits/{id}/complete 应返回 200 并创建记录"""
        url = f'/api/habits/{self.habit.id}/complete/'
        response = self.client.post(url, {'completed': True}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['habit_id'], self.habit.id)
        self.assertTrue(response.data['completed'])

        record = HabitRecord.objects.filter(habit=self.habit).first()
        self.assertIsNotNone(record)
        self.assertEqual(record.status, 'completed')

    def test_complete_habit_toggle_incomplete(self):
        """再次 complete completed=False 应更新记录状态"""
        url = f'/api/habits/{self.habit.id}/complete/'
        self.client.post(url, {'completed': True}, format='json')
        response = self.client.post(url, {'completed': False}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['completed'])

        record = HabitRecord.objects.filter(habit=self.habit).first()
        self.assertEqual(record.status, 'pending')


class HabitCompletionsEndpointTestCase(TestCase):
    """HXG-23: 验证 GET /api/habit-completions 契约对齐"""

    def setUp(self):
        self.user = UserParent.objects.create_user(
            phone='13800000012',
            password='password123'
        )
        self.child = Child.objects.create(
            parent=self.user,
            nickname='测试儿童'
        )
        self.habit = Habit.objects.create(
            child=self.child,
            name='阅读',
            category='学习',
            points=10,
            start_time=datetime.strptime('07:00', '%H:%M').time(),
            end_time=datetime.strptime('08:00', '%H:%M').time(),
            repeat_type='daily',
        )
        today = timezone.now().date()
        HabitRecord.objects.create(
            habit=self.habit,
            execution_date=today,
            start_time=timezone.now(),
            end_time=timezone.now(),
            status='completed',
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_habit_completions_list(self):
        """GET /api/habit-completions 应返回 200 且包含 results"""
        url = '/api/habit-completions/'
        response = self.client.get(url, {'habit_id': self.habit.id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        self.assertGreater(len(response.data['results']), 0)
        self.assertEqual(response.data['results'][0]['habit_id'], self.habit.id)
        self.assertTrue(response.data['results'][0]['completed'])

    def test_habit_completions_with_date_range(self):
        """GET /api/habit-completions 支持 start_date/end_date 过滤"""
        url = '/api/habit-completions/'
        response = self.client.get(url, {
            'habit_id': self.habit.id,
            'start_date': '2020-01-01',
            'end_date': '2030-12-31',
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreater(len(response.data['results']), 0)

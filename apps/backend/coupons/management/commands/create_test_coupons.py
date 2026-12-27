from django.core.management.base import BaseCommand
from coupons.models import CouponType

class Command(BaseCommand):
    help = '创建测试卡券'

    def handle(self, *args, **options):
        # 创建积分类卡券
        point_effect_coupons = [
            {
                'name': '加速卡',
                'description': '使用后24小时内获得的积分翻倍',
                'type': 'point_effect',
                'points_required': 20,
                'effect_rule': {
                    'time_condition': {
                        'type': 'period',
                        'duration': '24h'
                    },
                    'formula': 'points * 2'
                },
                'validity_days': 7,
                'icon': '/image/coupon/speed.png'
            },
            {
                'name': '超级加速卡',
                'description': '连续7天完成所有习惯后，获得双倍积分奖励',
                'type': 'point_effect',
                'points_required': 50,
                'effect_rule': {
                    'time_condition': {
                        'type': 'days',
                        'days': 7
                    },
                    'formula': 'points * 2'
                },
                'validity_days': 30,
                'icon': '/image/coupon/super_speed.png'
            }
        ]

        # 创建奖励类卡券
        reward_coupons = [
            {
                'name': '零食卡',
                'description': '可兑换30元以内的零食',
                'type': 'reward',
                'points_required': 30,
                'effect_rule': {
                    'value_limit': 30,
                    'category': 'snack'
                },
                'validity_days': 30,
                'icon': '/image/coupon/snack.png'
            },
            {
                'name': '玩具卡',
                'description': '可兑换100元以内的玩具',
                'type': 'reward',
                'points_required': 100,
                'effect_rule': {
                    'value_limit': 100,
                    'category': 'toy'
                },
                'validity_days': 30,
                'icon': '/image/coupon/toy.png'
            },
            {
                'name': '游戏时间卡',
                'description': '可以额外获得30分钟的游戏时间',
                'type': 'reward',
                'points_required': 50,
                'effect_rule': {
                    'duration': 30,
                    'category': 'game_time'
                },
                'validity_days': 7,
                'icon': '/image/coupon/game.png'
            }
        ]

        # 创建所有卡券
        for coupon_data in point_effect_coupons + reward_coupons:
            CouponType.objects.get_or_create(
                name=coupon_data['name'],
                defaults=coupon_data
            )
            self.stdout.write(f"创建卡券: {coupon_data['name']}")

        self.stdout.write(self.style.SUCCESS('成功创建测试卡券'))

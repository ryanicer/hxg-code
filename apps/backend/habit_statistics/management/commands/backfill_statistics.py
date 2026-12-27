from django.core.management.base import BaseCommand
from habit_statistics.services import StatisticsService
from users.models import Child

class Command(BaseCommand):
    help = '补跑统计数据和报告生成任务'

    def add_arguments(self, parser):
        parser.add_argument(
            '--child_id',
            type=int,
            help='指定儿童ID，如不指定则处理所有儿童'
        )

    def handle(self, *args, **options):
        child_id = options.get('child_id')
        
        self.stdout.write(self.style.SUCCESS('开始补跑统计数据和报告'))
        
        # 获取需要处理的儿童列表
        if child_id:
            children = Child.objects.filter(id=child_id, deleted_at=None)
            if not children.exists():
                self.stdout.write(self.style.ERROR(f'未找到ID为{child_id}的儿童'))
                return
        else:
            children = Child.objects.filter(deleted_at=None)
        
        self.stdout.write(self.style.SUCCESS(f'找到{children.count()}个儿童需要处理'))
        
        # 为每个儿童生成报告
        for child in children:
            try:
                # 生成周报告
                self.stdout.write(f'为儿童[{child.id}]{child.nickname}生成周报告')
                self.stdout.write(f'开始生成儿童统计数据...')
                
                # 尝试生成儿童统计数据
                try:
                    child_stats = StatisticsService.generate_child_statistics(
                        child_id=child.id,
                        period_type='weekly'
                    )
                    self.stdout.write(self.style.SUCCESS(f'儿童统计数据生成成功: {child_stats.id if hasattr(child_stats, "id") else "无ID"}'))
                    self.stdout.write(f'儿童统计数据详情: 完成率={child_stats.overall_completion_rate}, 变化率={child_stats.change_rate}')
                    self.stdout.write(f'最佳习惯: {child_stats.best_habit.name if child_stats.best_habit else "无"}')
                    self.stdout.write(f'需关注习惯: {child_stats.concern_habit.name if child_stats.concern_habit else "无"}')
                    self.stdout.write(f'突破习惯: {child_stats.breakthrough_habit.name if child_stats.breakthrough_habit else "无"}')
                    
                    # 检查recommendations字段的类型
                    self.stdout.write(f'建议类型: {type(child_stats.recommendations).__name__}')
                    if isinstance(child_stats.recommendations, str):
                        self.stdout.write(f'建议内容前50个字符: {child_stats.recommendations[:50]}...')
                    else:
                        self.stdout.write(f'建议内容非字符串: {str(child_stats.recommendations)[:100]}')
                    
                    # 检查habits_comparison_data字段的类型
                    self.stdout.write(f'习惯对比数据类型: {type(child_stats.habits_comparison_data).__name__}')
                    if isinstance(child_stats.habits_comparison_data, list):
                        self.stdout.write(f'习惯对比数据条目数: {len(child_stats.habits_comparison_data)}')
                        if child_stats.habits_comparison_data:
                            self.stdout.write(f'第一条习惯对比数据: {str(child_stats.habits_comparison_data[0])[:100]}')
                    else:
                        self.stdout.write(f'习惯对比数据非列表: {str(child_stats.habits_comparison_data)[:100]}')
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'生成儿童统计数据失败: {str(e)}'))
                    import traceback
                    self.stdout.write(self.style.ERROR(f'错误详情: {traceback.format_exc()}'))
                    continue
                
                self.stdout.write(f'开始生成统计报告...')
                weekly_report = StatisticsService.generate_statistics_report(
                    child_id=child.id,
                    report_type='weekly'
                )
                self.stdout.write(self.style.SUCCESS(f'周报告生成成功: {weekly_report.id}'))
                
                # 生成月报告
                self.stdout.write(f'为儿童[{child.id}]{child.nickname}生成月报告')
                monthly_report = StatisticsService.generate_statistics_report(
                    child_id=child.id,
                    report_type='monthly'
                )
                self.stdout.write(self.style.SUCCESS(f'月报告生成成功: {monthly_report.id}'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'为儿童[{child.id}]{child.nickname}生成报告失败: {str(e)}'))
                import traceback
                self.stdout.write(self.style.ERROR(f'错误详情: {traceback.format_exc()}'))
        
        self.stdout.write(self.style.SUCCESS('补跑统计数据和报告完成'))

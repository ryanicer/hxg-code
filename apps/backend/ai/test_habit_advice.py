"""
测试习惯建议生成服务
"""
import os
import sys
import json
import django
import logging

# 设置日志级别
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

# 设置Django环境
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hxg_backend.settings')
django.setup()

from ai.habit_advice_service import HabitAdviceService

def test_habit_advice_service():
    """测试习惯建议生成服务"""
    print("开始测试习惯建议生成服务...")
    
    # 创建服务实例
    try:
        service = HabitAdviceService()
        print("服务实例创建成功")
    except Exception as e:
        print(f"服务实例创建失败: {str(e)}")
        return
    
    # 准备测试数据
    test_data = {
        'overall_completion_rate': 85.5,
        'change_rate': 5.2,
        'best_habit': {
            'name': '每天阅读30分钟',
            'completion_rate': 95.0
        },
        'concern_habit': {
            'name': '早睡早起',
            'completion_rate': 60.0
        },
        'breakthrough_habit': {
            'name': '整理房间',
            'improvement': 15.0
        }
    }
    
    # 测试生成建议
    try:
        recommendations = service.generate_habit_advice(
            child_name="小明",
            stats_data=test_data,
            period_type="weekly"
        )
        
        print(f"\n成功生成{len(recommendations)}条建议:")
        
        # 逐条打印建议，避免JSON格式化问题
        for i, rec in enumerate(recommendations, 1):
            print(f"\n建议 {i}:")
            print(f"类型: {rec.get('type', '未知')}")
            print(f"内容: {rec.get('content', '无内容')}")
        
        # 保存结果到文件，方便查看
        with open('habit_advice_test_result.json', 'w', encoding='utf-8') as f:
            json.dump(recommendations, f, ensure_ascii=False, indent=2)
        print("\n结果已保存到 habit_advice_test_result.json 文件")
        
    except Exception as e:
        print(f"生成建议失败: {str(e)}")

if __name__ == "__main__":
    test_habit_advice_service()

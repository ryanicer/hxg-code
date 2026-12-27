from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('habits', '0001_initial'),
    ]

    operations = [
        # 修改模型选项
        migrations.AlterModelOptions(
            name='habitrecord',
            options={
                'ordering': ['-execution_date', '-start_time'],
                'verbose_name': '习惯执行记录',
                'verbose_name_plural': '习惯执行记录',
            },
        ),

        # 清空现有数据
        migrations.RunSQL(
            # Forward SQL
            """
            TRUNCATE TABLE habit_records CASCADE;
            """,
            # Reverse SQL
            """
            -- No reverse operation needed
            """
        ),

        # 删除旧的索引
        migrations.RemoveIndex(
            model_name='habitrecord',
            name='habit_recor_habit_i_727ae2_idx',
        ),
        migrations.RemoveIndex(
            model_name='habitrecord',
            name='habit_recor_status_1a27a0_idx',
        ),

        # 修改字段属性
        migrations.AlterField(
            model_name='habitrecord',
            name='execution_date',
            field=models.DateField(null=False, verbose_name='执行日期'),
        ),
        migrations.AlterField(
            model_name='habitrecord',
            name='start_time',
            field=models.DateTimeField(null=False, verbose_name='开始时间'),
        ),
        migrations.AlterField(
            model_name='habitrecord',
            name='end_time',
            field=models.DateTimeField(null=False, verbose_name='结束时间'),
        ),
        migrations.AlterField(
            model_name='habitrecord',
            name='status',
            field=models.CharField(max_length=20, null=False, choices=[
                ('pending', '待执行'),
                ('executing', '执行中'),
                ('completed', '已完成'),
                ('failed', '未完成')
            ], verbose_name='状态'),
        ),
        migrations.AlterField(
            model_name='habitrecord',
            name='ai_confidence',
            field=models.FloatField(null=True, blank=True, verbose_name='AI判定置信度'),
        ),
        migrations.AlterField(
            model_name='habitrecord',
            name='confirmed_by',
            field=models.CharField(max_length=20, null=True, blank=True, choices=[
                ('AI', 'AI确认'),
                ('parent', '家长确认')
            ], verbose_name='确认方式'),
        ),
        migrations.AlterField(
            model_name='habitrecord',
            name='habit',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='records',
                to='habits.habit',
                verbose_name='习惯'
            ),
        ),

        # 添加新的索引
        migrations.RunSQL(
            """
            CREATE INDEX idx_habit_records_execution_date ON habit_records(execution_date);
            CREATE INDEX idx_habit_records_status ON habit_records(status);
            CREATE INDEX idx_habit_records_habit_id ON habit_records(habit_id);
            """,
            # Reverse SQL - 删除索引
            """
            DROP INDEX IF EXISTS idx_habit_records_execution_date;
            DROP INDEX IF EXISTS idx_habit_records_status;
            DROP INDEX IF EXISTS idx_habit_records_habit_id;
            """
        ),
    ]

from django.contrib import admin
from .models import ChildStatistics, HabitStatistics, StatisticsReport

# Register your models here.

@admin.register(ChildStatistics)
class ChildStatisticsAdmin(admin.ModelAdmin):
    list_display = ('id', 'child', 'period_type', 'start_date', 'end_date', 'overall_completion_rate', 'star_rating', 'created_at')
    list_filter = ('period_type', 'star_rating', 'is_deleted')
    search_fields = ('child__nickname',)
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at', 'updated_at')

@admin.register(HabitStatistics)
class HabitStatisticsAdmin(admin.ModelAdmin):
    list_display = ('id', 'habit', 'child', 'period_type', 'start_date', 'end_date', 'completion_rate', 'created_at')
    list_filter = ('period_type', 'is_deleted')
    search_fields = ('habit__name', 'child__nickname')
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at', 'updated_at')

@admin.register(StatisticsReport)
class StatisticsReportAdmin(admin.ModelAdmin):
    list_display = ('id', 'child', 'report_type', 'period_start', 'period_end', 'is_read', 'created_at')
    list_filter = ('report_type', 'is_read', 'is_deleted')
    search_fields = ('child__nickname',)
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at', 'updated_at')

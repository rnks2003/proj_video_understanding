from django.contrib import admin
from .models import VideoAnalysis


@admin.register(VideoAnalysis)
class VideoAnalysisAdmin(admin.ModelAdmin):
    list_display = ['video_id', 'status', 'created_at', 'active_pixels_count', 'graph_edges_count']
    list_filter = ['status', 'created_at']
    search_fields = ['video_id']
    readonly_fields = ['created_at', 'updated_at', 'completed_at']

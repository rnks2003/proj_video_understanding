from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('upload/', views.upload_video, name='upload_video'),
    path('analysis/<str:video_id>/', views.analysis_detail, name='analysis_detail'),
    path('analysis/<str:video_id>/run/', views.run_pipeline, name='run_pipeline'),
    path('analysis/<str:video_id>/status/', views.analysis_status, name='analysis_status'),
    path('analysis/<str:video_id>/delete/', views.delete_analysis, name='delete_analysis'),
]

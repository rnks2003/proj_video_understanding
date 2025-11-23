from django.db import models
from django.utils import timezone


class VideoAnalysis(models.Model):
    STATUS_CHOICES = [
        ('uploaded', 'Uploaded'),
        ('ingesting', 'Ingesting Video'),
        ('computing_diff', 'Computing Differences'),
        ('computing_fft', 'Computing FFT Features'),
        ('selecting_pixels', 'Selecting Active Pixels'),
        ('building_pca', 'Building PCA Features'),
        ('building_graph', 'Building Graph'),
        ('exporting', 'Exporting to Neo4j'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    video_id = models.CharField(max_length=100, unique=True)
    video_file = models.FileField(upload_to='videos/')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='uploaded')
    
    # Pipeline parameters
    percent_active = models.FloatField(default=1.0)
    pca_dim = models.IntegerField(default=16)
    k_neighbors = models.IntegerField(default=10)
    
    # Metadata
    fps = models.FloatField(null=True, blank=True)
    width = models.IntegerField(null=True, blank=True)
    height = models.IntegerField(null=True, blank=True)
    total_frames = models.IntegerField(null=True, blank=True)
    
    # Results
    active_pixels_count = models.IntegerField(null=True, blank=True)
    graph_edges_count = models.IntegerField(null=True, blank=True)
    pca_explained_variance = models.FloatField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Error tracking
    error_message = models.TextField(blank=True)
    
    # Neo4j integration
    neo4j_imported = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.video_id} - {self.status}"
    
    def get_output_dir(self):
        from django.conf import settings
        return settings.PIPELINE_OUTPUT_DIR / self.video_id

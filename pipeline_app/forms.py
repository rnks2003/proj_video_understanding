from django import forms
from .models import VideoAnalysis
import uuid


class VideoUploadForm(forms.ModelForm):
    class Meta:
        model = VideoAnalysis
        fields = ['video_file', 'percent_active', 'pca_dim', 'k_neighbors']
        widgets = {
            'percent_active': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.1',
                'min': '0.01',
                'max': '100'
            }),
            'pca_dim': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '2',
                'max': '128'
            }),
            'k_neighbors': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'max': '100'
            }),
            'video_file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'video/*'
            })
        }
        labels = {
            'video_file': 'Video File',
            'percent_active': 'Active Pixels (%)',
            'pca_dim': 'PCA Dimensions',
            'k_neighbors': 'K Neighbors'
        }
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.video_id:
            instance.video_id = f"VID_{uuid.uuid4().hex[:8]}"
        if commit:
            instance.save()
        return instance

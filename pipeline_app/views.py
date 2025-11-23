from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .models import VideoAnalysis
from .forms import VideoUploadForm
import threading


def index(request):
    """Home page with list of analyses."""
    analyses = VideoAnalysis.objects.all()
    return render(request, 'pipeline_app/index.html', {'analyses': analyses})


def upload_video(request):
    """Upload video and create analysis."""
    if request.method == 'POST':
        form = VideoUploadForm(request.POST, request.FILES)
        if form.is_valid():
            analysis = form.save()
            return redirect('index')
    else:
        form = VideoUploadForm()
    
    return render(request, 'pipeline_app/upload.html', {'form': form})


def analysis_detail(request, video_id):
    """View analysis details and visualizations."""
    analysis = get_object_or_404(VideoAnalysis, video_id=video_id)
    
    # Check which visualizations exist
    viz_dir = analysis.get_output_dir() / "visualizations"
    visualizations = {}
    
    if viz_dir.exists():
        viz_files = ['frames', 'diff', 'activity', 'active_pixels', 'pca', 'graph']
        for viz in viz_files:
            viz_path = viz_dir / f'{viz}.png'
            if viz_path.exists():
                # Use data path instead of media path
                visualizations[viz] = f'/data/{video_id}/visualizations/{viz}.png'
    
    # Check if Neo4j files exist
    neo4j_dir = analysis.get_output_dir() / "neo4j"
    neo4j_files = {}
    if neo4j_dir.exists():
        if (neo4j_dir / "import_script.cypher").exists():
            neo4j_files['script'] = f'/data/{video_id}/neo4j/import_script.cypher'
        if (neo4j_dir / "IMPORT_INSTRUCTIONS.md").exists():
            neo4j_files['instructions'] = f'/data/{video_id}/neo4j/IMPORT_INSTRUCTIONS.md'
        if (neo4j_dir / "pixels.csv").exists():
            neo4j_files['pixels'] = f'/data/{video_id}/neo4j/pixels.csv'
        if (neo4j_dir / "edges.csv").exists():
            neo4j_files['edges'] = f'/data/{video_id}/neo4j/edges.csv'
    
    context = {
        'analysis': analysis,
        'visualizations': visualizations,
        'neo4j_files': neo4j_files,
    }
    return render(request, 'pipeline_app/detail.html', context)


@require_http_methods(["POST"])
def run_pipeline(request, video_id):
    """Start pipeline execution in background thread."""
    analysis = get_object_or_404(VideoAnalysis, video_id=video_id)
    
    if analysis.status not in ['uploaded', 'failed']:
        return JsonResponse({'error': 'Pipeline already running or completed'}, status=400)
    
    # Run pipeline in background thread
    def run_in_background():
        from .pipeline_runner import PipelineRunner
        runner = PipelineRunner(analysis)
        runner.run()
    
    thread = threading.Thread(target=run_in_background)
    thread.daemon = True
    thread.start()
    
    return JsonResponse({'status': 'started'})


@require_http_methods(["GET"])
def analysis_status(request, video_id):
    """Get current analysis status (for AJAX polling)."""
    analysis = get_object_or_404(VideoAnalysis, video_id=video_id)
    
    data = {
        'status': analysis.status,
        'status_display': analysis.get_status_display(),
        'active_pixels_count': analysis.active_pixels_count,
        'graph_edges_count': analysis.graph_edges_count,
        'pca_explained_variance': analysis.pca_explained_variance,
        'error_message': analysis.error_message,
    }
    
    return JsonResponse(data)


def delete_analysis(request, video_id):
    """Delete an analysis."""
    analysis = get_object_or_404(VideoAnalysis, video_id=video_id)
    
    # Delete files
    import shutil
    output_dir = analysis.get_output_dir()
    if output_dir.exists():
        shutil.rmtree(output_dir)
    
    analysis.delete()
    return redirect('index')

# 🚀 Quick Start Guide

## Prerequisites

- Python 3.8+
- Virtual environment activated
- Dependencies installed

## Installation

```bash
# Activate virtual environment
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create directories
mkdir -p media/videos media/visualizations data
```

## Start the Application

### Quick Start
```bash
./run_server.sh
```

### Manual Start
```bash
python manage.py runserver
```

Access at: **http://127.0.0.1:8000**

## First Steps

### 1. Upload a Video
- Click "Upload New Video"
- Select video file (e.g., `assets/test_video.mov`)
- Configure parameters:
  - **Active Pixels**: 1.0% (default)
  - **PCA Dimensions**: 16 (default)
  - **K Neighbors**: 10 (default)

### 2. Run Pipeline
- Click "Run Pipeline" on analysis page
- Watch real-time status updates
- Visualizations appear as steps complete

### 3. View Results
- 6 visualization panels
- Statistics and metrics
- Neo4j CSV exports in `data/<video_id>/neo4j/`

## Pipeline Steps

1. ✅ Ingesting Video
2. ✅ Computing Differences
3. ✅ Computing FFT Features
4. ✅ Selecting Active Pixels
5. ✅ Building PCA Features
6. ✅ Building Graph
7. ✅ Exporting to Neo4j

## Visualizations

- **Frames**: Sample frames from video
- **Diff**: Temporal changes
- **Activity**: Pixel activity heatmap
- **Active Pixels**: Selected regions
- **PCA**: Feature space
- **Graph**: Similarity network

## Troubleshooting

### Port in use?
```bash
python manage.py runserver 8001
```

### Missing dependencies?
```bash
pip install -r requirements.txt
```

### Database issues?
```bash
rm db.sqlite3
python manage.py migrate
```

## Next Steps

- Try different parameters
- Compare multiple videos
- Import to Neo4j
- Explore admin interface at `/admin`

## Documentation

- Full README: [README.md](../README.md)
- System Design: [SYSTEM_DESIGN.md](SYSTEM_DESIGN.md)
- Architecture: [ARCHITECTURE.md](ARCHITECTURE.md)
- CLI Usage: [CLI_USAGE.md](CLI_USAGE.md)

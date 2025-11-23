# Video Forensics Analysis System

A full-stack Django web application for per-pixel temporal video analysis, designed for deepfake detection and tamper analysis. Built with Django, DaisyUI, and Tailwind CSS for a modern, professional interface.

## 🚀 Quick Start

```bash
# Start the application
./run_server.sh
```

Then open: **http://127.0.0.1:8000**

## ✨ Features

### Core Functionality
- 📤 **Web-based video upload** with configurable parameters
- 🔄 **Real-time pipeline execution** with live status updates
- 📊 **6 visualization panels** generated at each pipeline step
- 💾 **Persistent storage** of all analyses
- 🎯 **Tunable parameters** without recomputation
- 📈 **Progress monitoring** with AJAX polling
- 🗄️ **Neo4j export** for graph database integration

### Modern UI/UX
- 🎨 **DaisyUI + Tailwind CSS** component library
- 🌙 **Custom dark theme** with forensic blue accent
- 📱 **Fully responsive** mobile-first design
- ⚡ **Fast, accessible** pre-built components
- 🎯 **Professional dashboard** with real-time updates

## 📊 Visualizations

Each analysis generates 6 visualization panels:

1. **Sample Frames** - Representative frames from the video
2. **Frame Differences** - Temporal changes between consecutive frames
3. **Activity Map** - Heatmap showing per-pixel activity scores
4. **Active Pixels** - Selected high-activity regions overlay
5. **PCA Feature Space** - Dimensionality-reduced feature visualization
6. **Similarity Graph** - k-NN network structure and edge weights

## 🛠️ Installation

### Prerequisites
- Python 3.8+
- Virtual environment (recommended)
- Modern web browser (Chrome, Firefox, Safari, Edge)

### Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd VideoUnderstanding

# Activate virtual environment
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create media directories
mkdir -p media/videos media/visualizations data

# Start server
python manage.py runserver
```

### UI Stack
- **Tailwind CSS** (via CDN) - Utility-first CSS framework
- **DaisyUI** (via CDN) - Component library for Tailwind
- **Material Icons** - Google's icon font
- **Custom Dark Theme** - Forensic blue (#00A3FF) primary color

## 📖 Usage

### 1. Upload Video

- Navigate to the home page
- Click "Upload New Video"
- Select your video file
- Configure pipeline parameters:
  - **Active Pixels (%)**: Percentage of most active pixels (default: 1.0%)
  - **PCA Dimensions**: Feature compression dimensions (default: 16)
  - **K Neighbors**: Graph connectivity (default: 10)

### 2. Run Pipeline

- Click "Run Pipeline" on the analysis detail page
- Watch real-time status updates
- Visualizations appear automatically as each step completes

### 3. View Results

- Explore 6 visualization panels
- Review statistics (active pixels, graph edges, PCA variance)
- Download Neo4j CSV exports from `data/<video_id>/neo4j/`

## 🔬 Pipeline Steps

1. **Ingesting Video** → Extract grayscale frames
2. **Computing Differences** → Frame-to-frame temporal changes
3. **Computing FFT Features** → Per-pixel spectral analysis
4. **Selecting Active Pixels** → Choose most dynamic regions
5. **Building PCA Features** → Compress spectral features
6. **Building Graph** → Construct k-NN similarity graph
7. **Exporting** → Generate Neo4j import files

## 📁 Project Structure

```
VideoUnderstanding/
├── forensics_web/          # Django project settings
├── pipeline_app/           # Main Django application
│   ├── models.py          # VideoAnalysis model
│   ├── views.py           # Web views
│   ├── forms.py           # Upload form
│   ├── pipeline_runner.py # Pipeline with visualizations
│   └── urls.py            # URL routing
├── src/                    # Core pipeline modules
│   ├── ingest.py          # Video ingestion
│   ├── diff.py            # Frame differencing
│   ├── fft_features.py    # FFT analysis
│   ├── select_pixels.py   # Pixel selection
│   ├── features_pca.py    # PCA compression
│   ├── graph_build.py     # Graph construction
│   └── neo4j_export.py    # Neo4j export
├── templates/              # HTML templates
├── media/                  # Uploaded videos & visualizations
├── data/                   # Pipeline outputs
├── docs/                   # Documentation
└── assets/                 # Sample videos
```

## 📂 Output Structure

```
data/<video_id>/
├── arrays/
│   ├── frames_memmap.dat      # Grayscale frames
│   └── diff_memmap.dat        # Frame differences
├── features/
│   ├── activity_map.npy       # Activity scores
│   ├── features.npy           # Raw FFT features
│   ├── features_pca.npy       # PCA-compressed features
│   ├── coords.npy             # Pixel coordinates
│   └── pca_model.pkl          # PCA model
├── graph/
│   └── edges.npz              # Graph edges
├── neo4j/
│   ├── pixels.csv             # Node data
│   └── edges.csv              # Edge data
├── visualizations/
│   ├── frames.png
│   ├── diff.png
│   ├── activity.png
│   ├── active_pixels.png
│   ├── pca.png
│   └── graph.png
└── meta/
    └── meta.json              # Video metadata
```

## 🗄️ Neo4j Integration

Import generated CSV files into Neo4j:

```cypher
// Create Video node
CREATE (:Video {video_id: 'VID_xxxxxxxx'});

// Import pixel nodes
LOAD CSV WITH HEADERS FROM 'file:///pixels.csv' AS row
MERGE (p:ActiveLocation {pixel_global_id: toInteger(row.pixel_global_id)})
SET p.video_id = row.video_id,
    p.x = toInteger(row.x),
    p.y = toInteger(row.y),
    p.activity = toFloat(row.activity);

// Import edges
LOAD CSV WITH HEADERS FROM 'file:///edges.csv' AS row
MATCH (p1:ActiveLocation {pixel_global_id: toInteger(row.pixel_global_id_u)})
MATCH (p2:ActiveLocation {pixel_global_id: toInteger(row.pixel_global_id_v)})
MERGE (p1)-[r:SIMILAR]->(p2)
SET r.weight = toFloat(row.weight);
```

## 🔧 API Endpoints

- `GET /` - Home page with analysis list
- `GET /upload/` - Upload form
- `POST /upload/` - Create new analysis
- `GET /analysis/<video_id>/` - Analysis detail page
- `POST /analysis/<video_id>/run/` - Start pipeline execution
- `GET /analysis/<video_id>/status/` - Get current status (AJAX)
- `GET /analysis/<video_id>/delete/` - Delete analysis

## 👨‍💼 Admin Interface

Access Django admin at: **http://127.0.0.1:8000/admin**

Create a superuser:
```bash
python manage.py createsuperuser
```

## 🐛 Troubleshooting

### Pipeline fails during execution
- Check error message in analysis detail page
- Verify video file is not corrupted
- Ensure sufficient disk space

### Visualizations not appearing
- Verify matplotlib backend is set to 'Agg'
- Check media directory permissions
- Refresh page after pipeline completion

### Memory issues
- Reduce `percent_active` parameter
- Process shorter video clips
- Increase system swap space

## 📊 Performance

- **M2 MacBook Air**: Handles 1080p videos with 300-500 frames
- **Processing time**: ~2-5 minutes for typical videos
- **Memory usage**: Scales with resolution × frame count
- **Disk usage**: ~2-3x video file size for all outputs

## 📚 Documentation

- [Quick Start Guide](docs/START_HERE.md)
- [System Design](docs/SYSTEM_DESIGN.md)
- [Architecture Overview](docs/ARCHITECTURE.md)
- [CLI Usage](docs/CLI_USAGE.md)
- [Contributing Guidelines](CONTRIBUTING.md)

## 🎯 Use Cases

- Deepfake detection via temporal inconsistency analysis
- Video tampering detection
- Forensic analysis of manipulated regions
- GNN-based authenticity classification
- Temporal anomaly detection

## 📄 License

See LICENSE file for details.

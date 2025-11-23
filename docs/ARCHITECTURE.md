# Architecture Overview

## System Components

### 1. Django Web Application
- **forensics_web/**: Django project configuration
- **pipeline_app/**: Main application with models, views, forms
- **templates/**: HTML templates with Bootstrap UI

### 2. Core Pipeline (src/)
- **ingest.py**: Video ingestion and frame extraction
- **diff.py**: Frame differencing computation
- **fft_features.py**: Per-pixel FFT and activity scoring
- **select_pixels.py**: Active pixel selection
- **features_pca.py**: PCA feature compression
- **graph_build.py**: k-NN graph construction
- **neo4j_export.py**: CSV export for Neo4j

### 3. Data Flow

```
Video Upload
    ↓
Ingestion (frames → memmap)
    ↓
Differencing (temporal changes)
    ↓
FFT Analysis (spectral features)
    ↓
Activity Scoring (per-pixel)
    ↓
Pixel Selection (top K%)
    ↓
PCA Compression (dimensionality reduction)
    ↓
Graph Construction (k-NN similarity)
    ↓
Neo4j Export (CSV files)
```

## Technology Stack

- **Backend**: Django 5.2+
- **Video Processing**: OpenCV
- **Numerical Computing**: NumPy, SciPy
- **Machine Learning**: scikit-learn
- **Visualization**: Matplotlib
- **Database**: SQLite (development), PostgreSQL (production)
- **Graph Database**: Neo4j (optional)

## Design Principles

1. **No Downsampling**: Full-resolution processing for forensic accuracy
2. **Memory Efficiency**: Memory-mapped arrays for large videos
3. **Modularity**: Each pipeline step is independent
4. **Tunability**: Parameters adjustable without recomputation
5. **Scalability**: Architecture supports cloud deployment

## Storage Strategy

- **Memmap files**: Large temporal data (frames, diffs)
- **NumPy arrays**: Features, coordinates, activity maps
- **Pickle**: ML models (PCA)
- **CSV**: Neo4j import format
- **PNG**: Visualizations
- **JSON**: Metadata

## Performance Considerations

- Background threading for pipeline execution
- AJAX polling for status updates
- Lazy loading of visualizations
- Efficient k-NN with scikit-learn
- Chunked processing for large videos (future)

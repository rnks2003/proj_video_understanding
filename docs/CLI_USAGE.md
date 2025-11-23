# CLI Usage (Standalone Pipeline)

If you want to run the pipeline without the Django web interface, you can use the standalone CLI tool.

## Quick Start

```bash
python src/pipeline.py assets/test_video.mov --out-dir data/output --video-id VID_1
```

## Parameters

- `video_path` (required): Path to input video file
- `--out-dir`: Output directory (default: `data/output`)
- `--video-id`: Video identifier (default: `VID_1`)
- `--percent`: Percentage of active pixels to select (default: `1.0`)
- `--pca-dim`: Number of PCA components (default: `16`)
- `--k`: Number of nearest neighbors for graph (default: `10`)

## Examples

### Basic usage
```bash
python src/pipeline.py my_video.mp4
```

### Custom parameters
```bash
python src/pipeline.py my_video.mp4 \
  --out-dir data/my_analysis \
  --video-id VID_TEST \
  --percent 2.0 \
  --pca-dim 32 \
  --k 20
```

### High-resolution analysis
```bash
python src/pipeline.py high_res_video.mp4 \
  --percent 0.5 \
  --pca-dim 64
```

## Output

The pipeline creates the following structure:

```
data/output/
├── arrays/
│   ├── frames_memmap.dat
│   └── diff_memmap.dat
├── features/
│   ├── activity_map.npy
│   ├── features.npy
│   ├── features_pca.npy
│   ├── coords.npy
│   └── pca_model.pkl
├── graph/
│   └── edges.npz
├── neo4j/
│   ├── pixels.csv
│   └── edges.csv
└── meta/
    └── meta.json
```

## Pipeline Steps

The CLI tool runs all 7 steps sequentially:

1. Video ingestion
2. Frame differencing
3. FFT feature computation
4. Active pixel selection
5. PCA feature compression
6. k-NN graph construction
7. Neo4j export generation

## Notes

- The CLI tool does NOT generate visualizations (use the Django web app for that)
- Progress is printed to stdout
- Errors are printed to stderr
- The tool is suitable for batch processing and automation

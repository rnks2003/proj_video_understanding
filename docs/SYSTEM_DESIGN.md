# 1. System Overview

## 1.1 Goal

Build a per-pixel temporal analysis system for full-resolution video (no downsampling) that:
 - Extracts per-pixel time series (preferably on frame differences).
 - Computes spectral (FFT-based) features per pixel.
 - Computes an activity score and selects a tunable subset of “active” pixels.
 - Builds a similarity graph between active pixels based on their temporal behaviour.
 - Optionally stores the graph in a graph database (e.g. Neo4j) for querying and further analysis.
 - Is suitable as a foundation for deepfake / tamper detection and further ML (including GNNs).

Constraints:
 - Initial environment: MacBook M2 Air, single machine.
 - No downsampling of video (for forensic reasons).
 - Active pixel set size must be tunable without recomputing everything.
 - Architecture must be scalable and evolvable to server/cloud later.



---

# 2. High-Level Architecture

Think in layers, from raw data to analysis:

## 1. Raw Layer

 - Input: original video files.
 - Output: decoded frames (full resolution).

## 2. Signal Layer

 - Computes grayscale (or luminance) frames.
 - Computes frame differences between consecutive frames.
 - Stores them as disk-backed arrays (e.g. memmap, Zarr).

## 3. Time Series & FFT Layer

- For each pixel```(i, j)```, view ```diff[t, i, j]``` as a time series.
- Compute FFT and derive spectral features.

## 4. Activity & Selection Layer

 - Compute an activity score per pixel (e.g. non-DC spectral power).
 - Select top K% active pixels (tunable) or above a threshold.
 - This defines the node set for the graph.

## 5. Feature Layer

 - Build a feature matrix for active pixels (e.g. log power spectrum, optionally PCA-compressed).
 - Store these features on disk (npz/Zarr).

## 6. Graph Layer

- Based on feature similarity (e.g. cosine), build a k-NN graph among active pixels.
- Output: edge list or sparse adjacency matrix.

## 7. Graph DB / Query Layer (Neo4j)

- Optional: import nodes and edges into Neo4j.
- Schema: ```(:Video), (:ActiveLocation), (:SIMILAR)```.

## 8. Analysis & ML Layer

- Downstream:
  - temporal segmentation
  - deepfake/tamper detection
  - GNNs or classical anomaly detection.

---

# 3. Data & Storage Design

## 3.1 File Layout (suggested)

For each video ```VID_X```:
```
VID_X/raw/VID_X.mp4 – original file (never altered).

VID_X/frames/ – (optional) extracted frames if needed.

VID_X/arrays/frames_memmap.dat – float32 grayscale frames (T, H, W).

VID_X/arrays/diff_memmap.dat – float32 frame differences (T-1, H, W).

VID_X/features/activity_map.npy – float32 (H, W) activity.

VID_X/features/coords.npy – int32 (P, 2) mapping index → (i, j).

VID_X/features/features.npy – float32 (P, D_raw) full spectral features.

VID_X/features/features_pca.npy – float32 (P, D) reduced features (optional).

VID_X/graph/edges.npz – structured array (u, v, weight).

VID_X/meta/meta.json – metadata (fps, resolution, hash, etc.).
```
Where ```P = H * W```.

## 3.2 Raw video ingestion

Use OpenCV (or ffmpeg bindings) to decode:
- Read frames sequentially.
- Immediately convert to grayscale ```float32```.
- Append to an in-memory list for that video, then write to ```memmap```.


Example (high-level):
```
import cv2 as cv
import numpy as np
import json
from pathlib import Path

def ingest_video(video_path: str, out_dir: str):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    arrays_dir = out_dir / "arrays"
    arrays_dir.mkdir(exist_ok=True)

    cap = cv.VideoCapture(video_path)
    fps = cap.get(cv.CAP_PROP_FPS)
    width  = int(cap.get(cv.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv.CAP_PROP_FRAME_HEIGHT))

    frames = []
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY).astype(np.float32)
        frames.append(gray)
    cap.release()

    video = np.stack(frames, axis=0)  # (T, H, W)
    T, H, W = video.shape

    # Write memmap for frames
    frames_mm_path = arrays_dir / "frames_memmap.dat"
    mm = np.memmap(frames_mm_path, dtype='float32', mode='w+', shape=(T, H, W))
    mm[:] = video
    del mm  # flush

    # Metadata
    meta = {
        "video_path": str(video_path),
        "fps": fps,
        "T": int(T),
        "H": int(H),
        "W": int(W),
    }
    with open(out_dir / "meta.json", "w") as f:
        json.dump(meta, f, indent=2)
```

## 3.3 Frame differencing

Frame differences emphasize changes and remove static background:
```
from pathlib import Path
import numpy as np
import json

def compute_diff(out_dir: str):
    out_dir = Path(out_dir)
    arrays_dir = out_dir / "arrays"

    with open(out_dir / "meta.json") as f:
        meta = json.load(f)
    T, H, W = meta["T"], meta["H"], meta["W"]

    frames_mm = np.memmap(arrays_dir / "frames_memmap.dat", dtype='float32',
                          mode='r', shape=(T, H, W))
    diff_mm_path = arrays_dir / "diff_memmap.dat"
    diff_mm = np.memmap(diff_mm_path, dtype='float32', mode='w+',
                        shape=(T-1, H, W))

    prev = frames_mm[0]
    for t in range(1, T):
        curr = frames_mm[t]
        diff_mm[t-1] = curr - prev
        prev = curr

    del diff_mm
```

---

# 4. Per-Pixel Time Series & FFT

## 4.1 Time series definition

For pixel ```(i, j)```:

- Time-domain signal:
```x_ij[t] = diff_mm[t, i, j] for t ∈ [0, T-2]```

This is a 1D temporal signal representing intensity change at that pixel over time.

## 4.2 FFT per pixel

Use ```np.fft.rfft```:
 - **Input**: windowed time series (e.g. Hanning window).
 - **Output**: complex values ```X[k]``` for frequency bins.

```
import numpy as np

def compute_fft_features(ts: np.ndarray, use_window=True) -> np.ndarray:
    x = ts.astype(np.float32)
    if use_window:
        w = np.hanning(len(x)).astype(np.float32)
        x = x * w
    X = np.fft.rfft(x)            # shape (F,)
    mag = np.abs(X)
    power = mag ** 2              # power spectrum
    return power  # (F,)
```

Notes:
```
len(ts) = T-1.
F = floor((T-1)/2) + 1.
```

For deepfake/tamper: we’re more interested in non-DC power & spectral shape than absolute values.

---

# 5. Activity Scoring & Pixel Selection

## 5.1 Spectral activity score

To quantify how “dynamic” a pixel is:
### Option 1: total non-DC power
```activity = sum(power[1:])```

### Option 2: band-limited power (ignore ultra-high-frequency noise, etc.).

### Option 3: spectral entropy, etc. (advanced).

Simple recommended first version:
```
def spectral_activity(power: np.ndarray) -> float:
    return float(power[1:].sum())  # ignore DC
```

## 5.2 Full pass: compute activity + features

We do one full pass over all pixels to compute:
 - ```activity_map[i, j]```
 - full spectral feature for that pixel

Because ```H*W``` can be large (e.g. 1920×1080 ≈ 2M pixels), we should:
 - Iterate line by line or in small tiles.
 - Use ```memmap``` for ```diff_mm```.
 - Write results to ```np.memmap``` or normal ```.npy``` files.

Example (simple version, one pass in RAM — you may need to tile this later if memory is tight):
```
from pathlib import Path

def compute_activity_and_features(out_dir: str):
    out_dir = Path(out_dir)
    arrays_dir = out_dir / "arrays"
    feat_dir = out_dir / "features"
    feat_dir.mkdir(exist_ok=True)

    import json
    with open(out_dir / "meta.json") as f:
        meta = json.load(f)
    T, H, W = meta["T"], meta["H"], meta["W"]

    diff_mm = np.memmap(arrays_dir / "diff_memmap.dat", dtype='float32',
                        mode='r', shape=(T-1, H, W))

    # Use one pixel to infer spectrum length
    sample_ts = diff_mm[:, 0, 0]
    F = np.fft.rfft(sample_ts).shape[0]

    activity_map = np.zeros((H, W), dtype=np.float32)
    features = np.zeros((H*W, F), dtype=np.float32)
    coords = np.zeros((H*W, 2), dtype=np.int32)

    idx = 0
    for i in range(H):
        for j in range(W):
            ts = diff_mm[:, i, j]
            power = compute_fft_features(ts)
            activity = spectral_activity(power)

            activity_map[i, j] = activity
            features[idx] = power  # or log power later
            coords[idx] = (i, j)
            idx += 1

    np.save(feat_dir / "activity_map.npy", activity_map)
    np.save(feat_dir / "features.npy", features)
    np.save(feat_dir / "coords.npy", coords)
```

> For POC on M2 Air and moderate frame counts (300–500), this is OK.
For very long videos, you’d tile over H,W and write features as memmap or chunked array.


## 5.3 Tunable active-pixel selection

Because ```activity_map``` is saved, you can select active pixels without recomputing FFT:
```
def select_active_pixels(out_dir: str, percent: float):
    out_dir = Path(out_dir)
    feat_dir = out_dir / "features"

    activity_map = np.load(feat_dir / "activity_map.npy")
    features = np.load(feat_dir / "features.npy")
    coords = np.load(feat_dir / "coords.npy")

    activity_flat = activity_map.ravel()
    N_total = activity_flat.shape[0]
    k = max(1, int(N_total * percent / 100.0))

    indices_sorted = np.argsort(activity_flat)
    idx_active = indices_sorted[-k:]  # top-k

    coords_active = coords[idx_active]
    feats_active = features[idx_active]

    return idx_active, coords_active, feats_active
```

This gives you:
- ```idx_active```: indices into the original pixel set.
- ```coords_active```: (N_active, 2) pixel coordinates.
- ```feats_active```: (N_active, F) spectral features for active pixels.

You can experiment with percent = 0.1%, 1%, 5%, etc.

---

# 6. Feature Construction & Compression

Full FFT power spectrum may be large-ish (e.g. T=300 → F=151), which is fine.

For graph building and Neo4j, it can be helpful to:
- log-transform: ```log_power = log10(power + ε)```
- optionally do PCA to reduce dimension (e.g. D=16 or 32).

Example:
```
from sklearn.decomposition import PCA

def build_compact_features(feats_active: np.ndarray, out_dir: str, n_components=16):
    # feats_active: (N_active, F)
    log_feats = np.log10(feats_active + 1e-8)

    pca = PCA(n_components=n_components, random_state=0)
    feats_pca = pca.fit_transform(log_feats)  # (N_active, D)

    # Save for reuse
    feat_dir = Path(out_dir) / "features"
    np.save(feat_dir / "features_pca.npy", feats_pca)

    # Also save PCA model if you want to reuse
    # (use joblib or pickle for the PCA object)
    return feats_pca, pca
```

You now have compact spectral descriptors suitable for:
- k-NN graph construction
- clustering
- fast similarity calculations
- storing small summarised features in Neo4j.

---

# 7. Graph Construction

## 7.1 Similarity metric

Recommended: 
- Cosine similarity on log_feats or PCA features.
- Given features``` X ∈ ℝ^{N × D}```:
  - Normalize each row:
        ```Xn[i] = X[i] / ||X[i]||```
  - Similarity matrix ```S = Xn · Xnᵀ```, but we will not construct full S for large N. Instead, we compute k-NN per node.


## 7.2 k-NN graph (CPU-based)

For moderate N (e.g. up to ~50k active pixels), you can:
- Use ```sklearn.neighbors.NearestNeighbors``` with cosine metric.
- Or manually compute k-NN per node in chunks.

Example:
```
from sklearn.neighbors import NearestNeighbors
import numpy as np
from pathlib import Path

def build_knn_graph(out_dir: str, feats: np.ndarray, k: int = 10):
    """
    feats: (N_active, D)
    Returns edge list (u, v, weight).
    """
    N, D = feats.shape

    # Normalize rows for cosine similarity
    norms = np.linalg.norm(feats, axis=1, keepdims=True) + 1e-8
    Xn = feats / norms

    nn = NearestNeighbors(n_neighbors=k+1, metric="cosine")
    nn.fit(Xn)
    distances, indices = nn.kneighbors(Xn)  # distances: (N, k+1), indices: (N, k+1)

    # For cosine distance, similarity = 1 - distance
    edges = []
    for i in range(N):
        for d, j in zip(distances[i, 1:], indices[i, 1:]):  # skip self at position 0
            sim = 1.0 - float(d)
            if sim > 0:
                edges.append((i, int(j), sim))

    edges = np.array(edges, dtype=[('u','i4'), ('v','i4'), ('w','f4')])

    graph_dir = Path(out_dir) / "graph"
    graph_dir.mkdir(exist_ok=True)
    np.savez(graph_dir / "edges.npz", edges=edges)

    return edges
```

Note:
 - Edges here are indexed on active-pixel index ``` i (0..N_active-1) ```.
 - You can map back to global pixel indices via ```idx_active``` if needed.

---

# 8. Neo4j Graph Schema & Integration

## 8.1 Schema

Nodes:
```
(:Video {video_id, path, fps, width, height, hash, ...})
(:ActiveLocation {pixel_global_id, x, y, activity, video_id, …})
```

Relationships:
```
(:ActiveLocation)-[:BELONGS_TO]->(:Video)
(:ActiveLocation)-[:SIMILAR {weight}]->(:ActiveLocation)
```

Indexes:
```
INDEX ON : Video(video_id)
INDEX ON : ActiveLocation(pixel_global_id)
Optionally: INDEX ON :ActiveLocation(video_id) 
```


## 8.2 Export nodes/edges for Neo4j import

Create CSVs:

1. Nodes CSV (pixels.csv):
    - Columns:
        - pixel_global_id – original pixel index ``` (0..H*W-1) ```.
        - video_id 
        - x / y
        - activity
        - optional: small number of feature dimensions, e.g. feat1..feat8.

2. Edges CSV (edges.csv):

   - Columns:
        - pixel_global_id_u
        - pixel_global_id_v
        - weight

3. Conversion:
```
import numpy as np
import json
from pathlib import Path

def export_for_neo4j(out_dir: str, video_id: str, idx_active, coords_active,
                     activity_map, feats_pca, edges):
    out_dir = Path(out_dir)
    feat_dir = out_dir / "features"
    graph_dir = out_dir / "graph"
    neo_dir = out_dir / "neo4j"
    neo_dir.mkdir(exist_ok=True)

    # activity_map: (H, W)
    H, W = activity_map.shape

    # pixel_global_id = i*W + j
    def global_id(i, j):
        return i * W + j

    # write pixels.csv
    with open(neo_dir / "pixels.csv", "w") as f:
        # header
        D = feats_pca.shape[1]
        feat_cols = [f"f{d}" for d in range(D)]
        f.write("pixel_global_id,video_id,x,y,activity," + ",".join(feat_cols) + "\n")

        for local_idx, (i, j) in enumerate(coords_active):
            gid = global_id(int(i), int(j))
            activity = activity_map[i, j]
            feats = feats_pca[local_idx]
            feats_str = ",".join(str(float(v)) for v in feats)
            f.write(f"{gid},{video_id},{int(i)},{int(j)},{float(activity)},{feats_str}\n")

    # write edges.csv
    with open(neo_dir / "edges.csv", "w") as f:
        f.write("pixel_global_id_u,pixel_global_id_v,weight\n")
        for (u, v, w) in edges:
            i_u, j_u = coords_active[u]
            i_v, j_v = coords_active[v]
            gid_u = global_id(int(i_u), int(j_u))
            gid_v = global_id(int(i_v), int(j_v))
            f.write(f"{gid_u},{gid_v},{float(w)}\n")
```

## 8.3 Cypher import sketch

In Neo4j:
```
// Video node (one per video)
CREATE (:Video {video_id: 'VID_X', path: '/path/to/VID_X.mp4', fps: 30, width: 1920, height: 1080});

// Pixel nodes
LOAD CSV WITH HEADERS FROM 'file:///pixels.csv' AS row
MERGE (p:ActiveLocation {pixel_global_id: toInteger(row.pixel_global_id)})
SET p.video_id  = row.video_id,
    p.x         = toInteger(row.x),
    p.y         = toInteger(row.y),
    p.activity  = toFloat(row.activity),
    p.f0        = toFloat(row.f0),
    p.f1        = toFloat(row.f1);
// …and so on for f2..fN

MATCH (v:Video {video_id: 'VID_X'})
MATCH (p:ActiveLocation {video_id: 'VID_X'})
MERGE (p)-[:BELONGS_TO]->(v);

// Edges
LOAD CSV WITH HEADERS FROM 'file:///edges.csv' AS row
MATCH (p1:ActiveLocation {pixel_global_id: toInteger(row.pixel_global_id_u)})
MATCH (p2:ActiveLocation {pixel_global_id: toInteger(row.pixel_global_id_v)})
MERGE (p1)-[r:SIMILAR]->(p2)
SET r.weight = toFloat(row.weight);
```

---

# 9. Forensic / Deepfake / Tamper Detection Considerations

This system is especially suitable for forensics because:

## 1. No downsampling:

You preserve per-pixel details required for detecting subtle artifacts.

## 2. Frame differences:

Emphasize temporal inconsistency, which is often where deepfakes fail:
- inconsistent motion
- flicker around edges
- periodic artifacts.

## 3. Per-pixel FFT features:

1. Capture temporal frequency signatures of each pixel.
2. Deepfakes may introduce unnatural high-frequency temporal noise or band-limited “wobble”.

## 4. Activity-based selection:

Focus computational effort on dynamic or suspicious regions instead of static background.

## 5. Graph structure:

1. Regions that are pasted/manipulated may form coherent but odd clusters in spectral space.
2. Graph anomalies (nodes/regions whose temporal behaviour is unlike any others) can highlight tampering.

## 6. Future detection strategies:
1. Compare graphs from known real vs suspected fake videos.
2. Train GNNs to classify graphs or nodes as authentic vs tampered.
3. Look for spectral-inconsistent clusters that don’t follow normal camera physics.

---

# 10. Scalability & Robustness

## 10.1 On M2 Air (POC)

1. Full 1080p, ~300–500 frames is feasible for:
    - one full per-pixel FFT pass.
    - top K% pixel selection.
    - k-NN on tens of thousands of active pixels.
   
2. Optimizations:
   - Use float32 everywhere.
   - Release references & use del to trigger Python GC between heavy steps.
   - Use tiles (e.g. process video in spatial blocks) if you hit memory limits.


## 10.2 Future: server / cloud evolution

1. Replace local memmap with cloud-compatible formats (e.g. Zarr on S3).
2. Offload k-NN to FAISS on GPU if available.
3. Distribute per-pixel FFT across multiple cores or nodes.


## 10.3 Robustness: failure modes & mitigations

1. Crash during FFT pass → design idempotent step:
   - store progress markers (line index)
   - allow restart from last completed row.
   
2. Corrupted arrays → store checksums (hash) in meta.json; verify before use.
3. Neo4j import failures → keep CSVs; you can re-import independently.
4. Parameter drift (e.g. changing feature dimension) → version your pipeline config and store it in meta.json

**e.g.:**
```
{
  "fft": {
    "use_window": true,
    "diff": true
  },
  "activity": {
    "method": "non_dc_power",
    "percent": 1.0
  },
  "features": {
    "log_transform": true,
    "pca_dim": 16
  },
  "graph": {
    "k": 10,
    "metric": "cosine"
  }
}
```

---

# 11. Suggested Project Structure

```
video-forensics/
  ├─ README.md
  ├─ pyproject.toml / requirements.txt
  ├─ config/
  │   └─ default_config.yaml
  ├─ src/
  │   ├─ __init__.py
  │   ├─ ingest.py           # video ingestion, memmap creation
  │   ├─ diff.py             # frame differencing
  │   ├─ fft_features.py     # per-pixel FFT & activity
  │   ├─ select_pixels.py    # tunable active-pixel selection
  │   ├─ features_pca.py     # feature compression
  │   ├─ graph_build.py      # k-NN graph construction
  │   ├─ neo4j_export.py     # CSV export for Neo4j
  │   ├─ analysis/
  │   │   ├─ visualize_activity.py
  │   │   ├─ visualize_clusters.py
  │   │   └─ debug_timeseries.py
  │   └─ ml/
  │       ├─ gnn_dataset.py
  │       └─ models.py
  └─ data/
      └─ VID_X/...
```

---

# 12. Minimal End-to-End Pipeline (POC)

In pseudocode:

```
video_path = "input.mp4"
out_dir = "data/VID_X"

# 1. Ingest & store frames
ingest_video(video_path, out_dir)

# 2. Compute frame differences
compute_diff(out_dir)

# 3. FFT + activity + features
compute_activity_and_features(out_dir)

# 4. Select active pixels (tunable)
idx_active, coords_active, feats_active = select_active_pixels(out_dir, percent=1.0)

# 5. Compact features (optional but recommended)
feats_pca, pca_model = build_compact_features(feats_active, out_dir, n_components=16)

# 6. Build graph
edges = build_knn_graph(out_dir, feats_pca, k=10)

# 7. Export for Neo4j
activity_map = np.load(Path(out_dir)/"features/activity_map.npy")
export_for_neo4j(out_dir, video_id="VID_X", idx_active=idx_active,
                 coords_active=coords_active,
                 activity_map=activity_map,
                 feats_pca=feats_pca,
                 edges=edges)
```

---
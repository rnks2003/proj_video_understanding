#!/usr/bin/env python3
"""
End-to-end pipeline for video forensics analysis.
"""
import argparse
from pathlib import Path
import numpy as np

from ingest import ingest_video
from diff import compute_diff
from fft_features import compute_activity_and_features
from select_pixels import select_active_pixels
from features_pca import build_compact_features
from graph_build import build_knn_graph
from neo4j_export import export_for_neo4j


def run_pipeline(video_path: str, out_dir: str, video_id: str,
                 percent: float = 1.0, pca_dim: int = 16, k: int = 10):
    """
    Run the complete video forensics pipeline.
    
    Args:
        video_path: Path to input video
        out_dir: Output directory
        video_id: Video identifier
        percent: Percentage of active pixels to select
        pca_dim: Number of PCA components
        k: Number of nearest neighbors for graph
    """
    print("=" * 60)
    print("VIDEO FORENSICS ANALYSIS PIPELINE")
    print("=" * 60)
    
    # 1. Ingest & store frames
    print("\n[1/7] Ingesting video...")
    ingest_video(video_path, out_dir)

    # 2. Compute frame differences
    print("\n[2/7] Computing frame differences...")
    compute_diff(out_dir)

    # 3. FFT + activity + features
    print("\n[3/7] Computing FFT features and activity...")
    compute_activity_and_features(out_dir)

    # 4. Select active pixels
    print("\n[4/7] Selecting active pixels...")
    idx_active, coords_active, feats_active = select_active_pixels(out_dir, percent=percent)

    # 5. Compact features
    print("\n[5/7] Building compact PCA features...")
    feats_pca, pca_model = build_compact_features(feats_active, out_dir, n_components=pca_dim)

    # 6. Build graph
    print("\n[6/7] Building k-NN graph...")
    edges = build_knn_graph(out_dir, feats_pca, k=k)

    # 7. Export for Neo4j
    print("\n[7/7] Exporting for Neo4j...")
    activity_map = np.load(Path(out_dir) / "features" / "activity_map.npy")
    export_for_neo4j(out_dir, video_id=video_id, idx_active=idx_active,
                     coords_active=coords_active,
                     activity_map=activity_map,
                     feats_pca=feats_pca,
                     edges=edges)

    print("\n" + "=" * 60)
    print("PIPELINE COMPLETE")
    print("=" * 60)
    print(f"Output directory: {out_dir}")
    print(f"Active pixels: {len(idx_active)}")
    print(f"Graph edges: {len(edges)}")


def main():
    parser = argparse.ArgumentParser(description="Video Forensics Analysis Pipeline")
    parser.add_argument("video_path", help="Path to input video file")
    parser.add_argument("--out-dir", default="data/output", help="Output directory")
    parser.add_argument("--video-id", default="VID_1", help="Video identifier")
    parser.add_argument("--percent", type=float, default=1.0, help="Percentage of active pixels")
    parser.add_argument("--pca-dim", type=int, default=16, help="PCA dimensions")
    parser.add_argument("--k", type=int, default=10, help="k for k-NN graph")
    
    args = parser.parse_args()
    
    run_pipeline(
        video_path=args.video_path,
        out_dir=args.out_dir,
        video_id=args.video_id,
        percent=args.percent,
        pca_dim=args.pca_dim,
        k=args.k
    )


if __name__ == "__main__":
    main()

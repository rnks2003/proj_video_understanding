import numpy as np
from pathlib import Path


def export_for_neo4j(out_dir: str, video_id: str, idx_active, coords_active,
                     activity_map, feats_pca, edges):
    """
    Export nodes and edges to CSV files for Neo4j import.
    
    Args:
        out_dir: Output directory
        video_id: Video identifier
        idx_active: Active pixel indices
        coords_active: Active pixel coordinates (N_active, 2)
        activity_map: Activity map (H, W)
        feats_pca: PCA features (N_active, D)
        edges: Edge array
    """
    print(f"Exporting data for Neo4j (video_id={video_id})...")
    
    out_dir = Path(out_dir)
    neo_dir = out_dir / "neo4j"
    neo_dir.mkdir(exist_ok=True)

    H, W = activity_map.shape

    def global_id(i, j):
        return i * W + j

    # Write pixels.csv
    pixels_path = neo_dir / "pixels.csv"
    with open(pixels_path, "w") as f:
        D = feats_pca.shape[1]
        feat_cols = [f"f{d}" for d in range(D)]
        f.write("pixel_global_id,video_id,x,y,activity," + ",".join(feat_cols) + "\n")

        for local_idx, (i, j) in enumerate(coords_active):
            gid = global_id(int(i), int(j))
            activity = activity_map[i, j]
            feats = feats_pca[local_idx]
            feats_str = ",".join(str(float(v)) for v in feats)
            f.write(f"{gid},{video_id},{int(j)},{int(i)},{float(activity)},{feats_str}\n")

    print(f"Saved {len(coords_active)} nodes to {pixels_path}")

    # Write edges.csv
    edges_path = neo_dir / "edges.csv"
    with open(edges_path, "w") as f:
        f.write("pixel_global_id_u,pixel_global_id_v,weight\n")
        for (u, v, w) in edges:
            i_u, j_u = coords_active[u]
            i_v, j_v = coords_active[v]
            gid_u = global_id(int(i_u), int(j_u))
            gid_v = global_id(int(i_v), int(j_v))
            f.write(f"{gid_u},{gid_v},{float(w)}\n")

    print(f"Saved {len(edges)} edges to {edges_path}")

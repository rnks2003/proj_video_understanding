import numpy as np
from pathlib import Path


def select_active_pixels(out_dir: str, percent: float):
    """
    Select top active pixels based on activity score.
    
    Args:
        out_dir: Directory containing features
        percent: Percentage of pixels to select (0-100)
        
    Returns:
        Tuple of (active_indices, active_coords, active_features)
    """
    out_dir = Path(out_dir)
    feat_dir = out_dir / "features"

    print(f"Selecting top {percent}% active pixels...")
    
    activity_map = np.load(feat_dir / "activity_map.npy")
    features = np.load(feat_dir / "features.npy")
    coords = np.load(feat_dir / "coords.npy")

    activity_flat = activity_map.ravel()
    N_total = activity_flat.shape[0]
    k = max(1, int(N_total * percent / 100.0))

    indices_sorted = np.argsort(activity_flat)
    idx_active = indices_sorted[-k:]

    coords_active = coords[idx_active]
    feats_active = features[idx_active]

    print(f"Selected {len(idx_active)} active pixels out of {N_total}")
    
    return idx_active, coords_active, feats_active

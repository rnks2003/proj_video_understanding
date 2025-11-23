import numpy as np
import json
from pathlib import Path


def compute_fft_features(ts: np.ndarray, use_window: bool = True) -> np.ndarray:
    """
    Compute FFT power spectrum for a time series.
    
    Args:
        ts: Time series array
        use_window: Whether to apply Hanning window
        
    Returns:
        Power spectrum array
    """
    x = ts.astype(np.float32)
    if use_window:
        w = np.hanning(len(x)).astype(np.float32)
        x = x * w
    X = np.fft.rfft(x)
    mag = np.abs(X)
    power = mag ** 2
    return power


def spectral_activity(power: np.ndarray) -> float:
    """
    Compute activity score as total non-DC power.
    
    Args:
        power: Power spectrum array
        
    Returns:
        Activity score
    """
    return float(power[1:].sum())


def compute_activity_and_features(out_dir: str) -> None:
    """
    Compute per-pixel activity scores and FFT features.
    
    Args:
        out_dir: Directory containing diff_memmap.dat and meta.json
    """
    out_dir = Path(out_dir)
    arrays_dir = out_dir / "arrays"
    meta_dir = out_dir / "meta"
    feat_dir = out_dir / "features"
    feat_dir.mkdir(exist_ok=True)

    with open(meta_dir / "meta.json") as f:
        meta = json.load(f)
    T, H, W = meta["T"], meta["H"], meta["W"]

    print(f"Computing activity and features for {H}x{W} pixels...")
    
    diff_mm = np.memmap(arrays_dir / "diff_memmap.dat", dtype='float32',
                        mode='r', shape=(T-1, H, W))

    # Infer spectrum length
    sample_ts = diff_mm[:, 0, 0]
    F = np.fft.rfft(sample_ts).shape[0]
    print(f"  FFT bins: {F}")

    activity_map = np.zeros((H, W), dtype=np.float32)
    features = np.zeros((H*W, F), dtype=np.float32)
    coords = np.zeros((H*W, 2), dtype=np.int32)

    idx = 0
    for i in range(H):
        if i % 50 == 0:
            print(f"  Processing row {i}/{H}")
        for j in range(W):
            ts = diff_mm[:, i, j]
            power = compute_fft_features(ts)
            activity = spectral_activity(power)

            activity_map[i, j] = activity
            features[idx] = power
            coords[idx] = (i, j)
            idx += 1

    np.save(feat_dir / "activity_map.npy", activity_map)
    np.save(feat_dir / "features.npy", features)
    np.save(feat_dir / "coords.npy", coords)
    
    print(f"Saved activity map and features to {feat_dir}")

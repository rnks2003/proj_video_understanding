import numpy as np
import json
from pathlib import Path


def compute_diff(out_dir: str) -> None:
    """
    Compute frame differences and save as memmap.
    
    Args:
        out_dir: Directory containing frames_memmap.dat and meta.json
    """
    out_dir = Path(out_dir)
    arrays_dir = out_dir / "arrays"
    meta_dir = out_dir / "meta"

    with open(meta_dir / "meta.json") as f:
        meta = json.load(f)
    T, H, W = meta["T"], meta["H"], meta["W"]

    print(f"Computing frame differences for {T} frames...")
    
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
        if t % 100 == 0:
            print(f"  Computed diff for frame {t}/{T}")

    del diff_mm
    print(f"Saved frame differences to {diff_mm_path}")

import cv2 as cv
import numpy as np
import json
from pathlib import Path


def ingest_video(video_path: str, out_dir: str) -> dict:
    """
    Ingest video, extract grayscale frames, and save as memmap.
    
    Args:
        video_path: Path to input video file
        out_dir: Output directory for processed data
        
    Returns:
        Metadata dictionary
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    arrays_dir = out_dir / "arrays"
    arrays_dir.mkdir(exist_ok=True)
    meta_dir = out_dir / "meta"
    meta_dir.mkdir(exist_ok=True)

    cap = cv.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Cannot open video: {video_path}")
    
    fps = cap.get(cv.CAP_PROP_FPS)
    width = int(cap.get(cv.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv.CAP_PROP_FRAME_COUNT))

    print(f"Ingesting video: {width}x{height} @ {fps} fps, {total_frames} frames")

    frames = []
    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY).astype(np.float32)
        frames.append(gray)
        frame_count += 1
        if frame_count % 100 == 0:
            print(f"  Processed {frame_count} frames...")
    
    cap.release()
    print(f"Total frames extracted: {frame_count}")

    video = np.stack(frames, axis=0)
    T, H, W = video.shape

    # Write memmap for frames
    frames_mm_path = arrays_dir / "frames_memmap.dat"
    mm = np.memmap(frames_mm_path, dtype='float32', mode='w+', shape=(T, H, W))
    mm[:] = video
    del mm
    print(f"Saved frames to {frames_mm_path}")

    # Metadata
    meta = {
        "video_path": str(video_path),
        "fps": float(fps),
        "T": int(T),
        "H": int(H),
        "W": int(W),
    }
    meta_path = meta_dir / "meta.json"
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)
    print(f"Saved metadata to {meta_path}")
    
    return meta

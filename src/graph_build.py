import numpy as np
from pathlib import Path
from sklearn.neighbors import NearestNeighbors


def build_knn_graph(out_dir: str, feats: np.ndarray, k: int = 10):
    """
    Build k-NN graph based on feature similarity.
    
    Args:
        out_dir: Output directory
        feats: Feature matrix (N_active, D)
        k: Number of nearest neighbors
        
    Returns:
        Structured array of edges (u, v, weight)
    """
    print(f"Building k-NN graph (k={k})...")
    
    N, D = feats.shape

    # Normalize rows for cosine similarity
    norms = np.linalg.norm(feats, axis=1, keepdims=True) + 1e-8
    Xn = feats / norms

    nn = NearestNeighbors(n_neighbors=k+1, metric="cosine")
    nn.fit(Xn)
    distances, indices = nn.kneighbors(Xn)

    edges = []
    for i in range(N):
        for d, j in zip(distances[i, 1:], indices[i, 1:]):
            sim = 1.0 - float(d)
            if sim > 0:
                edges.append((i, int(j), sim))

    edges = np.array(edges, dtype=[('u','i4'), ('v','i4'), ('w','f4')])

    graph_dir = Path(out_dir) / "graph"
    graph_dir.mkdir(exist_ok=True)
    np.savez(graph_dir / "edges.npz", edges=edges)

    print(f"Built graph with {len(edges)} edges")
    print(f"Saved graph to {graph_dir / 'edges.npz'}")

    return edges

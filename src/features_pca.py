import numpy as np
from pathlib import Path
from sklearn.decomposition import PCA
import pickle


def build_compact_features(feats_active: np.ndarray, out_dir: str, n_components: int = 16):
    """
    Build compact PCA-reduced features from raw spectral features.
    
    Args:
        feats_active: Active pixel features (N_active, F)
        out_dir: Output directory
        n_components: Number of PCA components
        
    Returns:
        Tuple of (pca_features, pca_model)
    """
    print(f"Building compact features with PCA (n_components={n_components})...")
    
    log_feats = np.log10(feats_active + 1e-8)

    pca = PCA(n_components=n_components, random_state=0)
    feats_pca = pca.fit_transform(log_feats)

    feat_dir = Path(out_dir) / "features"
    np.save(feat_dir / "features_pca.npy", feats_pca)
    
    # Save PCA model
    with open(feat_dir / "pca_model.pkl", "wb") as f:
        pickle.dump(pca, f)
    
    explained_var = pca.explained_variance_ratio_.sum()
    print(f"PCA explained variance: {explained_var:.2%}")
    print(f"Saved PCA features to {feat_dir / 'features_pca.npy'}")

    return feats_pca, pca

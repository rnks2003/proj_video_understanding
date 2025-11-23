"""
Pipeline runner with visualization generation at each step.
"""
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
from django.conf import settings

# Set dark theme for matplotlib
plt.style.use('dark_background')
matplotlib.rcParams['figure.facecolor'] = '#0d1117'
matplotlib.rcParams['axes.facecolor'] = '#161b22'
matplotlib.rcParams['axes.edgecolor'] = '#30363d'
matplotlib.rcParams['text.color'] = '#c9d1d9'
matplotlib.rcParams['axes.labelcolor'] = '#c9d1d9'
matplotlib.rcParams['xtick.color'] = '#8b949e'
matplotlib.rcParams['ytick.color'] = '#8b949e'
matplotlib.rcParams['grid.color'] = '#30363d'
matplotlib.rcParams['grid.alpha'] = 0.3

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from ingest import ingest_video
from diff import compute_diff
from fft_features import compute_activity_and_features
from select_pixels import select_active_pixels
from features_pca import build_compact_features
from graph_build import build_knn_graph
from neo4j_export import export_for_neo4j


class PipelineRunner:
    def __init__(self, analysis):
        self.analysis = analysis
        self.out_dir = analysis.get_output_dir()
        self.viz_dir = self.out_dir / "visualizations"
        self.viz_dir.mkdir(parents=True, exist_ok=True)
    
    def run(self):
        """Run the complete pipeline with visualizations."""
        try:
            # Step 1: Ingest
            self.analysis.status = 'ingesting'
            self.analysis.save()
            meta = ingest_video(str(self.analysis.video_file.path), str(self.out_dir))
            self.analysis.fps = meta['fps']
            self.analysis.width = meta['W']
            self.analysis.height = meta['H']
            self.analysis.total_frames = meta['T']
            self.analysis.save()
            self.visualize_frames()
            
            # Step 2: Diff
            self.analysis.status = 'computing_diff'
            self.analysis.save()
            compute_diff(str(self.out_dir))
            self.visualize_diff()
            
            # Step 3: FFT
            self.analysis.status = 'computing_fft'
            self.analysis.save()
            compute_activity_and_features(str(self.out_dir))
            self.visualize_activity()
            
            # Step 4: Select pixels
            self.analysis.status = 'selecting_pixels'
            self.analysis.save()
            idx_active, coords_active, feats_active = select_active_pixels(
                str(self.out_dir), 
                self.analysis.percent_active
            )
            self.analysis.active_pixels_count = len(idx_active)
            self.analysis.save()
            self.visualize_active_pixels(coords_active)
            
            # Step 5: PCA
            self.analysis.status = 'building_pca'
            self.analysis.save()
            feats_pca, pca_model = build_compact_features(
                feats_active, 
                str(self.out_dir), 
                n_components=self.analysis.pca_dim
            )
            self.analysis.pca_explained_variance = float(pca_model.explained_variance_ratio_.sum())
            self.analysis.save()
            self.visualize_pca(feats_pca)
            
            # Step 6: Graph
            self.analysis.status = 'building_graph'
            self.analysis.save()
            edges = build_knn_graph(str(self.out_dir), feats_pca, k=self.analysis.k_neighbors)
            self.analysis.graph_edges_count = len(edges)
            self.analysis.save()
            self.visualize_graph(coords_active, edges)
            
            # Step 7: Export
            self.analysis.status = 'exporting'
            self.analysis.save()
            activity_map = np.load(self.out_dir / "features" / "activity_map.npy")
            export_for_neo4j(
                str(self.out_dir), 
                self.analysis.video_id,
                idx_active, 
                coords_active,
                activity_map, 
                feats_pca, 
                edges
            )
            
            # Generate Neo4j import script and instructions
            from .neo4j_importer import generate_neo4j_import_script, generate_neo4j_instructions
            generate_neo4j_import_script(self.analysis.video_id, str(self.out_dir))
            generate_neo4j_instructions(self.analysis.video_id, str(self.out_dir))
            
            # Import to Neo4j if configured
            try:
                from .neo4j_connector import Neo4jConnector
                connector = Neo4jConnector()
                if connector.connect():
                    print("Importing data to Neo4j...")
                    stats = connector.import_video_data(self.analysis.video_id, str(self.out_dir))
                    self.analysis.neo4j_imported = True
                    self.analysis.save()
                    connector.close()
                    print(f"Neo4j import successful: {stats['pixel_count']} pixels, {stats['edge_count']} edges")
                else:
                    print("Neo4j not available, skipping import")
            except Exception as e:
                print(f"Neo4j import failed: {e}")
                print("CSV files are available for manual import")
            
            # Complete
            self.analysis.status = 'completed'
            from django.utils import timezone
            self.analysis.completed_at = timezone.now()
            self.analysis.save()
            
        except Exception as e:
            self.analysis.status = 'failed'
            self.analysis.error_message = str(e)
            self.analysis.save()
            raise
    
    def visualize_frames(self):
        """Visualize sample frames."""
        arrays_dir = self.out_dir / "arrays"
        meta = self.analysis
        
        frames_mm = np.memmap(
            arrays_dir / "frames_memmap.dat",
            dtype='float32',
            mode='r',
            shape=(meta.total_frames, meta.height, meta.width)
        )
        
        fig, axes = plt.subplots(2, 3, figsize=(16, 10), facecolor='#0d1117')
        fig.subplots_adjust(wspace=0.2, hspace=0.3)
        indices = np.linspace(0, meta.total_frames-1, 6, dtype=int)
        
        for ax, idx in zip(axes.flat, indices):
            ax.imshow(frames_mm[idx], cmap='gray')
            ax.set_title(f'Frame {idx}', color='#c9d1d9', fontsize=10, pad=8)
            ax.axis('off')
        
        plt.savefig(self.viz_dir / 'frames.png', dpi=100, bbox_inches='tight', facecolor='#0d1117', pad_inches=0.2)
        plt.close()
    
    def visualize_diff(self):
        """Visualize frame differences."""
        arrays_dir = self.out_dir / "arrays"
        meta = self.analysis
        
        diff_mm = np.memmap(
            arrays_dir / "diff_memmap.dat",
            dtype='float32',
            mode='r',
            shape=(meta.total_frames-1, meta.height, meta.width)
        )
        
        fig, axes = plt.subplots(2, 3, figsize=(16, 10), facecolor='#0d1117')
        fig.subplots_adjust(right=0.92, wspace=0.3, hspace=0.3)
        indices = np.linspace(0, meta.total_frames-2, 6, dtype=int)
        
        for ax, idx in zip(axes.flat, indices):
            im = ax.imshow(diff_mm[idx], cmap='coolwarm', vmin=-50, vmax=50)
            ax.set_title(f'Diff {idx}→{idx+1}', color='#c9d1d9', fontsize=10, pad=8)
            ax.axis('off')
        
        # Add colorbar with proper positioning
        cbar_ax = fig.add_axes([0.94, 0.15, 0.02, 0.7])
        cbar = fig.colorbar(im, cax=cbar_ax)
        cbar.ax.tick_params(colors='#8b949e', labelsize=9)
        cbar.set_label('Intensity Difference', color='#c9d1d9', fontsize=10)
        
        plt.savefig(self.viz_dir / 'diff.png', dpi=100, bbox_inches='tight', facecolor='#0d1117', pad_inches=0.2)
        plt.close()
    
    def visualize_activity(self):
        """Visualize activity map."""
        feat_dir = self.out_dir / "features"
        activity_map = np.load(feat_dir / "activity_map.npy")
        
        fig, axes = plt.subplots(1, 2, figsize=(16, 6), facecolor='#0d1117')
        fig.subplots_adjust(wspace=0.3)
        
        # Activity heatmap
        im = axes[0].imshow(activity_map, cmap='plasma')
        axes[0].set_title('Activity Map', color='#c9d1d9', fontsize=12, pad=10)
        axes[0].axis('off')
        
        # Add colorbar with proper positioning
        from mpl_toolkits.axes_grid1 import make_axes_locatable
        divider = make_axes_locatable(axes[0])
        cax = divider.append_axes("right", size="5%", pad=0.1)
        cbar = plt.colorbar(im, cax=cax)
        cbar.ax.tick_params(colors='#8b949e', labelsize=9)
        cbar.set_label('Activity Score', color='#c9d1d9', fontsize=10)
        
        # Activity histogram
        axes[1].hist(activity_map.ravel(), bins=100, log=True, color='#58a6ff', alpha=0.7, edgecolor='#30363d')
        axes[1].set_xlabel('Activity Score', color='#c9d1d9', fontsize=10)
        axes[1].set_ylabel('Pixel Count (log)', color='#c9d1d9', fontsize=10)
        axes[1].set_title('Activity Distribution', color='#c9d1d9', fontsize=12, pad=10)
        axes[1].grid(True, alpha=0.2, color='#30363d')
        axes[1].spines['top'].set_visible(False)
        axes[1].spines['right'].set_visible(False)
        
        plt.savefig(self.viz_dir / 'activity.png', dpi=100, bbox_inches='tight', facecolor='#0d1117', pad_inches=0.2)
        plt.close()
    
    def visualize_active_pixels(self, coords_active):
        """Visualize selected active pixels."""
        meta = self.analysis
        
        fig, ax = plt.subplots(figsize=(12, 8), facecolor='#0d1117')
        
        # Create blank image
        img = np.zeros((meta.height, meta.width))
        
        # Mark active pixels
        for i, j in coords_active:
            img[i, j] = 1
        
        ax.imshow(img, cmap='plasma', interpolation='nearest')
        ax.set_title(f'Active Pixels ({len(coords_active):,} selected)', color='#c9d1d9', fontsize=12, pad=10)
        ax.axis('off')
        
        plt.savefig(self.viz_dir / 'active_pixels.png', dpi=100, bbox_inches='tight', facecolor='#0d1117', pad_inches=0.2)
        plt.close()
    
    def visualize_pca(self, feats_pca):
        """Visualize PCA features."""
        fig, axes = plt.subplots(1, 2, figsize=(16, 6), facecolor='#0d1117')
        fig.subplots_adjust(wspace=0.3)
        
        # First 2 PCA components scatter
        axes[0].scatter(feats_pca[:, 0], feats_pca[:, 1], alpha=0.4, s=1, c='#58a6ff')
        axes[0].set_xlabel('PC1', color='#c9d1d9', fontsize=10)
        axes[0].set_ylabel('PC2', color='#c9d1d9', fontsize=10)
        axes[0].set_title('PCA Feature Space (PC1 vs PC2)', color='#c9d1d9', fontsize=12, pad=10)
        axes[0].grid(True, alpha=0.2, color='#30363d')
        axes[0].spines['top'].set_visible(False)
        axes[0].spines['right'].set_visible(False)
        
        # Feature distribution
        bp = axes[1].boxplot([feats_pca[:, i] for i in range(min(8, feats_pca.shape[1]))],
                       labels=[f'PC{i+1}' for i in range(min(8, feats_pca.shape[1]))],
                       patch_artist=True)
        for patch in bp['boxes']:
            patch.set_facecolor('#58a6ff')
            patch.set_alpha(0.6)
        for element in ['whiskers', 'fliers', 'means', 'medians', 'caps']:
            plt.setp(bp[element], color='#8b949e')
        axes[1].set_ylabel('Feature Value', color='#c9d1d9', fontsize=10)
        axes[1].set_title('PCA Component Distributions', color='#c9d1d9', fontsize=12, pad=10)
        axes[1].grid(True, alpha=0.2, color='#30363d', axis='y')
        axes[1].spines['top'].set_visible(False)
        axes[1].spines['right'].set_visible(False)
        
        plt.savefig(self.viz_dir / 'pca.png', dpi=100, bbox_inches='tight', facecolor='#0d1117', pad_inches=0.2)
        plt.close()
    
    def visualize_graph(self, coords_active, edges):
        """Visualize graph structure."""
        meta = self.analysis
        
        fig, axes = plt.subplots(1, 2, figsize=(16, 6), facecolor='#0d1117')
        fig.subplots_adjust(wspace=0.3)
        
        # Graph overlay on image
        img = np.zeros((meta.height, meta.width))
        for i, j in coords_active:
            img[i, j] = 1
        
        axes[0].imshow(img, cmap='plasma', alpha=0.6)
        
        # Sample edges for visualization (too many to show all)
        sample_size = min(1000, len(edges))
        sample_indices = np.random.choice(len(edges), sample_size, replace=False)
        
        for idx in sample_indices:
            u, v, w = edges[idx]
            i1, j1 = coords_active[u]
            i2, j2 = coords_active[v]
            axes[0].plot([j1, j2], [i1, i2], color='#58a6ff', alpha=0.15, linewidth=0.5)
        
        axes[0].set_title(f'Graph Structure (showing {sample_size:,} edges)', color='#c9d1d9', fontsize=12, pad=10)
        axes[0].axis('off')
        
        # Edge weight distribution
        weights = edges['w']
        axes[1].hist(weights, bins=50, color='#3fb950', alpha=0.7, edgecolor='#30363d')
        axes[1].set_xlabel('Edge Weight (Similarity)', color='#c9d1d9', fontsize=10)
        axes[1].set_ylabel('Count', color='#c9d1d9', fontsize=10)
        axes[1].set_title('Edge Weight Distribution', color='#c9d1d9', fontsize=12, pad=10)
        axes[1].grid(True, alpha=0.2, color='#30363d')
        axes[1].spines['top'].set_visible(False)
        axes[1].spines['right'].set_visible(False)
        
        plt.savefig(self.viz_dir / 'graph.png', dpi=100, bbox_inches='tight', facecolor='#0d1117', pad_inches=0.2)
        plt.close()

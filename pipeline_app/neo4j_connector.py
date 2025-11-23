"""
Neo4j database connector and importer.
"""
from neo4j import GraphDatabase
import csv
from pathlib import Path
from django.conf import settings


class Neo4jConnector:
    def __init__(self, uri=None, user=None, password=None):
        """Initialize Neo4j connection."""
        self.uri = uri or getattr(settings, 'NEO4J_URI', 'bolt://localhost:7687')
        self.user = user or getattr(settings, 'NEO4J_USER', 'neo4j')
        self.password = password or getattr(settings, 'NEO4J_PASSWORD', 'password')
        self.driver = None
    
    def connect(self):
        """Establish connection to Neo4j."""
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
            # Test connection
            with self.driver.session() as session:
                session.run("RETURN 1")
            return True
        except Exception as e:
            print(f"Failed to connect to Neo4j: {e}")
            return False
    
    def close(self):
        """Close Neo4j connection."""
        if self.driver:
            self.driver.close()
    
    def import_video_data(self, video_id, out_dir):
        """
        Import video analysis data into Neo4j.
        
        Args:
            video_id: Video identifier
            out_dir: Output directory containing CSV files
        """
        if not self.driver:
            if not self.connect():
                raise ConnectionError("Cannot connect to Neo4j")
        
        out_dir = Path(out_dir)
        neo_dir = out_dir / "neo4j"
        
        pixels_csv = neo_dir / "pixels.csv"
        edges_csv = neo_dir / "edges.csv"
        
        if not pixels_csv.exists() or not edges_csv.exists():
            raise FileNotFoundError("CSV files not found")
        
        with self.driver.session() as session:
            # Create video node
            session.run(
                "MERGE (v:Video {video_id: $video_id})",
                video_id=video_id
            )
            
            # Create indexes
            session.run("CREATE INDEX video_id_idx IF NOT EXISTS FOR (v:Video) ON (v.video_id)")
            session.run("CREATE INDEX pixel_id_idx IF NOT EXISTS FOR (p:ActiveLocation) ON (p.pixel_global_id)")
            
            # Import pixels
            print(f"Importing pixels from {pixels_csv}...")
            with open(pixels_csv, 'r') as f:
                reader = csv.DictReader(f)
                batch = []
                batch_size = 1000
                
                for row in reader:
                    pixel_data = {
                        'pixel_global_id': int(row['pixel_global_id']),
                        'video_id': row['video_id'],
                        'x': int(row['x']),
                        'y': int(row['y']),
                        'activity': float(row['activity'])
                    }
                    
                    # Add feature columns
                    for key, value in row.items():
                        if key.startswith('f'):
                            pixel_data[key] = float(value)
                    
                    batch.append(pixel_data)
                    
                    if len(batch) >= batch_size:
                        self._import_pixel_batch(session, batch)
                        batch = []
                
                if batch:
                    self._import_pixel_batch(session, batch)
            
            # Link pixels to video
            print("Linking pixels to video...")
            session.run("""
                MATCH (v:Video {video_id: $video_id})
                MATCH (p:ActiveLocation {video_id: $video_id})
                MERGE (p)-[:BELONGS_TO]->(v)
            """, video_id=video_id)
            
            # Import edges
            print(f"Importing edges from {edges_csv}...")
            with open(edges_csv, 'r') as f:
                reader = csv.DictReader(f)
                batch = []
                batch_size = 1000
                
                for row in reader:
                    batch.append({
                        'u': int(row['pixel_global_id_u']),
                        'v': int(row['pixel_global_id_v']),
                        'weight': float(row['weight'])
                    })
                    
                    if len(batch) >= batch_size:
                        self._import_edge_batch(session, batch)
                        batch = []
                
                if batch:
                    self._import_edge_batch(session, batch)
            
            # Get statistics
            result = session.run("""
                MATCH (v:Video {video_id: $video_id})
                MATCH (p:ActiveLocation {video_id: $video_id})
                OPTIONAL MATCH (p)-[r:SIMILAR]->()
                RETURN v.video_id as video,
                       count(DISTINCT p) as pixel_count,
                       count(r) as edge_count
            """, video_id=video_id)
            
            stats = result.single()
            print(f"Import complete: {stats['pixel_count']} pixels, {stats['edge_count']} edges")
            return stats
    
    def _import_pixel_batch(self, session, batch):
        """Import a batch of pixels."""
        session.run("""
            UNWIND $batch AS pixel
            MERGE (p:ActiveLocation {pixel_global_id: pixel.pixel_global_id})
            SET p += pixel
        """, batch=batch)
    
    def _import_edge_batch(self, session, batch):
        """Import a batch of edges."""
        session.run("""
            UNWIND $batch AS edge
            MATCH (p1:ActiveLocation {pixel_global_id: edge.u})
            MATCH (p2:ActiveLocation {pixel_global_id: edge.v})
            MERGE (p1)-[r:SIMILAR]->(p2)
            SET r.weight = edge.weight
        """, batch=batch)
    
    def get_video_stats(self, video_id):
        """Get statistics for a video."""
        if not self.driver:
            if not self.connect():
                return None
        
        with self.driver.session() as session:
            result = session.run("""
                MATCH (v:Video {video_id: $video_id})
                OPTIONAL MATCH (p:ActiveLocation {video_id: $video_id})
                OPTIONAL MATCH (p)-[r:SIMILAR]->()
                RETURN v.video_id as video,
                       count(DISTINCT p) as pixel_count,
                       count(r) as edge_count
            """, video_id=video_id)
            
            return result.single()
    
    def delete_video_data(self, video_id):
        """Delete all data for a video."""
        if not self.driver:
            if not self.connect():
                return False
        
        with self.driver.session() as session:
            # Delete relationships first
            session.run("""
                MATCH (p:ActiveLocation {video_id: $video_id})-[r:SIMILAR]->()
                DELETE r
            """, video_id=video_id)
            
            # Delete BELONGS_TO relationships
            session.run("""
                MATCH (p:ActiveLocation {video_id: $video_id})-[r:BELONGS_TO]->()
                DELETE r
            """, video_id=video_id)
            
            # Delete pixels
            session.run("""
                MATCH (p:ActiveLocation {video_id: $video_id})
                DELETE p
            """, video_id=video_id)
            
            # Delete video
            session.run("""
                MATCH (v:Video {video_id: $video_id})
                DELETE v
            """, video_id=video_id)
            
            return True

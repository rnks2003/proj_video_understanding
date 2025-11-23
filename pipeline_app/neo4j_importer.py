"""
Neo4j import functionality.
"""
from pathlib import Path
import csv


def generate_neo4j_import_script(video_id: str, out_dir: str) -> str:
    """
    Generate Cypher script for importing data into Neo4j.
    
    Args:
        video_id: Video identifier
        out_dir: Output directory containing CSV files
        
    Returns:
        Cypher script as string
    """
    out_dir = Path(out_dir)
    neo_dir = out_dir / "neo4j"
    
    pixels_csv = neo_dir / "pixels.csv"
    edges_csv = neo_dir / "edges.csv"
    
    # Read first line to get feature count
    with open(pixels_csv, 'r') as f:
        reader = csv.DictReader(f)
        first_row = next(reader)
        feature_cols = [k for k in first_row.keys() if k.startswith('f')]
    
    # Build SET clause for features
    feature_sets = ', '.join([f'p.{col} = toFloat(row.{col})' for col in feature_cols])
    
    script = f"""// Neo4j Import Script for {video_id}
// Generated automatically by Video Forensics Analysis System

// Step 1: Create Video node
CREATE (:Video {{video_id: '{video_id}'}});

// Step 2: Create index on Video
CREATE INDEX video_id_index IF NOT EXISTS FOR (v:Video) ON (v.video_id);

// Step 3: Import pixel nodes
// Place pixels.csv in Neo4j import directory
LOAD CSV WITH HEADERS FROM 'file:///pixels.csv' AS row
MERGE (p:ActiveLocation {{pixel_global_id: toInteger(row.pixel_global_id)}})
SET p.video_id = row.video_id,
    p.x = toInteger(row.x),
    p.y = toInteger(row.y),
    p.activity = toFloat(row.activity),
    {feature_sets};

// Step 4: Create indexes
CREATE INDEX pixel_id_index IF NOT EXISTS FOR (p:ActiveLocation) ON (p.pixel_global_id);
CREATE INDEX pixel_video_index IF NOT EXISTS FOR (p:ActiveLocation) ON (p.video_id);

// Step 5: Link pixels to video
MATCH (v:Video {{video_id: '{video_id}'}})
MATCH (p:ActiveLocation {{video_id: '{video_id}'}})
MERGE (p)-[:BELONGS_TO]->(v);

// Step 6: Import edges
// Place edges.csv in Neo4j import directory
LOAD CSV WITH HEADERS FROM 'file:///edges.csv' AS row
MATCH (p1:ActiveLocation {{pixel_global_id: toInteger(row.pixel_global_id_u)}})
MATCH (p2:ActiveLocation {{pixel_global_id: toInteger(row.pixel_global_id_v)}})
MERGE (p1)-[r:SIMILAR]->(p2)
SET r.weight = toFloat(row.weight);

// Step 7: Verify import
MATCH (v:Video {{video_id: '{video_id}'}})
MATCH (p:ActiveLocation {{video_id: '{video_id}'}})
MATCH (p)-[r:SIMILAR]->()
RETURN v.video_id as video,
       count(DISTINCT p) as pixel_count,
       count(r) as edge_count;
"""
    
    # Save script
    script_path = neo_dir / "import_script.cypher"
    with open(script_path, 'w') as f:
        f.write(script)
    
    return script


def generate_neo4j_instructions(video_id: str, out_dir: str) -> str:
    """
    Generate instructions for importing into Neo4j.
    
    Args:
        video_id: Video identifier
        out_dir: Output directory
        
    Returns:
        Instructions as markdown string
    """
    instructions = f"""# Neo4j Import Instructions for {video_id}

## Prerequisites
- Neo4j Desktop or Neo4j Server installed
- Database created and running

## Import Steps

### 1. Copy CSV Files
Copy the following files to your Neo4j import directory:
- `pixels.csv`
- `edges.csv`

**Neo4j import directory locations:**
- **Neo4j Desktop**: Settings → Open Folder → Import
- **Neo4j Server**: Usually `/var/lib/neo4j/import/`
- **Docker**: Mount volume to `/import`

### 2. Run Import Script
Open Neo4j Browser and execute the Cypher script:
```
{out_dir}/neo4j/import_script.cypher
```

Or run from command line:
```bash
cat {out_dir}/neo4j/import_script.cypher | cypher-shell -u neo4j -p your_password
```

### 3. Verify Import
After import completes, verify the data:
```cypher
MATCH (v:Video {{video_id: '{video_id}'}})
MATCH (p:ActiveLocation {{video_id: '{video_id}'}})
MATCH (p)-[r:SIMILAR]->()
RETURN v.video_id as video,
       count(DISTINCT p) as pixel_count,
       count(r) as edge_count;
```

## Query Examples

### Find most active pixels
```cypher
MATCH (p:ActiveLocation {{video_id: '{video_id}'}})
RETURN p.x, p.y, p.activity
ORDER BY p.activity DESC
LIMIT 10;
```

### Find similar pixel clusters
```cypher
MATCH (p:ActiveLocation {{video_id: '{video_id}'}})-[r:SIMILAR]->(p2)
WHERE r.weight > 0.9
RETURN p, r, p2
LIMIT 100;
```

### Analyze graph structure
```cypher
MATCH (p:ActiveLocation {{video_id: '{video_id}'}})
MATCH (p)-[r:SIMILAR]->()
WITH p, count(r) as degree
RETURN avg(degree) as avg_degree,
       max(degree) as max_degree,
       min(degree) as min_degree;
```

## Troubleshooting

### CSV files not found
- Ensure files are in the correct import directory
- Check file permissions (must be readable by Neo4j)
- Use absolute paths if relative paths fail

### Memory issues
- Increase Neo4j heap size in neo4j.conf:
  ```
  dbms.memory.heap.initial_size=2G
  dbms.memory.heap.max_size=4G
  ```

### Import timeout
- Use PERIODIC COMMIT for large datasets:
  ```cypher
  USING PERIODIC COMMIT 1000
  LOAD CSV WITH HEADERS FROM 'file:///edges.csv' AS row
  ...
  ```
"""
    
    # Save instructions
    instructions_path = Path(out_dir) / "neo4j" / "IMPORT_INSTRUCTIONS.md"
    with open(instructions_path, 'w') as f:
        f.write(instructions)
    
    return instructions

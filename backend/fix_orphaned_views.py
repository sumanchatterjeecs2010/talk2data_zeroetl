#!/usr/bin/env python3
"""
Script to fix orphaned DuckDB views by removing views for files that no longer exist.
"""

import os
import sys
import duckdb
from pathlib import Path

# Add the backend directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.config import DUCKDB_PATH, DEMO_DATA_DIR, DEMO_DATABASE_DIR

def fix_orphaned_views():
    """Remove DuckDB views for files that no longer exist."""
    
    # Connect to DuckDB
    con = duckdb.connect(DUCKDB_PATH)
    
    try:
        # Get all views in the demo schema
        result = con.execute("SHOW TABLES FROM demo;").fetchall()
        demo_views = [row[0] for row in result]
        
        print(f"Found {len(demo_views)} views in demo schema: {demo_views}")
        
        # Check which CSV files actually exist
        csv_files = list(Path(DEMO_DATA_DIR).glob("*.csv"))
        existing_files = {f.stem for f in csv_files}
        
        print(f"Found {len(existing_files)} CSV files: {existing_files}")
        
        # Find orphaned views (views without corresponding files)
        orphaned_views = []
        for view in demo_views:
            if view not in existing_files:
                orphaned_views.append(view)
        
        print(f"Found {len(orphaned_views)} orphaned views: {orphaned_views}")
        
        # Drop orphaned views
        for view in orphaned_views:
            try:
                con.execute(f"DROP VIEW IF EXISTS demo.{view};")
                print(f"✅ Dropped orphaned view: demo.{view}")
            except Exception as e:
                print(f"❌ Failed to drop view demo.{view}: {e}")
        
        # Also check for any views that might be in other schemas
        # Get all schemas
        schemas_result = con.execute("SHOW SCHEMAS;").fetchall()
        schemas = [row[0] for row in schemas_result]
        
        print(f"All schemas: {schemas}")
        
        # Check each schema for orphaned views
        for schema in schemas:
            if schema in ['information_schema', 'pg_catalog', 'main']:
                continue  # Skip system schemas
                
            try:
                tables_result = con.execute(f"SHOW TABLES FROM {schema};").fetchall()
                schema_views = [row[0] for row in tables_result]
                
                if schema_views:
                    print(f"Schema {schema} has views: {schema_views}")
                    
                    # For demo schema, we already handled it above
                    if schema == 'demo':
                        continue
                        
                    # For other schemas, we might need to check if they're orphaned
                    # This is more complex as they might be views over other views
                    # For now, just report them
                    
            except Exception as e:
                print(f"Could not check schema {schema}: {e}")
        
        print("✅ Orphaned view cleanup completed!")
        
    except Exception as e:
        print(f"❌ Error during cleanup: {e}")
    finally:
        con.close()

if __name__ == "__main__":
    fix_orphaned_views()

#!/usr/bin/env python3

from services.neo4j_service import get_neo4j_service

def cleanup_neo4j_database():
    """Completely clean and reclaim space in Neo4j database."""
    try:
        print("🧹 Starting Neo4j database cleanup...")
        
        service = get_neo4j_service()
        if not service.is_available():
            print("❌ Neo4j service not available")
            return False
            
        session = service.driver.session()
        
        # Step 1: Delete all nodes and relationships
        print("🗑️ Deleting all nodes and relationships...")
        result = session.run("MATCH (n) DETACH DELETE n")
        print(f"✅ Deleted all nodes and relationships")
        
        # Step 2: Drop all indexes and constraints
        print("📋 Dropping all indexes and constraints...")
        try:
            # Get all indexes
            indexes = session.run("SHOW INDEXES")
            for record in indexes:
                index_name = record.get('name', '')
                if index_name:
                    try:
                        session.run(f"DROP INDEX {index_name}")
                        print(f"  Dropped index: {index_name}")
                    except Exception as e:
                        print(f"  Could not drop index {index_name}: {e}")
        except Exception as e:
            print(f"  No indexes to drop: {e}")
        
        try:
            # Get all constraints
            constraints = session.run("SHOW CONSTRAINTS")
            for record in constraints:
                constraint_name = record.get('name', '')
                if constraint_name:
                    try:
                        session.run(f"DROP CONSTRAINT {constraint_name}")
                        print(f"  Dropped constraint: {constraint_name}")
                    except Exception as e:
                        print(f"  Could not drop constraint {constraint_name}: {e}")
        except Exception as e:
            print(f"  No constraints to drop: {e}")
        
        # Step 3: Force garbage collection
        print("♻️ Forcing garbage collection...")
        try:
            session.run("CALL apoc.periodic.iterate('MATCH (n) RETURN n', 'DETACH DELETE n', {batchSize:1000})")
            print("  APOC garbage collection completed")
        except Exception as e:
            print(f"  APOC not available, using standard cleanup: {e}")
        
        # Step 4: Verify cleanup
        print("🔍 Verifying cleanup...")
        result = session.run("MATCH (n) RETURN count(n) as node_count")
        node_count = result.single()["node_count"]
        
        result = session.run("MATCH ()-[r]->() RETURN count(r) as rel_count")
        rel_count = result.single()["rel_count"]
        
        print(f"✅ Cleanup complete: {node_count} nodes, {rel_count} relationships remaining")
        
        session.close()
        return True
        
    except Exception as e:
        print(f"❌ Error during cleanup: {e}")
        return False

if __name__ == "__main__":
    cleanup_neo4j_database()

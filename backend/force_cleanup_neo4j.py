#!/usr/bin/env python3

from services.neo4j_service import get_neo4j_service

def force_cleanup_neo4j():
    """Force cleanup of Neo4j database with multiple approaches."""
    try:
        print("🧹 Force cleaning Neo4j database...")
        
        service = get_neo4j_service()
        if not service.is_available():
            print("❌ Neo4j service not available")
            return False
            
        session = service.driver.session()
        
        # Check current state
        result = session.run("MATCH (n) RETURN count(n) as total")
        current_nodes = result.single()["total"]
        print(f"Current nodes: {current_nodes}")
        
        if current_nodes == 0:
            print("✅ Database is already clean")
            session.close()
            return True
        
        # Method 1: Delete in batches
        print("🗑️ Deleting nodes in batches...")
        batch_size = 1000
        deleted_total = 0
        
        while True:
            result = session.run(f"""
                MATCH (n) 
                WITH n LIMIT {batch_size}
                DETACH DELETE n
                RETURN count(n) as deleted
            """)
            
            deleted = result.single()["deleted"]
            deleted_total += deleted
            print(f"  Deleted batch: {deleted} nodes (total: {deleted_total})")
            
            if deleted == 0:
                break
        
        # Method 2: Force delete all relationships first
        print("🔗 Deleting all relationships...")
        result = session.run("MATCH ()-[r]->() DELETE r RETURN count(r) as deleted")
        deleted_rels = result.single()["deleted"]
        print(f"  Deleted {deleted_rels} relationships")
        
        # Method 3: Delete all remaining nodes
        print("🗑️ Deleting all remaining nodes...")
        result = session.run("MATCH (n) DELETE n RETURN count(n) as deleted")
        deleted_nodes = result.single()["deleted"]
        print(f"  Deleted {deleted_nodes} nodes")
        
        # Verify cleanup
        result = session.run("MATCH (n) RETURN count(n) as total")
        final_nodes = result.single()["total"]
        
        result = session.run("MATCH ()-[r]->() RETURN count(r) as total")
        final_rels = result.single()["total"]
        
        print(f"✅ Final state: {final_nodes} nodes, {final_rels} relationships")
        
        session.close()
        return final_nodes == 0 and final_rels == 0
        
    except Exception as e:
        print(f"❌ Error during force cleanup: {e}")
        return False

if __name__ == "__main__":
    success = force_cleanup_neo4j()
    if success:
        print("🎉 Neo4j database successfully cleaned!")
    else:
        print("💥 Cleanup failed - consider dropping the database")

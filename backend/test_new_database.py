#!/usr/bin/env python3

from services.neo4j_service import get_neo4j_service

def test_new_database():
    """Test the newly created zeroetl database."""
    try:
        print("🔍 Testing new zeroetl database...")
        
        service = get_neo4j_service()
        if not service.is_available():
            print("❌ Neo4j service not available")
            return False
        
        # Test connection to zeroetl database
        session = service.driver.session(database="zeroetl")
        
        # Check node count
        result = session.run("MATCH (n) RETURN count(n) as total")
        node_count = result.single()["total"]
        print(f"✅ New zeroetl database has {node_count} nodes")
        
        # Check relationship count
        result = session.run("MATCH ()-[r]->() RETURN count(r) as total")
        rel_count = result.single()["total"]
        print(f"✅ New zeroetl database has {rel_count} relationships")
        
        session.close()
        
        if node_count == 0 and rel_count == 0:
            print("🎉 Database is completely clean and ready!")
            return True
        else:
            print("⚠️ Database still has data")
            return False
        
    except Exception as e:
        print(f"❌ Error testing database: {e}")
        return False

if __name__ == "__main__":
    test_new_database()

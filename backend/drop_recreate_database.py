#!/usr/bin/env python3

from services.neo4j_service import get_neo4j_service

def drop_and_recreate_database():
    """Drop and recreate the zeroetl database."""
    try:
        print("🗑️ Dropping and recreating zeroetl database...")
        
        service = get_neo4j_service()
        if not service.is_available():
            print("❌ Neo4j service not available")
            return False
        
        # Connect to system database to drop/recreate
        system_session = service.driver.session(database="system")
        
        # Drop the database if it exists
        print("🗑️ Dropping zeroetl database...")
        try:
            system_session.run("DROP DATABASE zeroetl IF EXISTS")
            print("✅ Database dropped")
        except Exception as e:
            print(f"⚠️ Could not drop database: {e}")
        
        # Create the database
        print("🆕 Creating zeroetl database...")
        system_session.run("CREATE DATABASE zeroetl IF NOT EXISTS")
        print("✅ Database created")
        
        system_session.close()
        
        # Test connection to new database
        print("🔍 Testing connection to new database...")
        test_session = service.driver.session(database="zeroetl")
        result = test_session.run("MATCH (n) RETURN count(n) as total")
        node_count = result.single()["total"]
        print(f"✅ New database has {node_count} nodes")
        
        test_session.close()
        return True
        
    except Exception as e:
        print(f"❌ Error during database recreation: {e}")
        return False

if __name__ == "__main__":
    success = drop_and_recreate_database()
    if success:
        print("🎉 Database successfully recreated!")
    else:
        print("💥 Database recreation failed")

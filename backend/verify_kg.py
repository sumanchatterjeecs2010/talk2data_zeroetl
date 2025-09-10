#!/usr/bin/env python3

from services.neo4j_service import get_neo4j_service

def verify_knowledge_graph():
    """Verify what's actually in the knowledge graph."""
    try:
        print("🔍 Verifying Knowledge Graph Contents...")
        
        service = get_neo4j_service()
        if not service.is_available():
            print("❌ Neo4j service not available")
            return False
        
        session = service.driver.session(database="zeroetl")
        
        # Check total nodes
        result = session.run("MATCH (n) RETURN count(n) as total")
        total_nodes = result.single()["total"]
        print(f"📊 Total nodes: {total_nodes}")
        
        if total_nodes == 0:
            print("❌ No nodes found in database")
            session.close()
            return False
        
        # Get all node types
        result = session.run("MATCH (n) RETURN DISTINCT labels(n) as node_labels, count(n) as count ORDER BY count DESC")
        print("\n📈 Node Types:")
        for record in result:
            labels = record['node_labels']
            count = record['count']
            print(f"  {labels}: {count}")
        
        # Get all relationship types
        result = session.run("MATCH ()-[r]->() RETURN DISTINCT type(r) as rel_type, count(r) as count ORDER BY count DESC")
        print("\n🔗 Relationship Types:")
        for record in result:
            rel_type = record['rel_type']
            count = record['count']
            print(f"  {rel_type}: {count}")
        
        # Check for specific node types
        node_types = ['Document', 'Product', 'Procedure', 'BusinessMetric', 'Company', 'Schema', 'Table', 'Column']
        print("\n🔍 Specific Node Types:")
        for node_type in node_types:
            result = session.run(f"MATCH (n:{node_type}) RETURN count(n) as count")
            count = result.single()["count"]
            if count > 0:
                print(f"  {node_type}: {count}")
                
                # Show sample nodes
                if count <= 5:
                    result = session.run(f"MATCH (n:{node_type}) RETURN n.name as name, n.type as type LIMIT 3")
                    for record in result:
                        name = record['name']
                        node_type_val = record.get('type', 'N/A')
                        print(f"    - {name} (type: {node_type_val})")
        
        session.close()
        return True
        
    except Exception as e:
        print(f"❌ Error verifying knowledge graph: {e}")
        return False

if __name__ == "__main__":
    verify_knowledge_graph()

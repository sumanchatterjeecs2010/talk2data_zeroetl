#!/usr/bin/env python3

from services.neo4j_service import get_neo4j_service

def check_neo4j_contents():
    try:
        service = get_neo4j_service()
        print(f"Neo4j available: {service.is_available()}")
        
        if not service.is_available():
            print("❌ Neo4j service not available")
            return
            
        session = service.driver.session()
        
        # Check total node count
        result = session.run("MATCH (n) RETURN count(n) as total_nodes")
        total_nodes = result.single()["total_nodes"]
        print(f"Total nodes in database: {total_nodes}")
        
        if total_nodes == 0:
            print("❌ No nodes found in Neo4j database")
            session.close()
            return
            
        # Check node types
        result = session.run("MATCH (n) RETURN labels(n) as node_labels, count(n) as count ORDER BY count DESC")
        print("\nNode types and counts:")
        for record in result:
            print(f"  {record['node_labels']}: {record['count']}")
            
        # Check for Document nodes specifically
        result = session.run("MATCH (d:Document) RETURN count(d) as doc_count")
        doc_count = result.single()["doc_count"]
        print(f"\nDocument nodes: {doc_count}")
        
        if doc_count > 0:
            result = session.run("MATCH (d:Document) RETURN d.name as name LIMIT 5")
            print("Sample document names:")
            for record in result:
                print(f"  - {record['name']}")
        
        # Check for extracted entities
        result = session.run("MATCH (e) WHERE e.type = 'extracted_entity' RETURN count(e) as entity_count")
        entity_count = result.single()["entity_count"]
        print(f"\nExtracted entities: {entity_count}")
        
        session.close()
        
    except Exception as e:
        print(f"❌ Error checking Neo4j: {e}")

if __name__ == "__main__":
    check_neo4j_contents()

#!/usr/bin/env python3

from services.neo4j_service import get_neo4j_service
from services.duckdb_service import DuckDBService
from retrieval import DocumentRetriever

def test_knowledge_graph_refresh():
    try:
        print("🔄 Testing Knowledge Graph Refresh...")
        
        # Initialize services
        neo4j_service = get_neo4j_service()
        duckdb_service = DuckDBService()
        retriever = DocumentRetriever()
        
        print(f"Neo4j available: {neo4j_service.is_available()}")
        
        if not neo4j_service.is_available():
            print("❌ Neo4j service not available")
            return False
            
        # Get DuckDB catalog
        print("📊 Getting DuckDB catalog...")
        catalog = duckdb_service.get_catalog()
        print(f"Catalog schemas: {len(catalog.get('schemas', []))}")
        
        # Get RAG documents
        print("📄 Loading RAG documents...")
        rag_documents = retriever.load_documents()
        print(f"RAG documents loaded: {len(rag_documents)}")
        
        if rag_documents:
            print("Sample document sources:")
            for i, doc in enumerate(rag_documents[:3]):
                source = doc.get('metadata', {}).get('source', 'Unknown')
                print(f"  {i+1}. {source}")
        
        # Create knowledge graph
        print("🕸️ Creating knowledge graph...")
        success = neo4j_service.create_medtronics_knowledge_graph(catalog, rag_documents)
        
        if success:
            print("✅ Knowledge graph created successfully!")
            
            # Verify the results
            session = neo4j_service.driver.session()
            result = session.run("MATCH (n) RETURN labels(n) as node_labels, count(n) as count ORDER BY count DESC")
            print("\n📈 Knowledge Graph Contents:")
            for record in result:
                print(f"  {record['node_labels']}: {record['count']}")
            
            # Check for Document nodes
            result = session.run("MATCH (d:Document) RETURN count(d) as doc_count")
            doc_count = result.single()["doc_count"]
            print(f"\n📄 Document nodes: {doc_count}")
            
            if doc_count > 0:
                result = session.run("MATCH (d:Document) RETURN d.name as name LIMIT 3")
                print("Sample document names:")
                for record in result:
                    print(f"  - {record['name']}")
            
            session.close()
            return True
        else:
            print("❌ Failed to create knowledge graph")
            return False
            
    except Exception as e:
        print(f"❌ Error during knowledge graph refresh: {e}")
        return False

if __name__ == "__main__":
    test_knowledge_graph_refresh()

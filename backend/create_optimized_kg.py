#!/usr/bin/env python3

from services.neo4j_service import get_neo4j_service
from services.duckdb_service import DuckDBService
from retrieval import DocumentRetriever
import os

def create_optimized_knowledge_graph():
    """Create an optimized knowledge graph with only unique documents and relevant entities."""
    try:
        print("🚀 Creating Optimized Knowledge Graph...")
        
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
        
        # Get RAG documents and process only unique files
        print("📄 Processing RAG documents (unique files only)...")
        rag_documents = retriever.load_documents()
        print(f"Total document chunks loaded: {len(rag_documents)}")
        
        # Group by unique source files
        unique_files = {}
        for doc in rag_documents:
            source = doc.get('metadata', {}).get('source', 'Unknown')
            if source not in unique_files:
                unique_files[source] = {
                    'content': [],
                    'metadata': doc.get('metadata', {})
                }
            unique_files[source]['content'].append(doc.get('content', ''))
        
        print(f"📁 Processing {len(unique_files)} unique source files:")
        for source, data in unique_files.items():
            filename = os.path.basename(source)
            chunk_count = len(data['content'])
            print(f"  - {filename}: {chunk_count} chunks")
        
        # Create knowledge graph with optimized approach
        print("🕸️ Creating knowledge graph...")
        success = neo4j_service.create_medtronics_knowledge_graph(catalog, rag_documents)
        
        if success:
            print("✅ Optimized knowledge graph created successfully!")
            
            # Verify the results
            session = neo4j_service.driver.session()
            
            # Get node counts by type
            result = session.run("MATCH (n) RETURN labels(n) as node_labels, count(n) as count ORDER BY count DESC")
            print("\n📈 Knowledge Graph Contents:")
            total_nodes = 0
            for record in result:
                node_type = record['node_labels']
                count = record['count']
                total_nodes += count
                print(f"  {node_type}: {count}")
            
            # Get relationship counts
            result = session.run("MATCH ()-[r]->() RETURN type(r) as rel_type, count(r) as count ORDER BY count DESC")
            print("\n🔗 Relationships:")
            total_rels = 0
            for record in result:
                rel_type = record['rel_type']
                count = record['count']
                total_rels += count
                print(f"  {rel_type}: {count}")
            
            print(f"\n📊 Total: {total_nodes} nodes, {total_rels} relationships")
            
            # Check for Document nodes specifically
            result = session.run("MATCH (d:Document) RETURN count(d) as doc_count")
            doc_count = result.single()["doc_count"]
            print(f"\n📄 Document nodes: {doc_count}")
            
            if doc_count > 0:
                result = session.run("MATCH (d:Document) RETURN d.name as name, d.chunk_count as chunks LIMIT 5")
                print("Sample documents:")
                for record in result:
                    filename = os.path.basename(record['name'])
                    chunks = record['chunks']
                    print(f"  - {filename}: {chunks} chunks")
            
            session.close()
            return True
        else:
            print("❌ Failed to create knowledge graph")
            return False
            
    except Exception as e:
        print(f"❌ Error during knowledge graph creation: {e}")
        return False

if __name__ == "__main__":
    create_optimized_knowledge_graph()

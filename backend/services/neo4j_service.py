"""
Neo4j Knowledge Graph Service for Talk2Data
Handles entity extraction, relationship mapping, and knowledge graph operations.
"""

import os
import sys
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import json
from datetime import datetime

# Add backend directory to Python path
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BACKEND_DIR))

from config.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, NEO4J_DB
from config.logging_config import app_logger as logger

try:
    from neo4j import GraphDatabase
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False
    logger.warning("Neo4j driver not available. Knowledge Graph features will be disabled.")


class Neo4jService:
    """Service for managing Neo4j knowledge graph operations."""
    
    def __init__(self):
        """Initialize Neo4j service."""
        self.driver = None
        self.is_connected = False
        
        if not NEO4J_AVAILABLE:
            logger.error("Neo4j driver not available. Cannot initialize Neo4j service.")
            return
            
        try:
            self.driver = GraphDatabase.driver(
                NEO4J_URI,
                auth=(NEO4J_USER, NEO4J_PASSWORD)
            )
            # Test connection
            with self.driver.session(database=NEO4J_DB) as session:
                session.run("RETURN 1")
            self.is_connected = True
            logger.info(f"Successfully connected to Neo4j database: {NEO4J_DB}")
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {str(e)}")
            self.is_connected = False
    
    def close(self):
        """Close Neo4j connection."""
        if self.driver:
            self.driver.close()
            self.is_connected = False
            logger.info("Neo4j connection closed")
    
    def is_available(self) -> bool:
        """Check if Neo4j service is available and connected."""
        return NEO4J_AVAILABLE and self.is_connected
    
    def create_medtronics_knowledge_graph(self, duckdb_catalog: Dict[str, Any], rag_documents: List[Dict[str, Any]] = None) -> bool:
        """
        Create Medtronics knowledge graph from DuckDB catalog and RAG documents.
        
        Args:
            duckdb_catalog: DuckDB catalog with schemas, tables, and columns
            rag_documents: List of RAG documents with metadata
            
        Returns:
            bool: True if successful, False otherwise
        """
        if not self.is_available():
            logger.error("Neo4j service not available")
            return False
        
        try:
            with self.driver.session(database=NEO4J_DB) as session:
                # Clear existing data
                session.run("MATCH (n) DETACH DELETE n")
                logger.info("Cleared existing knowledge graph")
                
                # Create entities from DuckDB catalog
                self._create_structured_data_entities(session, duckdb_catalog)
                
                # Create entities from RAG documents
                if rag_documents:
                    self._create_document_entities(session, rag_documents)
                
                # Create relationships
                self._create_relationships(session)
                
                logger.info("Successfully created Medtronics knowledge graph")
                return True
                
        except Exception as e:
            logger.error(f"Failed to create knowledge graph: {str(e)}")
            return False
    
    def _create_structured_data_entities(self, session, catalog: Dict[str, Any]):
        """Create entities from structured data (DuckDB catalog)."""
        logger.info("Creating structured data entities...")
        
        for schema in catalog.get('schemas', []):
            schema_name = schema['name']
            
            # Create schema entity
            session.run("""
                CREATE (s:Schema {name: $name, type: 'structured_data'})
            """, name=schema_name)
            
            for table in schema.get('tables', []):
                table_name = table['name']
                full_table_name = f"{schema_name}.{table_name}"
                
                # Create table entity
                session.run("""
                    CREATE (t:Table {name: $name, full_name: $full_name, schema: $schema, type: 'structured_data'})
                """, name=table_name, full_name=full_table_name, schema=schema_name)
                
                # Create relationship between schema and table
                session.run("""
                    MATCH (s:Schema {name: $schema_name})
                    MATCH (t:Table {full_name: $full_name})
                    CREATE (s)-[:CONTAINS]->(t)
                """, schema_name=schema_name, full_name=full_table_name)
                
                # Create column entities and relationships
                for column in table.get('columns', []):
                    column_name = column['name']
                    column_type = column['type']
                    
                    session.run("""
                        CREATE (c:Column {name: $name, type: $type, table: $table, type: 'structured_data'})
                    """, name=column_name, type=column_type, table=full_table_name)
                    
                    # Create relationship between table and column
                    session.run("""
                        MATCH (t:Table {full_name: $table})
                        MATCH (c:Column {name: $column_name, table: $table})
                        CREATE (t)-[:HAS_COLUMN]->(c)
                    """, table=full_table_name, column_name=column_name)
                
                # Create domain-specific entities based on table names
                self._create_domain_entities(session, table_name, full_table_name, table.get('columns', []))
    
    def _create_domain_entities(self, session, table_name: str, full_table_name: str, columns: List[Dict]):
        """Create domain-specific entities for Medtronics data."""
        # Extract column names for entity creation
        column_names = [col['name'].lower() for col in columns]
        
        # Create product entities
        if 'product' in table_name.lower() or 'device' in table_name.lower():
            session.run("""
                CREATE (p:Product {name: $name, source_table: $table, type: 'medical_device'})
            """, name=table_name, table=full_table_name)
            
            # Link to table
            session.run("""
                MATCH (t:Table {full_name: $table})
                MATCH (p:Product {source_table: $table})
                CREATE (t)-[:DESCRIBES]->(p)
            """, table=full_table_name)
        
        # Create hospital entities
        if 'hospital' in table_name.lower():
            session.run("""
                CREATE (h:Hospital {name: $name, source_table: $table, type: 'healthcare_facility'})
            """, name=table_name, table=full_table_name)
            
            session.run("""
                MATCH (t:Table {full_name: $table})
                MATCH (h:Hospital {source_table: $table})
                CREATE (t)-[:DESCRIBES]->(h)
            """, table=full_table_name)
        
        # Create procedure entities
        if 'procedure' in table_name.lower():
            session.run("""
                CREATE (pr:Procedure {name: $name, source_table: $table, type: 'medical_procedure'})
            """, name=table_name, table=full_table_name)
            
            session.run("""
                MATCH (t:Table {full_name: $table})
                MATCH (pr:Procedure {source_table: $table})
                CREATE (t)-[:DESCRIBES]->(pr)
            """, table=full_table_name)
        
        # Create sales entities
        if 'sales' in table_name.lower():
            session.run("""
                CREATE (s:Sales {name: $name, source_table: $table, type: 'business_metric'})
            """, name=table_name, table=full_table_name)
            
            session.run("""
                MATCH (t:Table {full_name: $table})
                MATCH (s:Sales {source_table: $table})
                CREATE (t)-[:DESCRIBES]->(s)
            """, table=full_table_name)
    
    def _create_document_entities(self, session, documents: List[Dict[str, Any]]):
        """Create entities from RAG documents - optimized to process unique files only."""
        logger.info("Creating document entities (optimized)...")
        
        # Group documents by source file to avoid processing chunks individually
        documents_by_source = {}
        for doc in documents:
            source = doc.get('metadata', {}).get('source', 'Unknown')
            if source not in documents_by_source:
                documents_by_source[source] = {
                    'content': [],
                    'metadata': doc.get('metadata', {})
                }
            documents_by_source[source]['content'].append(doc.get('content', ''))
        
        logger.info(f"Processing {len(documents_by_source)} unique source files instead of {len(documents)} chunks")
        
        # Track all unique entities to avoid duplicates
        all_entities = set()
        
        for source, doc_data in documents_by_source.items():
            # Combine all content from the same source file
            combined_content = ' '.join(doc_data['content'])
            
            # Create document entity (one per source file)
            session.run("""
                CREATE (d:Document {name: $name, source: $source, type: 'unstructured_data', 
                        chunk_count: $chunk_count})
            """, name=source, source=source, chunk_count=len(doc_data['content']))
            
            # Extract entities from combined content
            entities = self._extract_entities_from_text(combined_content)
            
            for entity_type, entity_name in entities:
                # Create unique entity key to avoid duplicates
                entity_key = f"{entity_type}:{entity_name}"
                if entity_key not in all_entities:
                    all_entities.add(entity_key)
                    
                    # Create entity with MERGE to avoid duplicates
                    session.run(f"""
                        MERGE (e:{entity_type} {{name: $name, type: 'extracted_entity'}})
                    """, name=entity_name)
                
                # Create relationship with document (MERGE to avoid duplicate relationships)
                # Use dynamic query for different entity types
                query = f"""
                    MATCH (d:Document {{source: $source}})
                    MATCH (e:{entity_type} {{name: $entity_name}})
                    MERGE (d)-[:MENTIONS]->(e)
                """
                session.run(query, source=source, entity_name=entity_name)
        
        logger.info(f"Created {len(all_entities)} unique entities from {len(documents_by_source)} documents")
    
    def _extract_entities_from_text(self, text: str) -> List[Tuple[str, str]]:
        """Extract entities from text content - enhanced and focused on business relevance."""
        entities = []
        text_lower = text.lower()
        
        # Medical device keywords (more comprehensive)
        device_keywords = {
            'pacemaker': 'Pacemaker',
            'insulin pump': 'Insulin Pump', 
            'neurostim': 'NeuroStim',
            'neurostimulator': 'NeuroStimulator',
            'implant': 'Implant',
            'cardiac': 'Cardiac Device',
            'diabetes': 'Diabetes Device',
            'neurological': 'Neurological Device'
        }
        
        for keyword, entity_name in device_keywords.items():
            if keyword in text_lower:
                entities.append(('Product', entity_name))
        
        # Medical procedure keywords
        procedure_keywords = {
            'surgery': 'Surgery',
            'procedure': 'Medical Procedure',
            'trial': 'Clinical Trial',
            'clinical': 'Clinical Study',
            'treatment': 'Treatment',
            'therapy': 'Therapy',
            'implantation': 'Implantation'
        }
        
        for keyword, entity_name in procedure_keywords.items():
            if keyword in text_lower:
                entities.append(('Procedure', entity_name))
        
        # Business keywords
        business_keywords = {
            'revenue': 'Revenue',
            'sales': 'Sales',
            'profit': 'Profit',
            'cost': 'Cost',
            'financial': 'Financial Performance',
            'market': 'Market Analysis',
            'growth': 'Growth',
            'strategy': 'Business Strategy'
        }
        
        for keyword, entity_name in business_keywords.items():
            if keyword in text_lower:
                entities.append(('BusinessMetric', entity_name))
        
        # Company-specific keywords
        company_keywords = {
            'medtronic': 'Medtronic',
            'medtronics': 'Medtronic',
            'mdt': 'Medtronic'
        }
        
        for keyword, entity_name in company_keywords.items():
            if keyword in text_lower:
                entities.append(('Company', entity_name))
        
        # Remove duplicates while preserving order
        seen = set()
        unique_entities = []
        for entity in entities:
            if entity not in seen:
                seen.add(entity)
                unique_entities.append(entity)
        
        return unique_entities
    
    def _create_relationships(self, session):
        """Create relationships between entities."""
        logger.info("Creating entity relationships...")
        
        # Create relationships between products and procedures
        session.run("""
            MATCH (p:Product), (pr:Procedure)
            WHERE p.type = 'medical_device' AND pr.type = 'medical_procedure'
            CREATE (p)-[:USED_IN]->(pr)
        """)
        
        # Create relationships between products and sales
        session.run("""
            MATCH (p:Product), (s:Sales)
            WHERE p.type = 'medical_device' AND s.type = 'business_metric'
            CREATE (p)-[:HAS_SALES]->(s)
        """)
        
        # Create relationships between hospitals and procedures
        session.run("""
            MATCH (h:Hospital), (pr:Procedure)
            WHERE h.type = 'healthcare_facility' AND pr.type = 'medical_procedure'
            CREATE (h)-[:PERFORMS]->(pr)
        """)
    
    def enhance_intent_classification(self, query: str) -> Dict[str, Any]:
        """
        Enhance intent classification using knowledge graph.
        
        Args:
            query: User query string
            
        Returns:
            Dict with enhanced classification information
        """
        if not self.is_available():
            return {"enhanced": False, "reason": "Neo4j not available"}
        
        try:
            with self.driver.session(database=NEO4J_DB) as session:
                # Find entities mentioned in query
                entities = self._find_entities_in_query(session, query)
                
                # Determine intent based on entity types
                intent_hints = self._analyze_entity_intent(entities)
                
                return {
                    "enhanced": True,
                    "entities": entities,
                    "intent_hints": intent_hints,
                    "confidence": self._calculate_confidence(entities, intent_hints)
                }
                
        except Exception as e:
            logger.error(f"Failed to enhance intent classification: {str(e)}")
            return {"enhanced": False, "reason": str(e)}
    
    def _find_entities_in_query(self, session, user_query: str) -> List[Dict[str, Any]]:
        """Find entities mentioned in the query."""
        query_lower = user_query.lower()
        entities = []
        
        # Search for entities in the knowledge graph
        result = session.run("""
            MATCH (e)
            WHERE toLower(e.name) CONTAINS $user_query OR $user_query CONTAINS toLower(e.name)
            RETURN e.name as name, labels(e) as types, e.type as entity_type
        """, user_query=query_lower)
        
        for record in result:
            entities.append({
                "name": record["name"],
                "types": record["types"],
                "entity_type": record["entity_type"]
            })
        
        return entities
    
    def _analyze_entity_intent(self, entities: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze entities to determine intent hints."""
        intent_hints = {
            "has_structured_data": False,
            "has_unstructured_data": False,
            "has_hybrid_potential": False,
            "entity_types": set()
        }
        
        for entity in entities:
            entity_type = entity.get("entity_type", "")
            types = entity.get("types", [])
            
            if entity_type == "structured_data" or "Table" in types or "Column" in types:
                intent_hints["has_structured_data"] = True
            
            if entity_type == "unstructured_data" or "Document" in types:
                intent_hints["has_unstructured_data"] = True
            
            intent_hints["entity_types"].update(types)
        
        # Determine if hybrid intent is likely
        intent_hints["has_hybrid_potential"] = (
            intent_hints["has_structured_data"] and 
            intent_hints["has_unstructured_data"]
        )
        
        intent_hints["entity_types"] = list(intent_hints["entity_types"])
        
        return intent_hints
    
    def _calculate_confidence(self, entities: List[Dict], intent_hints: Dict) -> float:
        """Calculate confidence score for intent classification."""
        if not entities:
            return 0.0
        
        base_confidence = min(len(entities) * 0.2, 1.0)
        
        if intent_hints["has_hybrid_potential"]:
            base_confidence += 0.3
        
        return min(base_confidence, 1.0)
    
    def get_related_entities(self, user_query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get entities related to the query.
        
        Args:
            user_query: User query
            limit: Maximum number of related entities to return
            
        Returns:
            List of related entities
        """
        if not self.is_available():
            return []
        
        try:
            with self.driver.session(database=NEO4J_DB) as session:
                result = session.run("""
                    MATCH (e)
                    WHERE toLower(e.name) CONTAINS $user_query OR $user_query CONTAINS toLower(e.name)
                    OPTIONAL MATCH (e)-[r]-(related)
                    RETURN e.name as entity_name, 
                           labels(e) as entity_types,
                           e.type as entity_type,
                           collect(DISTINCT {name: related.name, type: labels(related), relationship: type(r)}) as related_entities
                    LIMIT $limit
                """, user_query=user_query.lower(), limit=limit)
                
                entities = []
                for record in result:
                    entities.append({
                        "name": record["entity_name"],
                        "types": record["entity_types"],
                        "entity_type": record["entity_type"],
                        "related_entities": record["related_entities"]
                    })
                
                return entities
                
        except Exception as e:
            logger.error(f"Failed to get related entities: {str(e)}")
            return []

    def suggest_optimal_tables(self, user_query: str, available_tables: List[str]) -> Dict[str, Any]:
        """
        Suggest optimal tables/views for DuckDB queries based on Neo4j knowledge graph.
        
        Args:
            user_query: The user's query string
            available_tables: List of available tables/views in DuckDB
            
        Returns:
            Dictionary containing table suggestions with relevance scores
        """
        if not self.is_available():
            return {"suggestions": [], "error": "Neo4j not available"}
            
        try:
            with self.driver.session(database=NEO4J_DB) as session:
                # Find entities mentioned in the query
                entities = self._find_entities_in_query(user_query)
                
                if not entities:
                    return {"suggestions": [], "message": "No entities found in query"}
                
                # Get table suggestions based on entity relationships
                query = """
                MATCH (e)-[r]-(related)
                WHERE e.name IN $entities
                WITH e, related, r
                MATCH (related)-[:HAS_SALES|:USED_IN|:PERFORMS*0..2]-(table)
                WHERE table.type = 'table' OR table.type = 'view'
                RETURN DISTINCT 
                    table.name as table_name,
                    table.type as table_type,
                    e.name as source_entity,
                    e.type as entity_type,
                    related.name as related_entity,
                    related.type as related_type,
                    type(r) as relationship_type,
                    count(*) as relevance_score
                ORDER BY relevance_score DESC
                LIMIT 10
                """
                
                result = session.run(query, entities=entities)
                
                suggestions = []
                for record in result:
                    table_name = record["table_name"]
                    # Only suggest tables that are actually available
                    if table_name in available_tables:
                        suggestion = {
                            "table_name": table_name,
                            "table_type": record["table_type"],
                            "relevance_score": record["relevance_score"],
                            "source_entity": record["source_entity"],
                            "entity_type": record["entity_type"],
                            "related_entity": record["related_entity"],
                            "related_type": record["related_type"],
                            "relationship_type": record["relationship_type"],
                            "reasoning": f"Table '{table_name}' is relevant because {record['source_entity']} ({record['entity_type']}) is connected to {record['related_entity']} ({record['related_type']}) via {record['relationship_type']}"
                        }
                        suggestions.append(suggestion)
                
                # If no specific table matches, suggest based on entity types
                if not suggestions:
                    suggestions = self._suggest_tables_by_entity_type(entities, available_tables)
                
                return {
                    "suggestions": suggestions,
                    "query_entities": entities,
                    "total_suggestions": len(suggestions)
                }
                
        except Exception as e:
            logger.error(f"Failed to suggest optimal tables: {e}")
            return {"suggestions": [], "error": str(e)}

    def _suggest_tables_by_entity_type(self, entities: List[str], available_tables: List[str]) -> List[Dict[str, Any]]:
        """
        Suggest tables based on entity types when no direct relationships are found.
        
        Args:
            entities: List of entity names found in query
            available_tables: List of available tables/views
            
        Returns:
            List of table suggestions with reasoning
        """
        suggestions = []
        
        # Check for specific product names
        for entity in entities:
            entity_lower = entity.lower()
            if "pacemaker" in entity_lower:
                if "vw_sales_devices" in available_tables:
                    suggestions.append({
                        "table_name": "vw_sales_devices",
                        "table_type": "view",
                        "relevance_score": 10,
                        "source_entity": entity,
                        "entity_type": "medical_device",
                        "reasoning": f"Entity '{entity}' is a pacemaker device, suggesting vw_sales_devices table"
                    })
            elif "insulin" in entity_lower or "pump" in entity_lower:
                if "vw_sales_devices" in available_tables:
                    suggestions.append({
                        "table_name": "vw_sales_devices",
                        "table_type": "view",
                        "relevance_score": 10,
                        "source_entity": entity,
                        "entity_type": "medical_device",
                        "reasoning": f"Entity '{entity}' is an insulin pump device, suggesting vw_sales_devices table"
                    })
            elif "neurostim" in entity_lower or "neuro" in entity_lower:
                if "vw_sales_devices" in available_tables:
                    suggestions.append({
                        "table_name": "vw_sales_devices",
                        "table_type": "view",
                        "relevance_score": 10,
                        "source_entity": entity,
                        "entity_type": "medical_device",
                        "reasoning": f"Entity '{entity}' is a neurostimulation device, suggesting vw_sales_devices table"
                    })
            elif "sales" in entity_lower or "revenue" in entity_lower:
                if "vw_sales_devices" in available_tables:
                    suggestions.append({
                        "table_name": "vw_sales_devices",
                        "table_type": "view",
                        "relevance_score": 8,
                        "source_entity": entity,
                        "entity_type": "business_metric",
                        "reasoning": f"Entity '{entity}' relates to sales/revenue, suggesting vw_sales_devices table"
                    })
                elif "medtronics_sales" in available_tables:
                    suggestions.append({
                        "table_name": "medtronics_sales",
                        "table_type": "table",
                        "relevance_score": 7,
                        "source_entity": entity,
                        "entity_type": "business_metric",
                        "reasoning": f"Entity '{entity}' relates to sales/revenue, suggesting medtronics_sales table"
                    })
        
        # Remove duplicates and sort by relevance score
        seen_tables = set()
        unique_suggestions = []
        for suggestion in suggestions:
            if suggestion["table_name"] not in seen_tables:
                unique_suggestions.append(suggestion)
                seen_tables.add(suggestion["table_name"])
        
        return sorted(unique_suggestions, key=lambda x: x["relevance_score"], reverse=True)
    
    async def create_entity(self, name: str, entity_type: str, properties: Dict[str, Any] = None) -> bool:
        """
        Create a single entity node in the Neo4j knowledge graph.
        
        Args:
            name: Entity name
            entity_type: Type of entity (e.g., 'product', 'customer', 'device')
            properties: Additional properties for the entity
            
        Returns:
            bool: True if successful, False otherwise
        """
        if not self.is_available():
            logger.warning("Neo4j service not available, skipping entity creation")
            return False
        
        try:
            with self.driver.session(database=NEO4J_DB) as session:
                # Prepare properties
                props = properties or {}
                props['name'] = name
                props['type'] = entity_type
                props['created_at'] = datetime.now().isoformat()
                
                # Create entity node
                query = """
                MERGE (e:Entity {name: $name, type: $type})
                SET e += $properties
                RETURN e
                """
                
                result = session.run(query, name=name, type=entity_type, properties=props)
                result.single()  # Execute the query
                
                logger.info(f"Created entity: {name} (type: {entity_type})")
                return True
                
        except Exception as e:
            logger.warning(f"Failed to create entity {name}: {str(e)}")
            return False
    
    def generate_hybrid_explanation(self, query: str, duckdb_result: Dict, rag_results: List[Dict], relationships: List[Dict]) -> str:
        """
        Generate contextual explanation for hybrid queries.
        
        Args:
            query: Original user query
            duckdb_result: Results from DuckDB
            rag_results: Results from RAG
            relationships: Entity relationships from Neo4j
            
        Returns:
            Contextual explanation string
        """
        if not self.is_available():
            return "Knowledge graph not available for enhanced explanation."
        
        explanation_parts = []
        
        # Add structured data context
        if duckdb_result and "table_names" in duckdb_result:
            table_names = duckdb_result["table_names"]
            if table_names:
                explanation_parts.append(f"Based on the structured data from {', '.join(table_names)}")
        
        # Add document context
        if rag_results:
            doc_sources = [doc.get('metadata', {}).get('source', 'Unknown') for doc in rag_results]
            # Remove duplicates while preserving order
            unique_doc_sources = list(dict.fromkeys(doc_sources))
            if unique_doc_sources:
                explanation_parts.append(f"and information from documents: {', '.join(unique_doc_sources)}")
        
        # Add relationship context
        if relationships:
            explanation_parts.append("The data shows relationships between:")
            for rel in relationships[:3]:  # Limit to first 3 relationships
                explanation_parts.append(f"- {rel.get('name', 'Unknown entity')}")
        
        if explanation_parts:
            return " ".join(explanation_parts) + "."
        else:
            return "Combined analysis from structured data and documents."


# Global instance
neo4j_service = None

def get_neo4j_service() -> Neo4jService:
    """Get global Neo4j service instance."""
    global neo4j_service
    if neo4j_service is None:
        neo4j_service = Neo4jService()
    return neo4j_service

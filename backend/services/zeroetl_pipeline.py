"""
ZeroETL Pipeline Service

This service provides intelligent CSV analysis and automated view creation
across multiple data layers (demo, federation, analytics, semantic).
"""

import os
import logging
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Optional
from services.llm_factory import LLMFactory
from services.duckdb_service import DuckDBService
from services.neo4j_service import Neo4jService

logger = logging.getLogger(__name__)

class ZeroETLPipeline:
    """ZeroETL pipeline for intelligent CSV processing and view creation"""
    
    def __init__(self, provider: str, model: str, duckdb_service: DuckDBService, neo4j_service: Optional[Neo4jService] = None):
        self.llm_service = LLMFactory.create_service(provider=provider, model=model)
        self.duckdb_service = duckdb_service
        self.neo4j_service = neo4j_service
        self.created_views = []
    
    async def process_new_csv(self, csv_path: str, business_context: str = "", user_id: str = "default") -> Dict[str, Any]:
        """
        Process a new CSV file through the ZeroETL pipeline
        
        Args:
            csv_path: Path to the CSV file
            business_context: Business context for the data
            user_id: User ID for tracking
            
        Returns:
            Dictionary with processing results
        """
        try:
            logger.info(f"Starting ZeroETL processing for {csv_path}")
            self.created_views = []
            
            # Step 1: Analyze CSV structure
            logger.info("Step 1: Analyzing CSV structure")
            csv_analysis = await self._analyze_csv_structure(csv_path)
            logger.info(f"CSV analysis completed: {csv_analysis.get('business_domain', 'Unknown')} domain")
            
            # Step 2: Extract business entities
            logger.info("Step 2: Extracting business entities")
            business_entities = await self._extract_business_entities(csv_analysis, business_context)
            logger.info(f"Extracted {len(business_entities.get('entities', []))} business entities")
            
            # Step 3: Create intelligent views
            logger.info("Step 3: Creating intelligent views")
            await self._create_intelligent_views(csv_path, csv_analysis, business_entities)
            logger.info(f"Created {len(self.created_views)} views across all layers")
            
            # Step 4: Update knowledge graph
            logger.info("Step 4: Updating knowledge graph")
            if self.neo4j_service and self.neo4j_service.is_available():
                await self._update_knowledge_graph(business_entities)
                logger.info("Updated Neo4j knowledge graph")
            else:
                logger.info("Neo4j not available, skipping knowledge graph update")
            
            return {
                "status": "success",
                "message": f"Successfully processed CSV through ZeroETL pipeline",
                "views_created": self.created_views,
                "business_domain": csv_analysis.get("business_domain", "Unknown"),
                "entities_added": len(business_entities.get("entities", [])),
                "file_name": Path(csv_path).name
            }
            
        except Exception as e:
            logger.error(f"ZeroETL processing failed: {str(e)}")
            return {
                "status": "error",
                "message": f"Failed to process CSV: {str(e)}",
                "views_created": self.created_views,
                "business_domain": "Unknown",
                "entities_added": 0,
                "file_name": Path(csv_path).name
            }
    
    async def _analyze_csv_structure(self, csv_path: str) -> Dict[str, Any]:
        """Use LLM to analyze CSV structure and infer business meaning"""
        try:
            # Read CSV and get basic stats
            df = pd.read_csv(csv_path, encoding='utf-8')
            sample_data = df.head(5).to_dict('records')
            
            # Get column statistics
            numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
            text_cols = df.select_dtypes(include=['object']).columns.tolist()
            date_cols = df.select_dtypes(include=['datetime64']).columns.tolist()
            
            analysis_prompt = f"""
            Analyze this CSV file and determine:
            1. Business domain (e.g., sales, healthcare, finance, etc.)
            2. Key business entities and their relationships
            3. Potential analytics opportunities
            4. Suggested view structures for federation, analytics, and semantic layers
            
            CSV Structure:
            - Columns: {list(df.columns)}
            - Rows: {len(df)}
            - Numeric columns: {numeric_cols}
            - Text columns: {text_cols}
            - Date columns: {date_cols}
            
            Sample data (first 5 rows):
            {sample_data}
            
            Please provide a structured analysis in JSON format with:
            - business_domain: string
            - key_entities: list of entity names
            - relationships: list of relationship descriptions
            - analytics_opportunities: list of potential analytics
            - suggested_views: object with federation, analytics, and semantic view suggestions
            """
            
            response = await self.llm_service.generate_with_context(analysis_prompt)
            
            # Extract content from response
            if isinstance(response, dict) and "content" in response:
                content = response["content"]
            else:
                content = str(response)
            
            # Try to parse JSON response
            try:
                import json
                analysis = json.loads(content)
            except:
                # Fallback to simple analysis
                analysis = {
                    "business_domain": "General",
                    "key_entities": list(df.columns),
                    "relationships": [],
                    "analytics_opportunities": [],
                    "suggested_views": {
                        "federation": [],
                        "analytics": [],
                        "semantic": []
                    }
                }
            
            return analysis
            
        except Exception as e:
            logger.error(f"CSV analysis failed: {str(e)}")
            return {
                "business_domain": "Unknown",
                "key_entities": [],
                "relationships": [],
                "analytics_opportunities": [],
                "suggested_views": {
                    "federation": [],
                    "analytics": [],
                    "semantic": []
                }
            }
    
    async def _extract_business_entities(self, csv_analysis: Dict[str, Any], business_context: str) -> Dict[str, Any]:
        """Extract business entities and relationships for knowledge graph"""
        try:
            entities = csv_analysis.get("key_entities", [])
            relationships = csv_analysis.get("relationships", [])
            
            # Create entity objects
            entity_objects = []
            for entity in entities:
                entity_objects.append({
                    "name": entity,
                    "type": "business_entity",
                    "properties": {
                        "source": "csv_analysis",
                        "domain": csv_analysis.get("business_domain", "Unknown")
                    }
                })
            
            return {
                "entities": entity_objects,
                "relationships": relationships,
                "domain": csv_analysis.get("business_domain", "Unknown")
            }
            
        except Exception as e:
            logger.error(f"Business entity extraction failed: {str(e)}")
            return {
                "entities": [],
                "relationships": [],
                "domain": "Unknown"
            }
    
    async def _create_intelligent_views(self, csv_path: str, analysis: Dict[str, Any], entities: Dict[str, Any]):
        """Create views across federation, analytics, and semantic layers"""
        # Generate table name from file
        table_name = self._generate_table_name(Path(csv_path).name)
        
        # Ensure schemas exist
        try:
            self.duckdb_service.con.execute("CREATE SCHEMA IF NOT EXISTS federation")
            self.duckdb_service.con.execute("CREATE SCHEMA IF NOT EXISTS analytics")
            self.duckdb_service.con.execute("CREATE SCHEMA IF NOT EXISTS semantic")
            logger.info("Ensured schemas exist")
        except Exception as e:
            logger.warning(f"Failed to create schemas: {str(e)}")
        
        # Create raw data view in demo schema (this should always succeed)
        try:
            await self._create_demo_view(csv_path, table_name)
            logger.info(f"Successfully created demo view: {table_name}")
        except Exception as e:
            logger.error(f"Failed to create demo view: {str(e)}")
            raise  # Demo view creation is critical, so we raise on failure
        
        # Create layered views (these are optional and can fail gracefully)
        try:
            # Create federation views (cross-source joins)
            await self._create_federation_views(table_name, analysis, entities)
        except Exception as e:
            logger.warning(f"Failed to create federation views: {str(e)}")
        
        try:
            # Create analytics views (aggregations)
            await self._create_analytics_views(table_name, analysis, entities)
        except Exception as e:
            logger.warning(f"Failed to create analytics views: {str(e)}")
        
        try:
            # Create semantic views (business KPIs)
            await self._create_semantic_views(table_name, analysis, entities)
        except Exception as e:
            logger.warning(f"Failed to create semantic views: {str(e)}")
    
    async def _create_demo_view(self, csv_path: str, table_name: str):
        """Create raw data view in demo schema directly"""
        try:
            logger.info(f"Creating demo view for {table_name} from {csv_path}")
            
            # Create the view directly with explicit CSV parameters
            view_sql = f"""
            CREATE OR REPLACE VIEW demo.{table_name} AS
            SELECT * FROM read_csv('{csv_path}',
                header=true,
                delim=',',
                quote='"',
                escape='"',
                null_padding=true,
                ignore_errors=true
            )
            """
            
            logger.info(f"Executing SQL: {view_sql}")
            self.duckdb_service.con.execute(view_sql)
            logger.info(f"SQL executed successfully")
            
            self.created_views.append({
                "schema": "demo",
                "view_name": table_name,
                "type": "raw_data",
                "description": "Raw CSV data view"
            })
            logger.info(f"Successfully created demo.{table_name} view")
            
        except Exception as e:
            logger.error(f"Error creating demo view: {str(e)}")
            logger.error(f"CSV path: {csv_path}")
            logger.error(f"Table name: {table_name}")
            raise
    
    async def _create_federation_views(self, table_name: str, analysis: Dict[str, Any], entities: Dict[str, Any]):
        """Create federation views (cross-source joins)"""
        try:
            # Create schema if it doesn't exist
            self.duckdb_service.con.execute("CREATE SCHEMA IF NOT EXISTS federation")
            
            # For now, create a simple federation view
            # In a real implementation, this would join with other data sources
            federation_sql = f"""
            CREATE OR REPLACE VIEW federation.vw_{table_name}_summary AS
            SELECT 
                *,
                'federated' as data_source
            FROM demo.{table_name}
            """
            
            self.duckdb_service.con.execute(federation_sql)
            
            self.created_views.append({
                "schema": "federation",
                "view_name": f"vw_{table_name}_summary",
                "type": "federation",
                "description": "Federated view with cross-source data"
            })
            
            logger.info(f"Created federation view: vw_{table_name}_summary")
            
        except Exception as e:
            logger.warning(f"Failed to create federation views: {str(e)}")
    
    async def _create_analytics_views(self, table_name: str, analysis: Dict[str, Any], entities: Dict[str, Any]):
        """Create analytics views (aggregations and metrics)"""
        try:
            # Create schema if it doesn't exist
            self.duckdb_service.con.execute("CREATE SCHEMA IF NOT EXISTS analytics")
            
            # Create a simple analytics view with basic aggregations
            analytics_sql = f"""
            CREATE OR REPLACE VIEW analytics.vw_{table_name}_metrics AS
            SELECT 
                COUNT(*) as total_records,
                'Analytics metrics' as metric_type
            FROM demo.{table_name}
            """
            
            self.duckdb_service.con.execute(analytics_sql)
            
            self.created_views.append({
                "schema": "analytics",
                "view_name": f"vw_{table_name}_metrics",
                "type": "analytics",
                "description": "Analytics view with aggregated metrics"
            })
            
            logger.info(f"Created analytics view: vw_{table_name}_metrics")
            
        except Exception as e:
            logger.warning(f"Failed to create analytics views: {str(e)}")
    
    async def _create_semantic_views(self, table_name: str, analysis: Dict[str, Any], entities: Dict[str, Any]):
        """Create semantic views (business KPIs)"""
        try:
            # Create schema if it doesn't exist
            self.duckdb_service.con.execute("CREATE SCHEMA IF NOT EXISTS semantic")
            
            # Create a simple semantic view
            semantic_sql = f"""
            CREATE OR REPLACE VIEW semantic.vw_{table_name}_kpis AS
            SELECT 
                'Total Records' as kpi_name,
                COUNT(*) as kpi_value,
                'Count' as kpi_unit
            FROM demo.{table_name}
            """
            
            self.duckdb_service.con.execute(semantic_sql)
            
            self.created_views.append({
                "schema": "semantic",
                "view_name": f"vw_{table_name}_kpis",
                "type": "semantic",
                "description": "Semantic view with business KPIs"
            })
            
            logger.info(f"Created semantic view: vw_{table_name}_kpis")
            
        except Exception as e:
            logger.warning(f"Failed to create semantic views: {str(e)}")
    
    async def _update_knowledge_graph(self, business_entities: Dict[str, Any]):
        """Update Neo4j knowledge graph with new entities"""
        try:
            if not self.neo4j_service or not self.neo4j_service.is_available():
                return
            
            entities = business_entities.get("entities", [])
            for entity in entities:
                # Create entity node in Neo4j
                await self.neo4j_service.create_entity(
                    entity["name"],
                    entity["type"],
                    entity.get("properties", {})
                )
            
            logger.info(f"Updated knowledge graph with {len(entities)} entities")
            
        except Exception as e:
            logger.warning(f"Failed to update knowledge graph: {str(e)}")
    
    def _generate_table_name(self, filename: str) -> str:
        """Generate a clean table name from filename"""
        # Remove extension and clean up the name
        name = Path(filename).stem
        # Replace non-alphanumeric characters with underscores
        import re
        name = re.sub(r'[^a-zA-Z0-9_]', '_', name)
        # Ensure it starts with a letter
        if name and not name[0].isalpha():
            name = f"table_{name}"
        return name.lower()
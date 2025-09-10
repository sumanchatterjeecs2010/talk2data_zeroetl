import json
from typing import Dict, Any, List, Optional
from config.logging_config import app_logger as logger
from services.llm_factory import LLMFactory


class SchemaAwareSQLGenerator:
    def __init__(self):
        self.neo4j_service = None
        
    def set_neo4j_service(self, neo4j_service):
        """Set the Neo4j service for table suggestions."""
        self.neo4j_service = neo4j_service

    def build_catalog_prompt(self, catalog: Dict[str, Any], neo4j_suggestions: Optional[List[Dict[str, Any]]] = None) -> str:
        lines = [
            "You are a SQL generation assistant for DuckDB.",
            "Use ONLY the schemas, tables, and columns provided below.",
            "Prefer views in schemas: federation, analytics, semantic when relevant.",
            "🚨 CRITICAL RULE: For revenue, sales, or product-related queries, you MUST use federation.vw_sales_devices. Do NOT use demo.sample_sales_data as it contains different data.",
            "CRITICAL: For ALL revenue, sales, and product queries, you MUST use federation.vw_sales_devices. NEVER use demo.sample_sales_data.",
            "For sales data, ALWAYS use federation.vw_sales_devices over demo tables.",
            "For device success rates, prefer analytics.vw_device_success_rate.",
            "For pacemaker queries, use: SELECT * FROM federation.vw_sales_devices WHERE product = 'Pacemaker X1'",
            "For insulin pump queries, use: SELECT * FROM federation.vw_sales_devices WHERE product = 'Insulin Pump I7'",
            "For neurostim queries, use: SELECT * FROM federation.vw_sales_devices WHERE product = 'NeuroStim N3'",
            "For revenue queries, use: SELECT product, SUM(revenue_usd) as total_revenue FROM federation.vw_sales_devices GROUP BY product ORDER BY total_revenue DESC",
            "For quarterly revenue, use: SELECT product, SUM(revenue_usd) as total_revenue FROM federation.vw_sales_devices WHERE quarter = '2024-Q1' GROUP BY product ORDER BY total_revenue DESC",
            "IMPORTANT: The quarter column contains values like '2024-Q1'. Use exact values from the data.",
            "NEVER use demo.sample_sales_data for revenue calculations. It contains different data.",
            "Return only the SQL query. Do not include explanations."
        ]
        
        # Add Neo4j table suggestions if available
        if neo4j_suggestions:
            lines.append("\n=== NEO4J TABLE SUGGESTIONS ===")
            lines.append("Based on knowledge graph analysis, these tables are most relevant:")
            for suggestion in neo4j_suggestions[:3]:  # Show top 3 suggestions
                lines.append(f"  - {suggestion['table_name']} (relevance: {suggestion['relevance_score']}) - {suggestion['reasoning']}")
            lines.append("")
        
        for schema in catalog.get("schemas", []):
            schema_name = schema.get("name")
            tables = schema.get("tables", [])
            if not tables:
                continue
            lines.append(f"Schema: {schema_name}")
            for table in tables:
                cols = ", ".join([f"{c['name']} ({c['type']})" for c in table.get("columns", [])])
                lines.append(f"  - {table.get('name')}: {cols}")
        return "\n".join(lines)

    async def generate_sql(self, question: str, catalog: Dict[str, Any], use_neo4j: bool = True) -> str:
        # Get Neo4j table suggestions if available
        neo4j_suggestions = None
        if use_neo4j and self.neo4j_service and self.neo4j_service.is_available():
            try:
                # Extract available table names from catalog
                available_tables = []
                for schema in catalog.get("schemas", []):
                    for table in schema.get("tables", []):
                        table_name = table.get("name")
                        if table_name:
                            available_tables.append(table_name)
                
                # Get Neo4j suggestions
                kg_result = self.neo4j_service.suggest_optimal_tables(question, available_tables)
                if kg_result.get("suggestions"):
                    neo4j_suggestions = kg_result["suggestions"]
                    logger.info(f"Neo4j suggested {len(neo4j_suggestions)} optimal tables for query: {question[:50]}...")
            except Exception as e:
                logger.warning(f"Failed to get Neo4j table suggestions: {e}")
        
        prompt = self.build_catalog_prompt(catalog, neo4j_suggestions)
        messages = [
            {"role": "system", "content": prompt},
            {"role": "user", "content": f"Question: {question}\nWrite a valid DuckDB SQL that answers this. Limit rows to 100."}
        ]
        # Use OpenAI if available; otherwise fallback to ollama
        try:
            llm = LLMFactory.create_service(provider="openai", model="gpt-4o")
        except Exception:
            llm = LLMFactory.create_service(provider="ollama", model="gemma3:4b")
        try:
            resp = await llm.chat_completion(messages)
            content = resp.get("content", "")
            # Strip code fences if present
            if "```" in content:
                parts = content.split("```")
                if len(parts) >= 2:
                    inner = parts[1]
                    if "\n" in inner:
                        inner = inner.split("\n", 1)[1]
                    content = inner.strip()
            return content.strip()
        except Exception as e:
            logger.error(f"SQL generation failed: {e}")
            return ""




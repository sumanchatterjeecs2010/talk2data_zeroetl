from typing import Literal
import re
from config.logging_config import app_logger as logger
from services.llm_factory import LLMFactory
from services.neo4j_service import get_neo4j_service


Intent = Literal["duckdb", "rag", "hybrid"]


SQL_KEYWORDS = [
    r"\bselect\b", r"\bfrom\b", r"\bwhere\b", r"\bgroup\s+by\b", r"\border\s+by\b",
    r"\bjoin\b", r"\bcount\(\)", r"\bsum\(\)", r"\bavg\(\)", r"\bmin\(\)", r"\bmax\(\)"
]

STRUCTURED_HINTS = [
    "table", "tables", "column", "columns", "schema", "catalog", "dataset",
    "csv", "excel", "spreadsheet", "sql", "sqlite", "duckdb", "row", "rows", "records",
    # Data analysis and visualization terms
    "chart", "graph", "plot", "bar chart", "line chart", "pie chart", "visualization", "visualize",
    "data", "dataframe", "analyze", "analysis", "metrics", "kpi", "statistics",
    # Business and financial terms
    "revenue", "sales", "financial", "profit", "cost", "price", "amount", "total", "sum",
    # Product and entity terms
    "product", "products", "item", "items", "device", "devices", "customer", "customers",
    "hospital", "hospitals", "procedure", "procedures", "trial", "trials"
]

HYBRID_HINTS = [
    "according to documents", "as per document", "from the report", "combine",
    "both", "merge", "context plus data", "use documents and data",
    "explain", "explanation", "describe", "tell me about",
    "documents", "documentation", "reports", "information", "details"
]

# Domain-specific terms that indicate the query is about uploaded documents
DOMAIN_SPECIFIC_TERMS = [
    # Medical/Healthcare terms
    "medtronic", "device", "devices", "hospital", "hospitals", "procedure", "procedures", 
    "patient", "patients", "medical", "healthcare", "clinical", "trial", "trials",
    "implant", "surgery", "treatment", "therapy", "diagnosis", "symptoms",
    
    # Business/Financial terms
    "revenue", "sales", "financial", "profit", "cost", "price", "amount", "total", "sum",
    "quarterly", "annual", "fiscal", "budget", "investment", "market", "growth",
    
    # Data/Analytics terms
    "kpi", "metrics", "analytics", "dashboard", "report", "reports", "data", "dataset",
    "analysis", "analyze", "trend", "trends", "performance", "efficiency",
    
    # Product/Entity terms
    "product", "products", "item", "items", "customer", "customers", "client", "clients",
    "supplier", "suppliers", "vendor", "vendors", "partner", "partners"
]



def classify_intent(query: str, use_llm_fallback: bool = True, use_kg: bool = False) -> Intent:
    text = (query or "").lower()

    # First, check for clear hybrid patterns using heuristics (highest priority)
    # 1) SQL pattern detection
    if any(re.search(p, text, flags=re.IGNORECASE) for p in SQL_KEYWORDS):
        return "duckdb"

    # 2) Hybrid detection: structured data + explanation/context
    has_structured_hints = any(h in text for h in STRUCTURED_HINTS)
    has_explanation_hints = any(h in text for h in ["explain", "explanation", "describe", "tell me about", "how", "why"])
    has_document_hints = any(h in text for h in ["documents", "documentation", "reports", "information", "details", "context"])
    
    # Only classify as hybrid if we have BOTH structured data hints AND explicit explanation/document hints
    if has_structured_hints and (has_explanation_hints or has_document_hints):
        logger.info(f"Detected hybrid intent: structured data + explanation/context for query: {query[:50]}...")
        return "hybrid"
    
    # 3) Explicit hybrid hints
    if any(h in text for h in HYBRID_HINTS):
        return "hybrid"

    # 4) Structured hints only
    if has_structured_hints:
        return "duckdb"

    # 5) Try Neo4j knowledge graph enhancement for ambiguous cases
    if use_kg:
        try:
            neo4j_service = get_neo4j_service()
            if neo4j_service.is_available():
                kg_result = neo4j_service.enhance_intent_classification(query)
                if kg_result.get("enhanced", False):
                    intent_hints = kg_result.get("intent_hints", {})
                    
                    # Use KG insights for classification only if heuristics didn't find clear patterns
                    if intent_hints.get("has_hybrid_potential", False):
                        logger.info(f"KG suggests hybrid intent for query: {query[:50]}...")
                        return "hybrid"
                    elif intent_hints.get("has_structured_data", False):
                        logger.info(f"KG suggests structured data intent for query: {query[:50]}...")
                        return "duckdb"
                    elif intent_hints.get("has_unstructured_data", False):
                        logger.info(f"KG suggests unstructured data intent for query: {query[:50]}...")
                        return "rag"
        except Exception as e:
            logger.warning(f"Neo4j intent enhancement failed, falling back to heuristics: {e}")

    # 6) Default to RAG for general questions
    return "rag"




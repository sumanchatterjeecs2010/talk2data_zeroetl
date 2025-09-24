import os
import sys
from pathlib import Path
import asyncio
from fastapi import FastAPI, HTTPException, UploadFile, File, Request, Depends, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Union, Optional
import logging
import uuid
import traceback
from fastapi.responses import JSONResponse
from werkzeug.utils import secure_filename
import shutil
# Use explicit relative imports (for local development) - comment out for docker
from retrieval import DocumentRetriever
from generation import ResponseGenerator
from preprocess import preprocess_documents
from process_doc import process_single_document
from config.telemetry import setup_telemetry, get_tracer, extract_request_id_from_headers, create_span
# Corrected imports relative to /app in the container (for docker) - comment out for local development
#from retrieval import DocumentRetriever
#from generation import ResponseGenerator
#from preprocess import preprocess_documents
#from process_doc import process_single_document
#from config.telemetry import setup_telemetry, get_tracer, extract_request_id_from_headers, create_span

import json
from dotenv import load_dotenv
from datetime import datetime
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder

# Use explicit relative imports for subdirectories - comment out for docker
from services.llm_factory import LLMFactory
from services.duckdb_service import DuckDBService
from services.intent_classifier import classify_intent
from services.sql_generator import SchemaAwareSQLGenerator
from services.neo4j_service import get_neo4j_service
from config.config import (
# Corrected import path for services - comment out for local development
#from services.llm_factory import LLMFactory
#from config.config import (
    REQUEST_TIMEOUT,
    KEEP_ALIVE_TIMEOUT,
    GRACEFUL_SHUTDOWN_TIMEOUT,
    INCLUDE_DOCUMENT_CONTEXT,
    OLLAMA_REQUEST_TIMEOUT,
    UPLOAD_FOLDER,
    DOCS_DIR,
    LOGS_DIR,
    USE_MULTI_MODEL_EMBEDDINGS,
    DEMO_DATA_DIR,
    DEMO_DATABASE_DIR,
    INTENT_USE_LLM_FALLBACK
)
# required for local development - comment out for docker
from config.logging_config import app_logger, fastapi_logger, get_request_logger, log_section, SectionMarker
# required for docker - comment out for local development
#from config.logging_config import app_logger, fastapi_logger, get_request_logger, log_section, SectionMarker

# Load environment variables
load_dotenv()

# Configure logging
logging.getLogger("uvicorn").handlers = fastapi_logger.handlers
logging.getLogger("uvicorn.access").handlers = fastapi_logger.handlers
logging.getLogger("fastapi").handlers = fastapi_logger.handlers

# Set up the main application logger
logger = app_logger

# Add both backend and project root to Python path
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
sys.path.append(str(BACKEND_DIR))
sys.path.append(str(PROJECT_ROOT))

# Create all required directories
def create_directories():
    directories = [
        UPLOAD_FOLDER,
        DOCS_DIR,
        LOGS_DIR,
        os.path.join(BACKEND_DIR, "vector_store"),
        os.path.join(BACKEND_DIR, "document_index"),
        os.path.join(BACKEND_DIR, "chathistory"),  # Add chathistory directory
        DEMO_DATA_DIR,
        DEMO_DATABASE_DIR
    ]
    
    for directory in directories:
        try:
            os.makedirs(directory, exist_ok=True)
            logger.info(f"Created/verified directory: {directory}")
        except Exception as e:
            logger.error(f"Error creating directory {directory}: {str(e)}")
            raise

# Create directories at startup
create_directories()

# Create Medtronics demo datasets if not present
def create_demo_datasets():
    try:
        os.makedirs(DEMO_DATA_DIR, exist_ok=True)
        os.makedirs(DEMO_DATABASE_DIR, exist_ok=True)

        # Demo CSVs
        med_sales_csv = os.path.join(DEMO_DATA_DIR, "medtronics_sales.csv")
        if not os.path.exists(med_sales_csv):
            import csv
            rows = [
                ["product","region","quarter","revenue_usd"],
                ["Pacemaker X1","North America","2024-Q1", 12500000],
                ["Pacemaker X1","Europe","2024-Q1", 8300000],
                ["Insulin Pump I7","North America","2024-Q1", 9600000],
                ["Insulin Pump I7","APAC","2024-Q1", 5200000],
                ["NeuroStim N3","North America","2024-Q2", 14300000],
                ["NeuroStim N3","Europe","2024-Q2", 9100000]
            ]
            with open(med_sales_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerows(rows)

        med_devices_csv = os.path.join(DEMO_DATA_DIR, "medtronics_devices.csv")
        if not os.path.exists(med_devices_csv):
            import csv
            rows = [
                ["device_id","product","approval_year","units_shipped"],
                ["D-1001","Pacemaker X1",2019, 120000],
                ["D-2001","Insulin Pump I7",2021, 85000],
                ["D-3001","NeuroStim N3",2020, 67000]
            ]
            with open(med_devices_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerows(rows)

        # Demo SQLite database with tables and views
        med_db = os.path.join(DEMO_DATABASE_DIR, "medtronics.db")
        if not os.path.exists(med_db):
            import sqlite3
            conn = sqlite3.connect(med_db)
            cur = conn.cursor()
            cur.execute("CREATE TABLE IF NOT EXISTS hospitals (hospital_id INTEGER PRIMARY KEY, name TEXT, region TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS procedures (procedure_id INTEGER PRIMARY KEY, hospital_id INTEGER, device_id TEXT, date TEXT, outcome TEXT, FOREIGN KEY(hospital_id) REFERENCES hospitals(hospital_id))")
            cur.executemany("INSERT INTO hospitals(hospital_id,name,region) VALUES(?,?,?)", [
                (1, "Medtronics Care Center - Boston", "North America"),
                (2, "Medtronics Clinic - Munich", "Europe")
            ])
            cur.executemany("INSERT INTO procedures(procedure_id,hospital_id,device_id,date,outcome) VALUES(?,?,?,?,?)", [
                (1001,1,"D-1001","2024-01-15","successful"),
                (1002,1,"D-2001","2024-02-10","successful"),
                (1003,2,"D-3001","2024-02-20","complication")
            ])
            # Simple view
            cur.execute("CREATE VIEW IF NOT EXISTS vw_hospital_activity AS SELECT h.name AS hospital, h.region, p.device_id, p.date, p.outcome FROM hospitals h JOIN procedures p ON h.hospital_id=p.hospital_id")
            conn.commit()
            conn.close()
    except Exception as e:
        logger.warning(f"Failed to create demo datasets: {e}")

create_demo_datasets()

# Initialize global retriever 
retriever = DocumentRetriever()
logger.info("DocumentRetriever initialized globally")

# Test if the retriever can load the index
try:
    retriever.load_index()
    logger.info("Global retriever index loaded successfully")
    if hasattr(retriever, 'index') and retriever.index is not None:
        logger.info(f"Global retriever has {len(retriever.index.docstore._dict)} documents")
    else:
        logger.warning("Global retriever index is None")
except Exception as e:
    logger.error(f"Failed to load index in global retriever: {e}")
    import traceback
    logger.error(traceback.format_exc())

# Create a default LLM service for basic operations
default_llm_service = LLMFactory.create_service(provider="ollama", model="gemma3:4b")
logger.info(f"Initialized default LLM service: {default_llm_service.get_model_info()}")

# Initialize DuckDB service and refresh catalog at startup
duckdb_service = DuckDBService()
duckdb_service.refresh_catalog()
sql_generator = SchemaAwareSQLGenerator()

# Initialize Neo4j service
neo4j_service = get_neo4j_service()
if neo4j_service.is_available():
    logger.info("Neo4j service initialized successfully")
    # Connect Neo4j service to SQL generator for table suggestions
    sql_generator.set_neo4j_service(neo4j_service)
    logger.info("Connected Neo4j service to SQL generator for enhanced table selection")
    # Connect Neo4j service to DocumentRetriever for entity-aware retrieval
    retriever.set_neo4j_service(neo4j_service)
    logger.info("Connected Neo4j service to DocumentRetriever for entity-aware retrieval")
    # Create knowledge graph from existing data
    try:
        catalog = duckdb_service.get_catalog()
        neo4j_service.create_medtronics_knowledge_graph(catalog)
        logger.info("Medtronics knowledge graph created successfully")
    except Exception as e:
        logger.warning(f"Failed to create initial knowledge graph: {e}")
else:
    logger.warning("Neo4j service not available - Knowledge Graph features disabled")

class RequestTraceMiddleware(BaseHTTPMiddleware):
    """Middleware to handle request tracing and request ID propagation"""
    
    async def dispatch(self, request: Request, call_next):
        # Generate or get request ID
        request_id = extract_request_id_from_headers(request.headers) or str(uuid.uuid4().hex[:8])
        
        # Create a request-specific logger
        request_logger = get_request_logger(request_id)
        
        # Set up context for this request
        request.state.request_id = request_id
        request.state.logger = request_logger
        
        # Log request
        request_logger.info(f"Request started: {request.method} {request.url.path}")
        
        # Create trace attributes
        trace_attributes = {
            "http.method": request.method,
            "http.url": str(request.url),
            "http.request_id": request_id,
        }
        
        # Get tracer for this module
        tracer = get_tracer(__name__)
        
        # Create span for the entire request
        with tracer.start_as_current_span(
            f"{request.method} {request.url.path}",
            attributes=trace_attributes
        ) as span:
            try:
                # Process the request
                response = await call_next(request)
                
                # Add response info to span
                span.set_attribute("http.status_code", response.status_code)
                
                # Log completion
                request_logger.info(f"Request completed: {response.status_code}")
                
                return response
            except Exception as e:
                # Record exception in span
                span.record_exception(e)
                span.set_attribute("error", True)
                
                # Log exception
                request_logger.error(f"Request failed: {str(e)}")
                request_logger.error(traceback.format_exc())
                
                # Re-raise the exception
                raise

class TimeoutMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        try:
            return await asyncio.wait_for(call_next(request), timeout=REQUEST_TIMEOUT)
        except asyncio.TimeoutError:
            logger.error(f"Request timed out after {REQUEST_TIMEOUT} seconds")
            raise HTTPException(status_code=504, detail="Request timed out")

app = FastAPI(
    title="Talk2Data API Catalog",
    description="A comprehensive API for document processing, RAG (Retrieval-Augmented Generation), and intelligent chat capabilities with support for multiple LLM providers.",
    version="1.0.0",
)

# Initialize OpenTelemetry
tracer = setup_telemetry(app)

# Add trace middleware first to capture all requests
app.add_middleware(RequestTraceMiddleware)

# Add timeout middleware
app.add_middleware(TimeoutMiddleware)

# Configure CORS
# Define allowed origins explicitly, including localhost and known remote access points (like ngrok)
# Avoid using ["*"] with allow_credentials=True
allowed_origins = [
    "http://localhost:5173",          # Local Vite dev server
    "http://127.0.0.1:5173",         # Alternative local address
    # Add any other specific origins if needed, e.g., http://<your-local-ip>:5173
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins, # Use the specific list
    allow_credentials=True,
    allow_methods=["*"],          # Allows all standard methods
    allow_headers=["*"],          # Allows all headers
)

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
logger.info(f"Upload directory: {UPLOAD_FOLDER}")

# Authentication middleware
async def get_user_id(request: Request):
    user_id = request.headers.get('X-User-ID')
    if not user_id:
        raise HTTPException(status_code=401, detail="User ID is required")
    return user_id

# Get request_id from request state
async def get_request_id(request: Request):
    return request.state.request_id if hasattr(request.state, 'request_id') else None

# Get request logger from request state
async def get_request_logger_from_request(request: Request):
    return request.state.logger if hasattr(request.state, 'logger') else logger

class Message(BaseModel):
    role: str
    content: Dict[str, Any]

class ChatRequest(BaseModel):
    query: str
    user_id: str
    provider: Optional[str] = None
    model: Optional[str] = None

class MessageItem(BaseModel):
    role: str
    content: Union[str, Dict[str, Any]]
    
    class Config:
        extra = "allow"

class EnhancedChatRequest(BaseModel):
    messages: List[Dict[str, Any]]  # Accept any dictionary format for messages
    user_id: str
    provider: Optional[str] = "ollama"       # Default provider
    model: Optional[str] = "gemma3:4b"      # Default model
    use_context: Optional[bool] = True       # Use RAG by default
    use_mcp: Optional[bool] = False          # Use MCP by default (false)
    use_kg: Optional[bool] = False           # Use Knowledge Graph by default (false)
    use_zeroetl: Optional[bool] = True       # Enable ZeroETL intent/routing by default
    
    class Config:
        extra = "allow"  # Allow additional fields

# Add new request models
class ChatHistory(BaseModel):
    title: str
    messages: List[Dict[str, Any]]
    user_id: str

class ChatHistoryResponse(BaseModel):
    title: str
    messages: List[Dict[str, Any]]
    created_at: str
    updated_at: str

@app.get("/")
async def read_root():
    return {"message": "Welcome to Talk2Data API"}

@app.post("/api/chat")
async def chat(
    request: ChatRequest,
    req: Request,
    request_id: str = Depends(get_request_id),
    req_logger: logging.Logger = Depends(get_request_logger_from_request)
):
    try:
        # Get tracer for this endpoint
        endpoint_tracer = get_tracer(__name__)
        
        with endpoint_tracer.start_as_current_span(
            "chat_endpoint",
            attributes={"request.id": request_id}
        ):
            if not request.query:
                raise HTTPException(status_code=400, detail="Query is required")

            # Create LLM service based on provider/model if specified, otherwise use default
            llm_service = LLMFactory.create_service(
                provider=request.provider,
                model=request.model
            ) if (request.provider or request.model) else default_llm_service
            
            # Generate response
            with endpoint_tracer.start_as_current_span(
                "generate_with_context",
                attributes={
                    "request.id": request_id,
                    "llm.provider": llm_service.get_model_info().get("provider", "unknown"),
                    "llm.model": llm_service.model
                }
            ):
                req_logger.info(f"Generating response with {llm_service.get_model_info().get('provider')} model {llm_service.model}")
                response = await llm_service.generate_with_context(query=request.query)
            
            return {
                "response": response.get("content", ""),
                "model": llm_service.model,
                "provider": llm_service.get_model_info().get("provider", "unknown")
            }
    except Exception as e:
        req_logger.error(f"Error in chat endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/enhanced-chat")
async def enhanced_chat(
    request: EnhancedChatRequest,
    req: Request,
    request_id: str = Depends(get_request_id),
    req_logger: logging.Logger = Depends(get_request_logger_from_request)
):
    # Generate a unique request ID if not provided
    if not request_id:
        request_id = str(uuid.uuid4().hex[:8])
        req_logger = get_request_logger(request_id)
    
    # Log the section start with the request ID
    log_section(req_logger, SectionMarker.ENHANCED_CHAT, is_start=True, request_id=request_id)
    
    # Get tracer for this endpoint
    endpoint_tracer = get_tracer(__name__)
    
    with endpoint_tracer.start_as_current_span(
        "enhanced_chat_endpoint",
        attributes={
            "request.id": request_id,
            "user.id": request.user_id,
            "provider": request.provider,
            "model": request.model,
            "use_context": str(request.use_context),
            "use_mcp": str(request.use_mcp),
            "use_kg": str(request.use_kg)
        }
    ):
        try:
            # Log request details
            req_logger.info(f"Enhanced chat request from user {request.user_id}")
            req_logger.info(f"Model: {request.provider}/{request.model}")
            req_logger.info(f"Features - RAG: {request.use_context}, MCP: {request.use_mcp}, KG: {request.use_kg}")
            
            # Normalize message formats
            normalized_messages = []
            for i, msg in enumerate(request.messages):
                # Convert to dict if it's a Pydantic model
                if not isinstance(msg, dict):
                    msg = msg.dict()
                    
                # Ensure required fields
                if 'role' not in msg:
                    req_logger.warning(f"Message {i+1} missing role field, default to 'user'")
                    msg['role'] = 'user'
                    
                # Handle content field
                if 'content' not in msg:
                    req_logger.warning(f"Message {i+1} missing content field")
                    msg['content'] = ""
                
                # Normalize content to string if it's a dict with value or text
                if isinstance(msg['content'], dict):
                    if 'value' in msg['content']:
                        msg['content'] = msg['content']['value']
                        req_logger.debug(f"Message {i+1}: Extracted content from 'value' key")
                    elif 'text' in msg['content']:
                        msg['content'] = msg['content']['text']
                        req_logger.debug(f"Message {i+1}: Extracted content from 'text' key")
                    else:
                        # Stringify other complex objects
                        msg['content'] = json.dumps(msg['content'])
                        req_logger.debug(f"Message {i+1}: Stringified complex content object")
                
                normalized_messages.append(msg)
                
                # Log message details
                role = msg.get('role', 'unknown')
                content_type = type(msg.get('content', ''))
                content_preview = str(msg.get('content', ''))[:50] + "..." if len(str(msg.get('content', ''))) > 50 else str(msg.get('content', ''))
                req_logger.info(f"Message {i+1}: role={role}, content_type={content_type}, preview={content_preview}")
            
            # Replace the original messages with normalized ones
            request.messages = normalized_messages
            
            # Extract user ID for tracing
            user_id = request.user_id
            
            # Extract model information
            provider = request.provider
            model = request.model
            
            # Validate messages
            if not request.messages:
                req_logger.error("No messages provided in request")
                raise HTTPException(status_code=400, detail="No messages provided")
            
            # Validate that we have at least one user message
            user_messages = [msg for msg in request.messages if msg.get('role') == 'user']
            if not user_messages:
                req_logger.error("No user messages found in request")
                raise HTTPException(status_code=400, detail="No user messages found")
            
            # Get the last user message as the query
            last_user_message = user_messages[-1]
            
            # Extract query from the last user message (should be a simple string at this point)
            query = last_user_message.get('content', '')
            req_logger.info(f"Final query: {query[:100]}..." if len(query) > 100 else f"Final query: {query}")
            
            # Check if this request has chart intent
            chart_intent = any(term in query.lower() for term in [
                "generate a graph", "create a graph", 
                "generate a chart", "create a chart", 
                "plot", "visualize", "visualization", 
                "show me a chart", "display a graph",
                "make a chart", "draw a chart",
                "viz it", "help me visualize",
                "line chart", "bar chart", "pie chart", "doughnut chart",
                "area chart", "scatter chart", "bubble chart",
                "radar chart", "polar area chart", "mixed chart",
                "line graph", "bar graph", "pie graph",
                "chart showing", "graph showing", "chart of", "graph of"
            ])
            
            # If chart intent is detected, use the chart generation endpoint
            if chart_intent:
                req_logger.info(f"Chart intent detected in query: {query[:50]}...")
                
                # Find the message with data (usually the previous assistant or user message)
                data_messages = []
                for msg in request.messages:
                    if msg.get('role') in ['assistant', 'user'] and msg != last_user_message:
                        data_messages.append(msg)
                
                # If no data messages found, try to fetch data automatically
                if not data_messages and request.use_zeroetl:
                    req_logger.info("No data messages found, attempting to fetch data automatically for chart generation")
                    try:
                        # Generate SQL to fetch the required data
                        sql_result = sql_generator.generate_sql(query, use_neo4j=request.use_kg)
                        if sql_result and "sql" in sql_result:
                            generated_sql = sql_result["sql"]
                            req_logger.info(f"Generated SQL for chart data: {generated_sql}")
                            
                            # Execute the SQL to get data
                            duckdb_result = duckdb_service.run_sql(generated_sql)
                            if duckdb_result and "error" not in duckdb_result:
                                # Create a mock data message with the fetched data
                                data_content = f"Data for chart generation:\n"
                                if "columns" in duckdb_result and "rows" in duckdb_result:
                                    data_content += f"Columns: {', '.join(duckdb_result['columns'])}\n"
                                    data_content += f"Rows: {len(duckdb_result['rows'])}\n"
                                    for i, row in enumerate(duckdb_result['rows'][:10]):  # Limit to first 10 rows
                                        data_content += f"Row {i+1}: {', '.join(map(str, row))}\n"
                                
                                data_messages = [{
                                    "role": "assistant",
                                    "content": data_content
                                }]
                                req_logger.info(f"Successfully fetched data for chart generation: {len(duckdb_result.get('rows', []))} rows")
                            else:
                                req_logger.warning(f"Failed to fetch data for chart: {duckdb_result.get('error', 'Unknown error')}")
                    except Exception as data_fetch_error:
                        req_logger.error(f"Error fetching data for chart generation: {str(data_fetch_error)}")
                
                # If we found data messages (either from history or fetched), use the chart generation API
                if data_messages:
                    try:
                        # Prepare chart generation request
                        chart_request = {
                            "user_id": user_id,
                            "query": query,
                            "data_messages": data_messages,
                            "provider": provider,
                            "model": model
                        }
                        
                        # Call the chart generation function directly
                        chart_result = await generate_chart_data(ChartRequest(**chart_request))
                        
                        # If successful, format as a chart response
                        if chart_result.get("status") == "success":
                            req_logger.info(f"Chart generation successful")
                            
                            return {
                                "status": "success",
                                "request_id": request_id,
                                "response": {
                                    "role": "assistant",
                                    "content_type": "chart",
                                    "content": {
                                        "chartType": chart_result.get("chartType"),
                                        "chartTitle": chart_result.get("chartTitle"),
                                        "chartSubTitle": chart_result.get("chartSubTitle"),
                                        "chartDataLabels": chart_result.get("chartDataLabels"),
                                        "chartDataSets": chart_result.get("chartDataSets")
                                    },
                                    "model": model,
                                    "provider": provider
                                }
                            }
                        else:
                            # Chart generation failed, continue with normal chat flow
                            req_logger.warning(f"Chart generation failed: {chart_result.get('error')}")
                            # Add a note about the failed chart to the context
                            error_msg = f"I attempted to create a chart but encountered an issue: {chart_result.get('error')}"
                            request.messages.append({
                                "role": "system",
                                "content": error_msg
                            })
                    except Exception as chart_error:
                        req_logger.error(f"Error during chart generation: {str(chart_error)}")
                        req_logger.error(traceback.format_exc())
                        # Continue with normal chat flow
                else:
                    req_logger.info("Chart intent detected but no data messages found and unable to fetch data automatically")
            
            # Intent classification (duckdb/rag/hybrid/public_llm)
            intent = "rag"
            try:
                intent = classify_intent(query, use_llm_fallback=INTENT_USE_LLM_FALLBACK, use_kg=request.use_kg)
                req_logger.info(f"Intent classified as: {intent}")
            except Exception as e:
                req_logger.warning(f"Intent classification failed, defaulting to RAG: {e}")


            # If intent is duckdb or hybrid, we may need to run SQL via DuckDB
            duckdb_result = None
            if request.use_zeroetl and intent in ["duckdb", "hybrid"]:
                try:
                    # Simple heuristic: if the user provided SQL, run it; otherwise, ask LLM to produce SQL (future)
                    if any(term in query.lower() for term in ["select ", " from ", " where ", " join "]):
                        duckdb_result = duckdb_service.run_sql(query)
                        
                        # Check if DuckDB returned an error
                        if "error" in duckdb_result:
                            req_logger.error(f"DuckDB SQL error: {duckdb_result['error']}")
                            
                            # For DuckDB-only queries, return error immediately
                            if intent == "duckdb":
                                return {
                                    "status": "error",
                                    "request_id": request_id,
                                    "response": {
                                        "role": "assistant",
                                        "content": f"❌ **SQL Error**: {duckdb_result['error']}\n\n**Available Tables:**\n- demo.medtronics_devices\n- demo.medtronics_hospitals\n- demo.medtronics_procedures\n- demo.medtronics_sales\n- analytics.vw_device_success_rate\n- analytics.vw_sales_by_region\n- federation.vw_procedures_devices\n- federation.vw_sales_devices\n- semantic.vw_medtronics_kpis\n\nUse `GET /api/duckdb-catalog` to see all available tables and schemas.",
                                        "model": model,
                                        "provider": provider,
                                        "intent": intent
                                    }
                                }
                            
                            # For hybrid queries, continue with RAG processing
                            duckdb_result = None
                        else:
                            req_logger.info(f"Executed SQL via DuckDB; rows={len(duckdb_result.get('rows', []))}")
                    else:
                        # LLM SQL generation with schema-aware prompt and Neo4j table suggestions
                        req_logger.info("Generating SQL from natural language via schema-aware LLM with Neo4j table suggestions...")
                        catalog = duckdb_service.get_catalog()
                        gen_sql = await sql_generator.generate_sql(query, catalog, use_neo4j=request.use_kg)
                        if gen_sql:
                            req_logger.info(f"Generated SQL: {gen_sql}")
                            duckdb_result = duckdb_service.run_sql(gen_sql)
                            
                            # Check if generated SQL had errors
                            if "error" in duckdb_result:
                                req_logger.error(f"Generated SQL execution failed: {duckdb_result['error']}")
                                duckdb_result = None
                        else:
                            req_logger.info("SQL generation returned empty; skipping SQL execution.")
                except Exception as e:
                    req_logger.error(f"DuckDB execution error: {e}")
                    # Return error response for DuckDB-only queries
                    if intent == "duckdb":
                        return {
                            "status": "error",
                            "request_id": request_id,
                            "response": {
                                "role": "assistant",
                                "content": f"❌ **Database Error**: {str(e)}\n\nPlease check your SQL syntax and table names.",
                                "model": model,
                                "provider": provider,
                                "intent": intent
                            }
                        }

            # Get relevant documents if using RAG (for rag or hybrid)
            ragresults = []
            if request.use_context and intent in ["rag", "hybrid"]:
                try:
                    req_logger.info(f"RAG enabled - retrieving documents with Neo4j entity enhancement for query: {query[:50]}...")
                    ragresults = retriever.retrieve_documents(query, use_neo4j=request.use_kg)
                    
                    # Log raw document response
                    req_logger.info(f"===== RAG RETRIEVED DOCUMENTS =====")
                    req_logger.info(f"Found {len(ragresults)} relevant documents:")
                    for i, result in enumerate(ragresults, 1):
                        req_logger.info(f"\n{i}. Score: {result['score']:.4f}")
                        source = result['metadata'].get('source', 'Vector Store')
                        req_logger.info(f"Source: {source}")
                        content_preview = result['content'][:500] + "..." if len(result['content']) > 500 else result['content']
                        req_logger.info(f"Content: {content_preview}")
                    req_logger.info(f"===== END OF RAG RETRIEVED DOCUMENTS =====")
                    
                    # Check if retrieved documents are actually relevant to the query
                    is_relevant = retriever.is_relevant_to_query(query, ragresults, threshold=0.3)
                    if ragresults and not is_relevant:
                        req_logger.info(f"Retrieved documents not relevant to query, falling back to public LLM")
                        
                        # Use public LLM instead of retrieved documents
                        try:
                            # Use the same provider and model as the original request
                            llm_service = LLMFactory.create_service(provider=provider, model=model)
                            response = await llm_service.chat_completion(request.messages)
                            
                            return {
                                "status": "success",
                                "request_id": request_id,
                                "response": {
                                    "role": "assistant",
                                    "content": response.get("content", ""),
                                    "model": model,
                                    "provider": provider,
                                    "intent": "public_llm_fallback",
                                    "sources": [],
                                    "fallback_reason": "No relevant documents found in uploaded content"
                                }
                            }
                        except Exception as e:
                            req_logger.warning(f"Public LLM fallback failed: {e}")
                            # Continue with normal flow
                    
                    # Create a system message with the retrieved context
                    context_content = "\n\n".join([f"{doc['metadata'].get('source', 'Vector Store')}\n{doc['content']}" for doc in ragresults])
                    req_logger.info(f"Context: {context_content}")

                    # Add structured data context for hybrid queries
                    if intent == "hybrid" and duckdb_result is not None:
                        req_logger.info(f"Adding structured data context for hybrid query")
                        structured_context = f"\n\nSTRUCTURED DATA RESULTS:\n"
                        if "columns" in duckdb_result and "rows" in duckdb_result:
                            # Format the table data as readable text
                            columns = duckdb_result["columns"]
                            rows = duckdb_result["rows"]
                            structured_context += f"Table: {', '.join(columns)}\n"
                            for row in rows:
                                structured_context += f"Row: {', '.join(str(cell) for cell in row)}\n"
                        context_content += structured_context
                        req_logger.info(f"Added structured data to context for hybrid query")

                    context_message = {
                        "role": "system",
                        "content": f"""You are a business intelligence assistant. I'm providing you with relevant context to help answer the user's question.

IMPORTANT INSTRUCTIONS:
- Use the provided data to answer the question directly
- Do NOT provide generic instructions on how to calculate or analyze data
- Do NOT provide SQL examples or code snippets
- Focus on explaining what the actual data shows
- Be specific about the numbers and results from the data

Context:
{context_content}"""
                    }
                    
                    # Insert the context message before the last user message
                    # Find the index of the last user message
                    last_user_index = -1
                    for i, msg in enumerate(request.messages):
                        if msg.get('role') == 'user':
                            last_user_index = i
                    
                    if last_user_index >= 0:
                        # Insert context before the last user message
                        request.messages.insert(last_user_index, context_message)
                        req_logger.info(f"Added context as a system message before the last user message")
                    else:
                        # Append context at the beginning
                        request.messages.insert(0, context_message)
                        req_logger.info(f"Added context as the first system message")
                        
                except Exception as e:
                    req_logger.warning(f"Error retrieving documents: {str(e)}")
                    req_logger.warning(traceback.format_exc())
                    # Continue without context if retrieval fails
                    ragresults = []
            
            # For hybrid queries, create a system message with structured data
            if intent == "hybrid" and duckdb_result is not None:
                req_logger.info(f"Creating system message with structured data for hybrid query without RAG")
                structured_context = f"STRUCTURED DATA RESULTS:\n"
                if "columns" in duckdb_result and "rows" in duckdb_result:
                    # Format the table data as readable text
                    columns = duckdb_result["columns"]
                    rows = duckdb_result["rows"]
                    structured_context += f"Table: {', '.join(columns)}\n"
                    for row in rows:
                        structured_context += f"Row: {', '.join(str(cell) for cell in row)}\n"
                
                context_message = {
                    "role": "system",
                    "content": f"""You are a business intelligence assistant. I'm providing you with structured data to help answer the user's question.

IMPORTANT INSTRUCTIONS:
- Use the provided data to answer the question directly
- Do NOT provide generic instructions on how to calculate or analyze data
- Do NOT provide SQL examples or code snippets
- Focus on explaining what the actual data shows
- Be specific about the numbers and results from the data

{structured_context}"""
                }
                
                # Insert the context message before the last user message
                last_user_index = -1
                for i, msg in enumerate(request.messages):
                    if msg.get('role') == 'user':
                        last_user_index = i
                
                if last_user_index >= 0:
                    request.messages.insert(last_user_index, context_message)
                    req_logger.info(f"Added structured data context as system message")
                else:
                    request.messages.insert(0, context_message)
                    req_logger.info(f"Added structured data context as first system message")
            
            # Create LLM service based on provider and model
            try:
                req_logger.info(f"Creating LLM service for {provider}/{model}...")
                llm_service = LLMFactory.create_service(
                    provider=provider,
                    model=model
                )
                req_logger.info(f"LLM service created successfully")
                
                # Log model configuration
                model_info = llm_service.get_model_info()
                req_logger.info(f"Model configuration: {json.dumps(model_info, indent=2)}")
            except Exception as e:
                req_logger.error(f"Error creating LLM service: {str(e)}")
                req_logger.error(traceback.format_exc())
                raise HTTPException(status_code=500, detail=f"Failed to create LLM service: {str(e)}")
            
            # Prepare context from RAG results if available
            context = ""
            if ragresults and request.use_context and intent in ["rag", "hybrid"]:
                context = "\n\n".join([doc['content'] for doc in ragresults])
                req_logger.info(f"Added {len(context)} characters of document context")
            
            # If DuckDB intent and we have results, return tabular answer
            if duckdb_result is not None and intent == "duckdb":
                # Generate a human-readable content description
                table_names = duckdb_result.get("table_names", [])
                content_description = f"Query results from {', '.join(table_names) if table_names else 'database'}"
                
                return {
                    "status": "success",
                    "request_id": request_id,
                    "response": {
                        "role": "assistant",
                        "content": content_description,
                        "model": model,
                        "provider": provider,
                        "intent": intent,
                        "sources": [],
                        "attachments": [{
                            "type": "table",
                            "data": duckdb_result
                        }],
                        "table_names": table_names
                    }
                }
            
            # Use the chat_completion method for full message history
            try:
                req_logger.info(f"Generating response using chat_completion with {len(request.messages)} messages...")
                start_time = datetime.now()
                # Calling LLM Chat Completion service
                response = await llm_service.chat_completion(request.messages)
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                req_logger.info(f"Generated response in {duration:.2f} seconds")
                
                # Log response details
                if "error" in response:
                    req_logger.error(f"Error in chat_completion response: {response.get('error')}")
                else:
                    content_preview = response.get("content", "")[:100] + "..." if len(response.get("content", "")) > 100 else response.get("content", "")
                    req_logger.info(f"Response preview: {content_preview}")
                    req_logger.info(f"Response model: {response.get('model', model)}")
                    req_logger.info(f"Response length: {len(response.get('content', ''))}")
            except Exception as e:
                req_logger.error(f"Error in chat_completion: {str(e)}")
                req_logger.error(traceback.format_exc())
                req_logger.info("Falling back to generate_with_context")
                
                # Fall back to generate_with_context if chat_completion fails
                start_time = datetime.now()
                response = await llm_service.generate_with_context(query=query, context=context)
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                req_logger.info(f"Generated fallback response in {duration:.2f} seconds")
            
            # Check if an error occurred
            if "error" in response:
                req_logger.warning(f"Error in LLM response: {response.get('error')}")
                return {
                    "status": "error",
                    "request_id": request_id,
                    "response": {
                        "role": "assistant",
                        "content": {"error": response.get("error")},
                        "model": model,
                        "provider": provider
                    }
                }
                
            # Format the response for the frontend
            formatted_response = {
                "role": "assistant",
                "content": response.get("content", ""),
                "model": response.get("model", model),
                "provider": provider,
                "intent": intent,  # Add intent classification to response
                # Add sources if RAG was used
                "sources": [
                    {
                        "source": doc['metadata'].get('source', 'Vector Store'),
                        "score": f"{doc['score']:.4f}"
                    } 
                    for doc in ragresults
                ] if request.use_context and ragresults else []
            }
            
            # If hybrid and we have a DuckDB table, include as an attachment
            if duckdb_result is not None and intent == "hybrid":
                formatted_response["attachments"] = [{
                    "type": "table",
                    "data": duckdb_result
                }]
                # Add table names to the response
                formatted_response["table_names"] = duckdb_result.get("table_names", [])
                
                # Enhance with Neo4j knowledge if available
                if request.use_kg and neo4j_service.is_available():
                    try:
                        # Get related entities for context
                        related_entities = neo4j_service.get_related_entities(query, limit=5)
                        if related_entities:
                            formatted_response["related_entities"] = related_entities
                        
                        # Generate enhanced explanation
                        enhanced_explanation = neo4j_service.generate_hybrid_explanation(
                            query, duckdb_result, ragresults, related_entities
                        )
                        # Prepend enhanced explanation to the response
                        formatted_response["content"] = f"{enhanced_explanation}\n\n{formatted_response['content']}"
                        req_logger.info("Enhanced hybrid response with Neo4j knowledge")
                    except Exception as e:
                        req_logger.warning(f"Failed to enhance hybrid response with Neo4j: {e}")
            
            req_logger.info(f"Returning response with {len(formatted_response['content'])} characters")
            
            # Debug: Log the complete response structure
            req_logger.info(f"Response keys: {list(formatted_response.keys())}")
            if 'attachments' in formatted_response:
                req_logger.info(f"Response includes attachments: {len(formatted_response['attachments'])} items")
                for i, att in enumerate(formatted_response['attachments']):
                    req_logger.info(f"  Attachment {i}: type={att.get('type')}, data_keys={list(att.get('data', {}).keys())}")
            else:
                req_logger.info("Response does not include attachments field")
            
            req_logger.info(f"========================= ENHANCED CHAT COMPLETE {request_id} =========================")
            
            # Return the response
            return {
                "status": "success",
                "request_id": request_id,
                "response": formatted_response
            }
            
        except Exception as e:
            # Log error with section end
            req_logger.error(f"Error in enhanced chat: {str(e)}")
            req_logger.error(traceback.format_exc())
            log_section(req_logger, SectionMarker.ENHANCED_CHAT, is_start=False, request_id=request_id)
            
            # Return error response
            return JSONResponse(
                status_code=500,
                content={
                    "status": "error",
                    "response": {
                        "content": {
                            "error": f"Error: {str(e)}"
                        },
                        "model": f"{request.provider}/{request.model}"
                    }
                }
            )

@app.get('/api/models')
async def get_models():
    """Get available models and providers in a format compatible with the frontend"""
    provider_info = LLMFactory.get_available_providers()
    
    # Transform the response to a format the frontend expects:
    # { provider_name: [model_names] }
    simplified_response = {}
    
    # Always include these three providers regardless of API key status
    # This ensures the UI always shows all three options
    simplified_response["ollama"] = ["gemma3:4b"]
    simplified_response["openai"] = ["gpt-4o", "o3-mini"]
    simplified_response["perplexity"] = ["sonar", "sonar-pro"]
    
    logger.info(f"Available models: {simplified_response}")
    return simplified_response


@app.post("/api/upload-structured")
async def upload_structured(files: List[UploadFile] = File(...), user_id: str = Depends(get_user_id)):
    """
    Upload CSV/Excel files to demo_data, and SQLite .db to demo_database.
    Refresh DuckDB catalog after upload.
    """
    try:
        processed = []
        failed = []
        os.makedirs(DEMO_DATA_DIR, exist_ok=True)
        os.makedirs(DEMO_DATABASE_DIR, exist_ok=True)

        for file in files:
            try:
                if not file.filename:
                    failed.append({"filename": "unknown", "status": "error", "message": "No filename"})
                    continue
                name = secure_filename(file.filename)
                lower = name.lower()
                if lower.endswith(('.csv', '.xlsx', '.xls')):
                    dest = os.path.join(DEMO_DATA_DIR, name)
                elif lower.endswith('.db'):
                    dest = os.path.join(DEMO_DATABASE_DIR, name)
                else:
                    failed.append({"filename": name, "status": "error", "message": "Unsupported file type"})
                    continue

                content = await file.read()
                if not content:
                    failed.append({"filename": name, "status": "error", "message": "Empty file"})
                    continue
                with open(dest, 'wb') as f:
                    f.write(content)
                processed.append({"filename": name, "status": "success", "path": dest})
            except Exception as e:
                failed.append({"filename": getattr(file, 'filename', 'unknown'), "status": "error", "message": str(e)})

        # Refresh DuckDB catalog
        try:
            duckdb_service.refresh_catalog()
        except Exception as e:
            logger.warning(f"Catalog refresh failed after upload: {e}")

        return {
            "status": "success",
            "message": f"Uploaded {len(processed)} files; {len(failed)} failed",
            "results": processed + failed
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})
@app.post("/api/upload-csv-zeroetl")
async def upload_csv_zeroetl(
    file: UploadFile = File(...),
    business_context: str = Form(""),
    provider: str = Form("openai"),
    model: str = Form("gpt-4o"),
    user_id: str = Depends(get_user_id)
):
    """
    Upload CSV file and process through ZeroETL pipeline.
    Creates intelligent views across demo, federation, analytics, and semantic layers.
    """
    try:
        # Validate file type
        if not file.filename or not file.filename.lower().endswith('.csv'):
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": "Only CSV files are supported for ZeroETL processing"
                }
            )
        
        # Save uploaded file to demo_data directory (for structured data)
        upload_dir = DEMO_DATA_DIR
        os.makedirs(upload_dir, exist_ok=True)
        
        filename = secure_filename(file.filename)
        file_path = os.path.join(upload_dir, filename)
        
        # Read and save file content
        content = await file.read()
        if not content:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": "Empty file uploaded"
                }
            )
        
        with open(file_path, 'wb') as f:
            f.write(content)
        
        logger.info(f"Saved CSV file to: {file_path}")
        
        # Create ZeroETL pipeline
        from services.zeroetl_pipeline import ZeroETLPipeline
        zeroetl_pipeline = ZeroETLPipeline(provider, model, duckdb_service, neo4j_service)
        
        # Process through ZeroETL pipeline
        result = await zeroetl_pipeline.process_new_csv(file_path, business_context, user_id)
        
        # Refresh DuckDB catalog to include new views
        duckdb_service.refresh_catalog()
        
        # Format response with view information
        views_info = []
        for view in result.get("views_created", []):
            views_info.append({
                "schema": view["schema"],
                "view_name": view["view_name"],
                "type": view["type"],
                "description": view["description"]
            })
        
        return JSONResponse(
            status_code=200,
            content={
                "status": result["status"],
                "message": result["message"],
                "file_name": result["file_name"],
                "business_domain": result["business_domain"],
                "views_created": views_info,
                "entities_added": result["entities_added"],
                "zeroetl_processing": True
            }
        )
        
    except Exception as e:
        logger.error(f"ZeroETL upload failed: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": f"ZeroETL processing failed: {str(e)}",
                "zeroetl_processing": True
            }
        )


@app.get("/api/duckdb-catalog")
async def get_duckdb_catalog():
    try:
        catalog = duckdb_service.get_catalog()
        return catalog
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

@app.post("/api/refresh-knowledge-graph")
async def refresh_knowledge_graph(user_id: str = Depends(get_user_id)):
    """
    Refresh the Neo4j knowledge graph with current data.
    """
    try:
        if not neo4j_service.is_available():
            return JSONResponse(
                status_code=503, 
                content={"status": "error", "message": "Neo4j service not available"}
            )
        
        # Get current DuckDB catalog
        catalog = duckdb_service.get_catalog()
        
        # Get RAG documents (if any)
        rag_documents = []
        try:
            # Load RAG documents from the vector store
            if retriever and hasattr(retriever, 'load_documents'):
                rag_documents = retriever.load_documents()
                logger.info(f"Loaded {len(rag_documents)} RAG documents for knowledge graph")
            else:
                logger.warning("RAG retriever not available for document loading")
        except Exception as e:
            logger.warning(f"Could not retrieve RAG documents: {e}")
        
        # Create/update knowledge graph
        success = neo4j_service.create_medtronics_knowledge_graph(catalog, rag_documents)
        
        if success:
            return {
                "status": "success",
                "message": "Knowledge graph refreshed successfully"
            }
        else:
            return JSONResponse(
                status_code=500,
                content={"status": "error", "message": "Failed to refresh knowledge graph"}
            )
            
    except Exception as e:
        logger.error(f"Error refreshing knowledge graph: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e)}
        )

@app.delete("/api/delete-structured-file")
async def delete_structured_file(filename: str, user_id: str = Depends(get_user_id)):
    """
    Delete a structured data file (CSV/SQLite) and refresh DuckDB catalog.
    """
    try:
        if not filename:
            return JSONResponse(status_code=400, content={"status": "error", "message": "Filename is required"})
        
        # Determine file type and path
        lower_filename = filename.lower()
        if lower_filename.endswith(('.csv', '.xlsx', '.xls')):
            file_path = os.path.join(DEMO_DATA_DIR, filename)
        elif lower_filename.endswith('.db'):
            file_path = os.path.join(DEMO_DATABASE_DIR, filename)
        else:
            return JSONResponse(status_code=400, content={"status": "error", "message": "Unsupported file type"})
        
        # Check if file exists
        if not os.path.exists(file_path):
            return JSONResponse(status_code=404, content={"status": "error", "message": "File not found"})
        
        # Delete the file
        os.remove(file_path)
        logger.info(f"Deleted structured file: {file_path}")
        
        # Refresh DuckDB catalog
        try:
            duckdb_service.refresh_catalog()
            logger.info("DuckDB catalog refreshed after file deletion")
        except Exception as e:
            logger.warning(f"Catalog refresh failed after file deletion: {e}")
        
        return {
            "status": "success",
            "message": f"File {filename} deleted successfully"
        }
    except Exception as e:
        logger.error(f"Error deleting structured file: {str(e)}")
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

@app.post("/api/upload")
async def upload_files(files: List[UploadFile] = File(...), user_id: str = Depends(get_user_id)):
    """
    Upload files to the server.
    Files are saved to the UPLOAD_FOLDER directory.
    """
    try:
        logger.info(f"Received {len(files)} files for upload")
        
        # Use the main upload directory, no user-specific folders
        upload_dir = UPLOAD_FOLDER
        os.makedirs(upload_dir, exist_ok=True)
        logger.info(f"Upload directory: {upload_dir}")
        
        processed_files = []
        failed_files = []
        
        for file in files:
            try:
                if not file.filename:
                    logger.warning("Received file with no filename")
                    failed_files.append({
                        "filename": "unknown",
                        "status": "error",
                        "message": "File has no filename"
                    })
                    continue
                
                # Secure the filename
                filename = secure_filename(file.filename)
                file_path = os.path.join(upload_dir, filename)
                
                logger.info(f"Processing file: {filename}")
                
                # Read file content
                content = await file.read()
                if not content:
                    logger.warning(f"File {filename} is empty")
                    failed_files.append({
                        "filename": filename,
                        "status": "error",
                        "message": "File is empty"
                    })
                    continue
                
                # Save file
                with open(file_path, "wb") as f:
                    f.write(content)
                
                logger.info(f"Successfully saved file: {filename}")
                processed_files.append({
                    "filename": filename,
                    "status": "success",
                    "message": "File uploaded successfully"
                })
                
            except Exception as e:
                logger.error(f"Error processing file {file.filename}: {str(e)}")
                failed_files.append({
                    "filename": file.filename,
                    "status": "error",
                    "message": str(e)
                })
        
        return {
            "status": "success",
            "message": f"Processed {len(processed_files)} files successfully",
            "details": {
                "processed_success": len(processed_files),
                "processed_failed": len(failed_files),
                "total_files": len(files)
            },
            "results": processed_files + failed_files
        }
        
    except Exception as e:
        logger.error(f"Error in upload endpoint: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": str(e)
            }
        )

@app.post("/api/refresh-rag")
async def refresh_rag(user_id: str = Depends(get_user_id)):
    try:
        logger.info(f"Starting RAG refresh - processing all documents")
        
        # Use the main directories directly without user-specific subfolders
        upload_dir = UPLOAD_FOLDER
        docs_dir = DOCS_DIR
        
        # Create directories if they don't exist
        os.makedirs(upload_dir, exist_ok=True)
        os.makedirs(docs_dir, exist_ok=True)
        
        logger.info(f"Upload directory: {upload_dir}")
        logger.info(f"Docs directory: {docs_dir}")
        
        # Get list of files in both folders
        upload_files = set(os.listdir(upload_dir)) if os.path.exists(upload_dir) else set()
        docs_files = set(os.listdir(docs_dir)) if os.path.exists(docs_dir) else set()
        
        # Find new files in UPLOAD_FOLDER that aren't in DOCS_DIR
        new_files = upload_files - docs_files
        
        if new_files:
            logger.info(f"Found {len(new_files)} new files to copy to docs folder")
            
            # Copy new files to DOCS_DIR
            for filename in new_files:
                try:
                    source_path = os.path.join(upload_dir, filename)
                    dest_path = os.path.join(docs_dir, filename)
                    
                    # Use shutil.copy2 to preserve metadata
                    shutil.copy2(source_path, dest_path)
                    
                    logger.info(f"Successfully copied {filename} to docs folder")
                except Exception as e:
                    logger.error(f"Failed to copy {filename}: {str(e)}")
        else:
            logger.info(f"No new files found to copy")
        
        # Process all documents in the docs folder
        if os.path.exists(docs_dir) and os.listdir(docs_dir):
            # Check which preprocessor to use based on configuration
            if USE_MULTI_MODEL_EMBEDDINGS:
                logger.info("Using multi-model embeddings preprocessor")
                # Import the new multi-model preprocessor
                from preprocessv2 import preprocess_documents as preprocess_documents_v2
                results = preprocess_documents_v2(docs_dir)
            else:
                logger.info("Using standard single-model preprocessor")
                # Use the original preprocessor
                from preprocess import preprocess_documents
                results = preprocess_documents(docs_dir)
        else:
            # Handle empty docs directory
            logger.info(f"No documents found in docs directory: {docs_dir}")
            results = {
                'total_files': 0,
                'new_files': 0,
                'modified_files': 0,
                'skipped_files': 0,
                'failed_files': 0,
                'results': []
            }
        
        return JSONResponse(
            content={
                'status': 'success',
                'message': 'RAG index refresh completed',
                'details': {
                    'total_files': results['total_files'],
                    'new_files': results['new_files'],
                    'modified_files': results['modified_files'],
                    'skipped_files': results['skipped_files'],
                    'failed_files': results['failed_files'],
                    'multi_model': USE_MULTI_MODEL_EMBEDDINGS
                },
                'results': results.get('results', [])
            }
        )
    except Exception as e:
        logger.error(f"Error during RAG refresh: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={
                'status': 'error',
                'message': str(e)
            }
        )

@app.delete("/api/clear-datastore")
async def clear_datastore(user_id: str = Depends(get_user_id)):
    """
    Deletes all files in the UPLOAD_FOLDER and DOCS_DIR directories.
    """
    logger.info(f"Received request to clear datastore from user: {user_id}")
    
    deleted_files = []
    errors = []
    
    target_dirs = {
        "Uploads": UPLOAD_FOLDER,
        "Docs": DOCS_DIR
    }
    
    for dir_label, target_dir in target_dirs.items():
        if not os.path.exists(target_dir):
            logger.warning(f"{dir_label} directory not found: {target_dir}. Skipping.")
            continue
            
        logger.info(f"Clearing directory: {target_dir}")
        for filename in os.listdir(target_dir):
            file_path = os.path.join(target_dir, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path) # Use unlink to remove files and links
                    logger.info(f"Deleted file: {file_path}")
                    deleted_files.append(filename)
                elif os.path.isdir(file_path):
                    # Optionally remove directories too, or skip them
                    logger.warning(f"Skipping subdirectory: {file_path}") 
                    # To remove directories: shutil.rmtree(file_path)
            except Exception as e:
                logger.error(f"Failed to delete {file_path}. Reason: {e}")
                errors.append({"file": filename, "error": str(e)})
                
    # Log the final lists regardless of errors
    logger.info(f"Datastore clearing attempt finished. Deleted files: {deleted_files}")
    if errors:
        logger.error(f"Datastore clearing errors: {errors}")

    if not errors:
        logger.info("Datastore cleared successfully.")
        return JSONResponse(
            content={
                'status': 'success',
                'message': f'Successfully cleared datastore. Deleted {len(deleted_files)} files.',
                'deleted_files': deleted_files
            }
        )
    else:
        logger.error(f"Datastore clearing completed with errors. Deleted {len(deleted_files)} files.")
        return JSONResponse(
            status_code=500,
            content={
                'status': 'error',
                'message': f'Cleared datastore with {len(errors)} errors. Deleted {len(deleted_files)} files.',
                'deleted_files': deleted_files,
                'errors': errors
            }
        )

@app.post("/api/chat-history")
async def save_chat_history(history: ChatHistory):
    """Save chat history to a file."""
    try:
        # Create user-specific chat history directory
        chat_history_dir = os.path.join(BACKEND_DIR, "chathistory", f"userId-{history.user_id}")
        os.makedirs(chat_history_dir, exist_ok=True)
        logger.info(f"Created chat history directory: {chat_history_dir}")
        
        # Create filename from userId, title and datetime
        current_time = datetime.now().strftime("%Y%m%d-%H%M%S")
        safe_title = secure_filename(history.title)
        filename = f"{history.user_id}-{safe_title}-{current_time}.json"
        file_path = os.path.join(chat_history_dir, filename)
        
        # Prepare chat history data
        chat_data = {
            "title": history.title,
            "messages": history.messages,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        
        # Save to file
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(chat_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Saved chat history to: {file_path}")
        return {"message": "Chat history saved successfully", "filename": filename}
    except Exception as e:
        logger.error(f"Error saving chat history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/chat-history/{user_id}")
async def get_chat_history(user_id: str):
    """Get all conversation histories for a user."""
    try:
        chat_history_dir = os.path.join(BACKEND_DIR, "chathistory", f"userId-{user_id}")
        
        if not os.path.exists(chat_history_dir):
            return {"histories": []}
        
        histories = []
        for filename in os.listdir(chat_history_dir):
            if filename.endswith('.json'):
                file_path = os.path.join(chat_history_dir, filename)
                with open(file_path, 'r', encoding='utf-8') as f:
                    history_data = json.load(f)
                    # Add filename to the history data for reference
                    history_data["filename"] = filename
                    histories.append(history_data)
        
        # Sort by updated_at date, most recent first
        histories.sort(key=lambda x: x.get('updated_at', ''), reverse=True)
        
        return {"histories": histories}
    except Exception as e:
        logger.error(f"Error getting conversation history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/chat-history/{user_id}/{title}")
async def update_chat_history(user_id: str, title: str, history: ChatHistory):
    """Update an existing chat history."""
    try:
        chat_history_dir = os.path.join(BACKEND_DIR, "chathistory", user_id)
        filename = secure_filename(title) + ".json"
        file_path = os.path.join(chat_history_dir, filename)
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="Chat history not found")
        
        # Load existing history
        with open(file_path, 'r', encoding='utf-8') as f:
            existing_data = json.load(f)
        
        # Update messages and timestamp
        existing_data["messages"] = history.messages
        existing_data["updated_at"] = datetime.now().isoformat()
        
        # Save updated history
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(existing_data, f, ensure_ascii=False, indent=2)
        
        return {"message": "Chat history updated successfully"}
    except Exception as e:
        logger.error(f"Error updating chat history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Handle validation errors and provide more detailed error information
    """
    # Get error details
    error_details = exc.errors()
    
    # Log the errors
    logger.error(f"Request validation error: {error_details}")
    
    # Log request body if possible
    try:
        body = await request.json()
        logger.error(f"Request body: {json.dumps(body, indent=2)}")
    except Exception as e:
        logger.error(f"Could not read request body: {str(e)}")
    
    # Return a clear error response
    return JSONResponse(
        status_code=422,
        content={
            "detail": error_details,
            "message": "Request validation failed. Please check the format of your request."
        },
    )

# New chart request model
class ChartRequest(BaseModel):
    user_id: str
    query: str
    data_messages: List[Dict[str, Any]]
    provider: Optional[str] = "ollama"
    model: Optional[str] = "gemma3:4b"

@app.post("/api/generate-chartdata")
async def generate_chart_data(request: ChartRequest):
    """
    Generate chart data based on a query and previous messages.
    This endpoint determines the appropriate chart type and formats the data
    for visualization in the frontend.
    """
    # Generate a unique request ID
    request_id = str(uuid.uuid4())[:8]
    
    # Get a request-specific logger
    req_logger = get_request_logger(request_id)
    
    try:
        req_logger.info(f"========================= CHART DATA GENERATION REQUEST {request_id} =========================")
        req_logger.info(f"User ID: {request.user_id}")
        req_logger.info(f"Query: {request.query}")
        req_logger.info(f"Model: {request.provider}/{request.model}")
        req_logger.info(f"Number of data messages: {len(request.data_messages)}")
        
        # Create LLM service
        try:
            req_logger.info(f"Creating LLM service for {request.provider}/{request.model}...")
            llm_service = LLMFactory.create_service(
                provider=request.provider,
                model=request.model
            )
            req_logger.info(f"LLM service created successfully")
        except Exception as e:
            req_logger.error(f"Error creating LLM service: {str(e)}")
            return {
                "status": "error",
                "error": f"Failed to create LLM service: {str(e)}"
            }
            
        # Extract data from messages
        data_content = []
        for msg in request.data_messages:
            if isinstance(msg.get('content'), str) and msg.get('content').strip():
                data_content.append(msg.get('content'))
        
        if not data_content:
            req_logger.error("No valid data content found in messages")
            return {
                "status": "error",
                "error": "No data found to visualize. Please provide some data before requesting a chart."
            }
            
        # Prepare chart generation prompt with examples from JsonChartViewer
        chart_prompt = f"""
You are a data visualization expert. Your task is to analyze the data provided and create a chart visualization.

USER'S REQUEST: "{request.query}"

DATA CONTENT:
{data_content[-1] if data_content else "No data provided"}

I need you to:
1. Determine if the data is suitable for visualization. If not, explain why.
2. Choose the most appropriate chart type among: bar chart, line chart, pie chart, or doughnut chart.
3. Format the data as a JSON object that can be used for chart visualization.

IMPORTANT: Return your response in this EXACT JSON structure:
```json
{{
  "chartType": "line-basic", // Options: bar-vertical, bar-horizontal, bar-stacked, line-basic, pie, doughnut
  "chartTitle": "Chart Title",
  "chartSubTitle": "Chart Subtitle",
  "chartDataLabels": ["Category 1", "Category 2", "Category 3"],
  "chartDataSets": [
    {{
      "datasetLabel": "Dataset Label",
      "backgroundColor": "rgba(255, 99, 132, 0.6)",
      "borderColor": "rgba(255, 99, 132, 1)",
      "data": [123, 456, 789],
      "borderWidth": 1,
      "tension": 0.3, // For line charts
      "pointRadius": 3, // For line charts
      "pointHoverRadius": 5, // For line charts
      "fill": false // For line charts
    }}
  ]
}}
```

For pie/doughnut charts, you should provide an array of colors in the backgroundColor and borderColor properties.

Respond ONLY with valid JSON in the exact format above. If the data is not suitable for visualization, respond with a JSON error object:
{{
  "error": "Detailed explanation of why the data can't be visualized"
}}
"""
        
        # Call the LLM to generate chart data
        req_logger.info("Calling LLM to generate chart data")
        start_time = datetime.now()
        
        chart_generation_messages = [
            {"role": "system", "content": chart_prompt},
            {"role": "user", "content": f"Generate chart data based on: {request.query}"}
        ]
        
        try:
            chart_response = await llm_service.chat_completion(chart_generation_messages)
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            req_logger.info(f"Generated chart data in {duration:.2f} seconds")
        except Exception as e:
            req_logger.error(f"Error in chart generation: {str(e)}")
            return {
                "status": "error",
                "error": f"Failed to generate chart data: {str(e)}"
            }
        
        # Parse the response
        try:
            content = chart_response.get("content", "")
            req_logger.info(f"Raw LLM response: {content[:500]}..." if len(content) > 500 else f"Raw LLM response: {content}")
            
            # Extract JSON from response (may be wrapped in markdown code blocks)
            json_content = content
            if "```json" in content:
                json_content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                json_content = content.split("```")[1].split("```")[0].strip()
                
            # Parse JSON
            chart_data = json.loads(json_content)
            
            # Check if it's an error response
            if "error" in chart_data:
                req_logger.warning(f"LLM indicated data not suitable for chart: {chart_data['error']}")
                return {
                    "status": "error",
                    "error": chart_data["error"]
                }
                
            # Validate required fields
            if "chartType" not in chart_data:
                req_logger.error("Chart type not specified in response")
                return {
                    "status": "error",
                    "error": "Generated chart data is missing required fields"
                }
                
            # Transform the response to match frontend expected format
            transformed_data = {
                "status": "success",
                "chartType": chart_data["chartType"],
                "chartTitle": chart_data.get("chartTitle", "Chart"),
                "chartSubTitle": chart_data.get("chartSubTitle", ""),
                "chartDataLabels": chart_data.get("chartDataLabels", []),
                "chartDataSets": chart_data.get("chartDataSets", [])
            }
            
            req_logger.info(f"Chart data generation successful for type: {transformed_data['chartType']}")
            req_logger.info(f"========================= CHART DATA GENERATION COMPLETE {request_id} =========================")
            
            return transformed_data
            
        except json.JSONDecodeError as json_err:
            req_logger.error(f"Error parsing LLM response as JSON: {str(json_err)}")
            req_logger.error(f"Response content: {chart_response.get('content', '')[:500]}...")
            return {
                "status": "error",
                "error": "Generated chart data was not in valid JSON format"
            }
        except Exception as e:
            req_logger.error(f"Error processing chart data: {str(e)}")
            req_logger.error(traceback.format_exc())
            return {
                "status": "error",
                "error": f"Error processing chart data: {str(e)}"
            }
    except Exception as e:
        req_logger.error(f"Error in chart data generation: {str(e)}")
        req_logger.error(traceback.format_exc())
        return {
            "status": "error",
            "error": f"An unexpected error occurred: {str(e)}"
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8000,
        timeout_keep_alive=KEEP_ALIVE_TIMEOUT,
        timeout_graceful_shutdown=GRACEFUL_SHUTDOWN_TIMEOUT
    ) 
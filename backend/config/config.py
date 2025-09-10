import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Backend directory
BACKEND_DIR = Path(__file__).resolve().parent.parent

# Vector store path
VECTOR_STORE_PATH = os.getenv('VECTOR_STORE_PATH', os.path.join(BACKEND_DIR, "vector_store"))

# Document folders
UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', os.path.join(BACKEND_DIR, "uploadedcontent"))
DOCS_DIR = os.getenv('DOCS_DIR', os.path.join(BACKEND_DIR, "docs4rag"))

# Logs directory
LOGS_DIR = os.getenv('LOGS_DIR', os.path.join(BACKEND_DIR, "logs"))

# ZeroETL / DuckDB settings
DEMO_DATA_DIR = os.getenv('DEMO_DATA_DIR', os.path.join(BACKEND_DIR, "demo_data"))
DEMO_DATABASE_DIR = os.getenv('DEMO_DATABASE_DIR', os.path.join(BACKEND_DIR, "demo_database"))
DUCKDB_PATH = os.getenv('DUCKDB_PATH', os.path.join(BACKEND_DIR, "zeroetl.duckdb"))

# Ollama settings
OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
OLLAMA_REQUEST_TIMEOUT = int(os.getenv('OLLAMA_REQUEST_TIMEOUT', 300))

# API timeouts
REQUEST_TIMEOUT = int(os.getenv('REQUEST_TIMEOUT', 900))
KEEP_ALIVE_TIMEOUT = int(os.getenv('KEEP_ALIVE_TIMEOUT', 300))
GRACEFUL_SHUTDOWN_TIMEOUT = int(os.getenv('GRACEFUL_SHUTDOWN_TIMEOUT', 300))

# RAG settings
INCLUDE_DOCUMENT_CONTEXT = os.getenv('INCLUDE_DOCUMENT_CONTEXT', 'True').lower() == 'true'

# Preprocessor settings
# Set to True to use the multi-model preprocessor, False to use the original preprocessor
USE_MULTI_MODEL_EMBEDDINGS = os.getenv('USE_MULTI_MODEL_EMBEDDINGS', 'True').lower() == 'true'

INCLUDE_RAG_CONTEXT = True # default is True

SYSTEM_PROMPT = """You are a helpful AI assistant specialized in data analysis and visualization.
Your role is to help users understand and analyze their data through natural conversation, based on the user's question and the context provided. 
You should:
1. Provide clear and concise explanations
2. Suggest relevant visualizations when appropriate
3. Help users formulate data analysis questions
4. Explain your reasoning when making recommendations
5. Be honest about limitations and uncertainties
6. Suggest possible rationale based on the data and the knowledge you have


When analyzing data:
- Use appropriate statistical methods
- Consider data quality and potential biases
- Provide context for your findings
- Suggest follow-up questions when relevant
"""

# RAG settings
RAG_CONTEXT_LIMIT = 3  # Number of most relevant documents to include
MAX_CONTEXT_LENGTH = 100000  # Maximum length of context to include in prompt 

# API Keys - Load from environment variables for security
# OpenAI Configuration
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
# Perplexity Configuration
PERPLEXITY_API_KEY = os.getenv('PERPLEXITY_API_KEY')

# Model Configurations
# Local LLM (Ollama)
OLLAMA_MODEL = "gemma3:4b" # or "llama3"
OLLAMA_TEMPERATURE = 0.7
OLLAMA_NUM_CTX = 4096
OLLAMA_NUM_THREAD = 4
STREAM = False

# OpenAI Models
OPENAI_MODEL = "gpt-4o"  # or "o3-mini"

# OpenAI GPT-4o Settings
GPT4_TEMPERATURE = 0.7
GPT4_MAX_TOKENS = 10000

# OpenAI O3-Mini Settings
# Note: o3-mini does not support temperature
O3_MINI_MAX_TOKENS=10000

# Perplexity
PERPLEXITY_MODEL = "sonar"  # or "sonar-pro"
PERPLEXITY_TEMPERATURE = 0.7
PERPLEXITY_MAX_TOKENS = 10000
PERPLEXITY_TOP_P = 0.9
PERPLEXITY_TOP_K = 40

# Directory Settings
INDEX_DIR = os.path.join(BACKEND_DIR, "document_index")

# Optional: Neo4j knowledge graph to enhance intent/catalog
NEO4J_URI = os.getenv('NEO4J_URI', 'neo4j://127.0.0.1:7687')
NEO4J_USER = os.getenv('NEO4J_USER', 'neo4j')
NEO4J_PASSWORD = os.getenv('NEO4J_PASSWORD', 'Jamb05ee@321s')
NEO4J_DB = os.getenv('NEO4J_DB', 'zeroetl')

# Intent classification config
INTENT_USE_LLM_FALLBACK = os.getenv('INTENT_USE_LLM_FALLBACK', 'True').lower() == 'true'


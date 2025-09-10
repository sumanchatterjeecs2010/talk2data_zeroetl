import logging
import os
import sys
import time
from datetime import datetime
from logging.handlers import RotatingFileHandler
import pytz  # For timezone support

# Create logs directory if it doesn't exist
LOGS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
os.makedirs(LOGS_DIR, exist_ok=True)

# Timezone setting - Using UTC as default
TIMEZONE = pytz.timezone('UTC')

# Configure logging format with all required elements
# 1. Timestamp with Timezone
# 2. [request-requestId] (if available)
# 3. Program name
# 4. Log level
# 5. Message
LOG_FORMAT = '%(asctime)s [%(name)s] %(levelname)s: %(message)s'
REQUEST_LOG_FORMAT = '%(asctime)s [request-%(request_id)s] [%(name)s] %(levelname)s: %(message)s'
DATE_FORMAT = '%Y-%m-%d %H:%M:%S %z'  # Added timezone offset

# Section markers for important processes
class SectionMarker:
    """Helper class to create consistent section markers in logs"""
    
    # Start/End decorations
    START_MARKER = "===== {} STARTS ====="
    END_MARKER = "===== {} ENDS ====="
    
    # Common section types
    RAG_RETRIEVAL = "RAG DOCUMENTS RETRIEVAL"
    RAG_GENERATION = "RAG GENERATION"
    OLLAMA_COMPLETION = "OLLAMA SERVICE: CHAT COMPLETION"
    OPENAI_COMPLETION = "OPENAI SERVICE: CHAT COMPLETION"
    PERPLEXITY_COMPLETION = "PERPLEXITY SERVICE: CHAT COMPLETION"
    ENHANCED_CHAT = "ENHANCED CHAT REQUEST {}"
    CHART_GENERATION = "CHART DATA GENERATION {}"
    
    @staticmethod
    def start(section_type, request_id=None):
        """Generate a section start marker"""
        if request_id and "{}" in section_type:
            section_type = section_type.format(request_id)
        return SectionMarker.START_MARKER.format(section_type)
    
    @staticmethod
    def end(section_type, request_id=None):
        """Generate a section end marker"""
        if request_id and "{}" in section_type:
            section_type = section_type.format(request_id)
        return SectionMarker.END_MARKER.format(section_type)

class RequestAdapter(logging.LoggerAdapter):
    """Adapter to include request ID in log messages"""
    def process(self, msg, kwargs):
        # Ensure extra dict contains request_id
        if 'extra' not in kwargs:
            kwargs['extra'] = {}
        
        # Copy request_id from adapter's extra to kwargs['extra']
        if 'request_id' in self.extra:
            kwargs['extra']['request_id'] = self.extra['request_id']
        else:
            kwargs['extra']['request_id'] = 'unknown'
            
        return msg, kwargs

# Custom formatter that handles missing request_id
class SafeFormatter(logging.Formatter):
    """Formatter that doesn't error on missing fields"""
    def format(self, record):
        # Ensure record has request_id attribute
        if not hasattr(record, 'request_id'):
            record.request_id = 'unknown'
        return super().format(record)

def setup_logger(name, log_file, level=logging.INFO, console_level=logging.INFO, request_id=None):
    """
    Set up a logger with both file and console handlers
    
    Args:
        name: Logger name
        log_file: Log file name
        level: Log level for file handler
        console_level: Log level for console handler
        request_id: Optional request ID for request-specific logging
    
    Returns:
        Configured logger
    """
    # Choose the appropriate format based on whether this is a request logger
    log_format = REQUEST_LOG_FORMAT if request_id else LOG_FORMAT
    
    # Create formatters with SafeFormatter to handle missing fields
    file_formatter = SafeFormatter(log_format, DATE_FORMAT)
    console_formatter = SafeFormatter(log_format, DATE_FORMAT)
    
    # Create file handler
    file_handler = RotatingFileHandler(
        os.path.join(LOGS_DIR, log_file),
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5
    )
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(level)
    
    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(console_formatter)
    console_handler.setLevel(console_level)
    
    # Create logger
    logger = logging.getLogger(name)
    
    # Remove any existing handlers
    if logger.hasHandlers():
        logger.handlers.clear()
        
    logger.setLevel(min(level, console_level))  # Set to the more detailed level
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    # Wrap with request adapter if request_id is provided
    if request_id:
        return RequestAdapter(logger, {'request_id': request_id})
    
    return logger

# Create loggers with console output
rag_logger = setup_logger('rag', 'rag_generation.log', level=logging.DEBUG, console_level=logging.WARNING)
llm_logger = setup_logger('llm', 'llm.log', level=logging.DEBUG, console_level=logging.WARNING)
app_logger = setup_logger('app', 'app.log', level=logging.DEBUG, console_level=logging.WARNING)

# Set the FastAPI logger
fastapi_logger = setup_logger('fastapi', 'fastapi.log', level=logging.DEBUG, console_level=logging.WARNING)

def get_request_logger(request_id):
    """Get a logger for a specific request with the ID in the format"""
    logger_name = f"request"  # Base name is 'request', the ID is added in the format
    log_file = f"request-{request_id}.log"
    return setup_logger(logger_name, log_file, logging.DEBUG, console_level=logging.WARNING, request_id=request_id)

# Helper function to log section boundaries
def log_section(logger, section_type, is_start=True, request_id=None):
    """Log a section boundary marker"""
    if is_start:
        logger.info(SectionMarker.start(section_type, request_id))
    else:
        logger.info(SectionMarker.end(section_type, request_id)) 
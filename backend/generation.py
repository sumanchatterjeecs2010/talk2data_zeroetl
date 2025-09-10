"""
Generation module for the RAG system.
Handles response generation using retrieved documents and LLM.
Supports:
1. Local LLMs (Ollama: gemma3:4b, llama3)
2. OpenAI (gpt-4o, o3-mini)
3. Web Search (Perplexity: sonar, sonar-pro)
"""

import logging
import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from dotenv import load_dotenv
from langchain.prompts import PromptTemplate
from langchain_community.chat_models import ChatPerplexity
from langchain_community.llms.ollama import Ollama
from langchain_community.callbacks.manager import get_openai_callback
from langchain.schema import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from datetime import datetime

# Load environment variables
load_dotenv()

# Get environment variables
LOGS_DIR = Path(os.getenv('LOGS_DIR', 'logs'))
OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
PERPLEXITY_API_KEY = os.getenv('PERPLEXITY_API_KEY')

# Define available models
OLLAMA_MODELS = ["gemma3:4b", "llama3"]
OPENAI_MODELS = ["gpt-4o", "o3-mini"]
PERPLEXITY_MODELS = ["sonar", "sonar-pro"]

# Default model settings
DEFAULT_LOCAL_MODEL = "gemma3:4b"
DEFAULT_OPENAI_MODEL = "gpt-4o"
DEFAULT_PERPLEXITY_MODEL = "sonar"

# Configure logging
def setup_logging():
    """Configure logging to file only."""
    # Create logs directory if it doesn't exist
    LOGS_DIR.mkdir(exist_ok=True)
    
    # Configure logging format
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'
    
    # Configure file handler
    file_handler = logging.FileHandler(LOGS_DIR / 'rag_generation.log')
    file_handler.setFormatter(logging.Formatter(log_format, date_format))
    
    # Configure root logger - only file handler, no console handler
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # Remove any existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Add only the file handler
    root_logger.addHandler(file_handler)
    
    return root_logger

# Initialize logging
logger = setup_logging()

class ResponseGenerator:
    def __init__(
        self,
        use_local: bool = False,
        use_openai: bool = False,
        use_websearch: bool = False,
        model_name: str = None,
        model_config: Optional[Dict[str, Any]] = None,
        use_rag: bool = True
    ):
        """
        Initialize the response generator with specified flags and model.
        
        Args:
            use_local (bool): Use local Ollama models (gemma3:4b, llama3)
            use_openai (bool): Use OpenAI models (gpt-4o, o3-mini)
            use_websearch (bool): Use Perplexity models (sonar, sonar-pro)
            model_name (str): Name of the specific model to use
            model_config (Optional[Dict[str, Any]]): Additional model configuration
            use_rag (bool): Whether to use RAG (default: True)
        """
        # Validate flags and model selection
        if not any([use_local, use_openai, use_websearch]):
            raise ValueError("At least one model type flag must be True")
        
        self.use_local = use_local
        self.use_openai = use_openai
        self.use_websearch = use_websearch
        self.model_name = model_name or self._get_default_model()
        self.model_config = model_config or {}
        self.use_rag = use_rag
        
        # Validate model selection
        self._validate_model()
        
        self.llm = None
        self.chain = None
        self.setup_model()

    def _get_default_model(self) -> str:
        """Get default model based on enabled flags."""
        if self.use_local:
            return os.getenv('OLLAMA_MODEL', DEFAULT_LOCAL_MODEL)
        elif self.use_openai:
            return os.getenv('OPENAI_MODEL', DEFAULT_OPENAI_MODEL)
        elif self.use_websearch:
            return os.getenv('PERPLEXITY_MODEL', DEFAULT_PERPLEXITY_MODEL)
        return None

    def _validate_model(self) -> None:
        """Validate the model selection based on flags."""
        if self.use_local and self.model_name not in OLLAMA_MODELS:
            raise ValueError(f"Local model must be one of {OLLAMA_MODELS}")
        elif self.use_openai and self.model_name not in OPENAI_MODELS:
            raise ValueError(f"OpenAI model must be one of {OPENAI_MODELS}")
        elif self.use_websearch and self.model_name not in PERPLEXITY_MODELS:
            raise ValueError(f"Perplexity model must be one of {PERPLEXITY_MODELS}")

    def setup_model(self) -> None:
        """Setup the LLM and chain based on flags and model selection."""
        try:
            if self.use_local:
                self.llm = Ollama(
                    model=self.model_name,
                    base_url=OLLAMA_BASE_URL,
                    temperature=float(os.getenv('OLLAMA_TEMPERATURE', 0.7)),
                    num_ctx=int(os.getenv('OLLAMA_NUM_CTX', 4096)),
                    num_thread=int(os.getenv('OLLAMA_NUM_THREAD', 4))
                )
            elif self.use_openai:
                if not OPENAI_API_KEY:
                    raise ValueError("OpenAI API key not found in environment variables")
                
                # Configure OpenAI model based on model type
                if self.model_name == "o3-mini":
                    # o3-mini specific configuration (no temperature support)
                    config = {
                        "model": self.model_name,
                        "openai_api_key": OPENAI_API_KEY,
                        "max_tokens": int(os.getenv('O3_MINI_MAX_TOKENS', 500))
                    }
                    
                    # Initialize without temperature
                    self.llm = ChatOpenAI(**config)
                    
                else:  # gpt-4o
                    self.llm = ChatOpenAI(
                        model=self.model_name,
                        temperature=float(os.getenv('GPT4_TEMPERATURE', 0.7)),
                        max_tokens=int(os.getenv('GPT4_MAX_TOKENS', 500)),
                        openai_api_key=OPENAI_API_KEY
                    )
                
            elif self.use_websearch:
                if not PERPLEXITY_API_KEY:
                    raise ValueError("Perplexity API key not found in environment variables")
                self.llm = ChatPerplexity(
                    model=self.model_name,
                    api_key=PERPLEXITY_API_KEY,
                    temperature=float(os.getenv('PERPLEXITY_TEMPERATURE', 0.7)),
                    max_tokens=int(os.getenv('PERPLEXITY_MAX_TOKENS', 500)),
                    model_kwargs={
                        "frequency_penalty": float(os.getenv('PERPLEXITY_FREQUENCY_PENALTY', 1.0)),
                        "presence_penalty": float(os.getenv('PERPLEXITY_PRESENCE_PENALTY', 0.0)),
                        "top_p": float(os.getenv('PERPLEXITY_TOP_P', 0.9)),
                        "web_search_options": {
                            "search_context_size": "high"
                        }
                    }
                )
            
            # Create the chain using the new method
            prompt = self.get_qa_prompt()
            
            # For o3-mini, we need to handle the chain differently
            if self.use_openai and self.model_name == "o3-mini":
                # Create a chain without temperature
                self.chain = (
                    {"context": lambda x: x, "question": lambda x: x}
                    | prompt
                    | self.llm
                    | StrOutputParser()
                )
            else:
                self.chain = (
                    {"context": RunnablePassthrough(), "question": RunnablePassthrough()}
                    | prompt
                    | self.llm
                    | StrOutputParser()
                )
            
            logger.info(f"Successfully initialized model: {self.model_name}")
        except Exception as e:
            logger.error(f"Error setting up model: {str(e)}")
            raise

    def get_qa_prompt(self) -> PromptTemplate:
        """Get the QA prompt template."""
        template = """Use the following pieces of context to answer the question at the end. 
        If you don't know the answer, just say that you don't know, don't try to make up an answer.
        If the question is not related to the context, politely respond that you are tuned to only answer questions about the context.

        Context:
        {context}

        Question: {question}
        Answer:"""
        
        return PromptTemplate(
            template=template,
            input_variables=["context", "question"]
        )

    def generate_response(
        self,
        query: str,
        retrieved_docs: List[Dict[str, Any]],
        max_tokens: int = 500
    ) -> Dict[str, Any]:
        """
        Generate a response using the retrieved documents.
        
        Args:
            query (str): The user's query
            retrieved_docs (List[Dict[str, Any]]): Retrieved documents with their content
            max_tokens (int): Maximum number of tokens in the response
            
        Returns:
            Dict[str, Any]: Generated response with metadata
        """
        if not self.chain:
            self.setup_model()
        
        try:
            if self.use_websearch and not self.use_rag:
                # For Perplexity without RAG, use direct generation
                response = self.llm.invoke(query)
                return {
                    'response': response,
                    'query': query,
                    'num_docs_used': 0,
                    'model': self.model_name,
                    'model_type': 'websearch',
                    'timestamp': datetime.now().isoformat()
                }
            
            # Convert retrieved docs to LangChain Document format
            documents = [
                Document(
                    page_content=doc['content'],
                    metadata=doc.get('metadata', {})
                )
                for doc in retrieved_docs
            ]
            
            # Combine document contents
            context = "\n\n".join(doc.page_content for doc in documents)
            
            # Generate response using the new chain format
            response = self.chain.invoke({
                "context": context,
                "question": query
            })
            
            # Log the generation
            logger.info(f"Generated response for query: {query}")
            
            return {
                'response': response,
                'query': query,
                'num_docs_used': len(documents),
                'model': self.model_name,
                'model_type': 'local' if self.use_local else 'openai' if self.use_openai else 'websearch',
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            raise

    def test_generation(
        self,
        query: str = "What is the main topic of the documents?",
        retrieved_docs: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        """
        Test the generation system with a sample query.
        
        Args:
            query (str): Test query to use
            retrieved_docs (Optional[List[Dict[str, Any]]]): Sample retrieved documents
        """
        if retrieved_docs is None:
            # Sample documents for testing
            retrieved_docs = [
                {
                    'content': 'This is a sample document about artificial intelligence.',
                    'score': 0.95,
                    'metadata': {'source': 'test.txt'}
                }
            ]
        
        try:
            result = self.generate_response(query, retrieved_docs)
            
            print(f"\nTesting generation with query: '{query}'")
            print(f"Generated response: {result['response']}")
            print(f"Model used: {result['model']}")
            print(f"Model type: {result['model_type']}")
            print(f"Number of documents used: {result['num_docs_used']}")
            
        except Exception as e:
            print(f"\nError during generation test: {str(e)}")

if __name__ == '__main__':
    try:
        # Import the retriever to get real documents
        from retrieval import DocumentRetriever
        
        # Initialize the retriever and load the index
        retriever = DocumentRetriever()
        retriever.load_index()
        
        # Initialize the generator with default model
        model_type, model_name = "gemma3:4b", "gemma3:4b"
        generator = ResponseGenerator(
            use_local=True,
            use_openai=False,
            use_websearch=False,
            model_name=model_name
        )
        
        print("\nWelcome to the RAG Q&A System!")
        print("Press Ctrl+C to exit at any time.\n")
        
        while True:
            try:
                # Get query from user
                print("\nEnter your question:")
                query = input().strip()
                
                if not query:
                    print("Please enter a valid question.")
                    continue
                
                print("\n" + "="*50)
                print("Retrieved Documents:")
                print("="*50)
                
                # Retrieve relevant documents
                retrieved_docs = retriever.retrieve_documents(query, k=3)
                for i, doc in enumerate(retrieved_docs, 1):
                    print(f"\nDocument {i}:")
                    print("-"*30)
                    print(doc['content'])
                    print("-"*30)
                
                # Combine document contents for context
                context = "\n\n".join(doc['content'] for doc in retrieved_docs)
                
                print("\n" + "="*50)
                print("Context and Query sent to LLM:")
                print("="*50)
                print("\nContext:")
                print("-"*30)
                print(context)
                print("\nQuery:")
                print("-"*30)
                print(query)
                
                # Generate response
                result = generator.generate_response(query, retrieved_docs)
                
                print("\n" + "="*50)
                print("LLM Response:")
                print("="*50)
                print(result['response'])
                
            except KeyboardInterrupt:
                print("\n\nExiting the RAG Q&A System. Goodbye!")
                break
            except Exception as e:
                print(f"\nError: {str(e)}")
                print("Please try again with a different question.")
                continue
                
    except FileNotFoundError as e:
        print(f"\nError: {str(e)}")
        print("\nPlease run preprocess.py first to create the index.")
    except Exception as e:
        print(f"\nError: {str(e)}")
        print("\nPossible solutions:")
        print("1. Make sure you have run preprocess.py to create the index")
        print("2. For Ollama, ensure the service is running locally")
        print("3. Check if you have all required dependencies installed")
        print("4. Verify that you have internet access for API-based models")
        print("5. Make sure you have documents in the docs4rag directory")
        print("6. Check if you have set up your API keys in the .env file")
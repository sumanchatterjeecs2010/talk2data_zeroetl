"""
Retrieval module for the RAG system.
Handles loading and querying the FAISS index created by preprocess.py.
"""

import logging
from pathlib import Path
from typing import List, Dict, Any
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
# CrossEncoder import removed - using vector similarity scores directly
from dotenv import load_dotenv
import os
import sys
import json
import pickle

# Add backend directory to Python path
BACKEND_DIR = Path(__file__).resolve().parent
sys.path.append(str(BACKEND_DIR))

from config.config import (
    LOGS_DIR,
    VECTOR_STORE_PATH,
    DOCS_DIR
)

# Load environment variables
load_dotenv()

# Configure logging
def setup_logging():
    """Configure logging to both file and console."""
    # Create logs directory if it doesn't exist
    log_dir = Path(LOGS_DIR)
    log_dir.mkdir(exist_ok=True)
    
    # Configure logging format
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'
    
    # Configure file handler
    file_handler = logging.FileHandler(log_dir / 'rag_retrieval.log')
    file_handler.setFormatter(logging.Formatter(log_format, date_format))
    
    # Configure console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter(log_format, date_format))
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    return root_logger

# Initialize logging
logger = setup_logging()

class DocumentRetriever:
    def __init__(self, index_path: str = VECTOR_STORE_PATH):
        """
        Initialize the document retriever.
        
        Args:
            index_path (str): Path to the FAISS index directory
        """
        self.index_path = Path(index_path)
        self.neo4j_service = None  # Will be set later if available
        
        # Check for GPU availability
        import torch
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        if self.device == 'cuda':
            logger.info("Using GPU acceleration")
        else:
            logger.info("Using CPU - processing will be slower")
            
        # Initialize with default model, will be updated when loading index
        self.embedding_model = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-mpnet-base-v2",
            model_kwargs={'device': self.device},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        # Cross-encoder reranker disabled for reliability
        # Using vector similarity scores directly instead
        self.reranker = None
    
    def set_neo4j_service(self, neo4j_service):
        """Set the Neo4j service for entity-aware retrieval."""
        self.neo4j_service = neo4j_service
        logger.info("Connected Neo4j service to DocumentRetriever for entity-aware retrieval")
    
    def is_relevant_to_query(self, query: str, documents: List[Dict[str, Any]], threshold: float = 0.3) -> bool:
        """
        Check if retrieved documents are relevant to the query using vector similarity scores.
        Returns True if at least one document is above the relevance threshold.
        
        Args:
            query (str): The search query
            documents (List[Dict[str, Any]]): Retrieved documents with their content
            threshold (float): Minimum relevance score threshold (not used for vector scores)
            
        Returns:
            bool: True if documents are relevant, False otherwise
        """
        if not documents:
            logger.info("No documents provided for relevance check")
            return False
        
        try:
            # Use vector similarity scores directly (cross-encoder disabled for reliability)
            vector_scores = [doc.get('score', 0) for doc in documents]
            max_vector_score = max(vector_scores) if vector_scores else 0
            avg_vector_score = sum(vector_scores) / len(vector_scores) if vector_scores else 0
            
            logger.info(f"Vector similarity scores - Max: {max_vector_score:.4f}, Avg: {avg_vector_score:.4f}")
            
            # For L2 distance scores, use a low threshold since lower distance = more similar
            # L2 distance range: 0 (identical) to ∞ (completely different)
            # For normalized embeddings, typical ranges:
            # - <0.5: Very similar (high relevance)
            # - 0.5-1.0: Somewhat similar (moderate relevance)  
            # - 1.0-2.0: Not very similar (low relevance)
            # - >2.0: Very different (irrelevant)
            vector_threshold = 1.0  # L2 distance threshold - lower distance = more relevant
            
            # Consider relevant if max vector score is BELOW the threshold (lower distance = more similar)
            is_relevant = max_vector_score <= vector_threshold
            
            if is_relevant:
                logger.info(f"Documents are relevant based on vector scores (max: {max_vector_score:.4f})")
            else:
                logger.info(f"Documents are not relevant based on vector scores (max: {max_vector_score:.4f})")
            
            return is_relevant
            
        except Exception as e:
            logger.error(f"Error in vector similarity relevance check: {str(e)}")
            # If we can't determine relevance, assume documents are relevant
            # to avoid blocking valid queries when the scoring mechanism fails
            logger.warning("Unable to determine relevance, assuming documents are relevant to avoid blocking valid queries")
            return True
    
    def load_documents(self) -> List[Dict[str, Any]]:
        """
        Load all documents from the vector store for knowledge graph creation.
        Returns a list of document metadata and content.
        """
        documents = []
        try:
            # Load the main index file which contains document metadata
            index_file_path = os.path.join(self.index_path, "index.pkl")
            if os.path.exists(index_file_path):
                with open(index_file_path, 'rb') as f:
                    index_data = pickle.load(f)
                    
                    # The index.pkl contains a tuple: (docstore, docstore_dict)
                    if isinstance(index_data, tuple) and len(index_data) == 2:
                        docstore, docstore_dict = index_data
                        
                        # Extract documents from the docstore
                        for doc_id in docstore_dict.values():
                            try:
                                doc = docstore.search(doc_id)
                                if doc:
                                    # Convert document to dict format expected by Neo4j
                                    doc_dict = {
                                        'content': doc.page_content,
                                        'metadata': doc.metadata
                                    }
                                    documents.append(doc_dict)
                            except Exception as e:
                                logger.warning(f"Error loading document {doc_id}: {e}")
                        
                        logger.info(f"Loaded {len(documents)} documents from index.pkl")
                    else:
                        logger.warning("Index.pkl format not recognized")
            else:
                logger.warning("Index.pkl not found, cannot load documents for knowledge graph")
                
        except Exception as e:
            logger.error(f"Error loading documents: {e}")
            
        return documents

    def load_index(self) -> None:
        """
        Load the FAISS index from disk.
        """
        if not os.path.exists(self.index_path):
            error_msg = (
                f"Index path not found: {self.index_path}. "
                "Please run preprocess.py or preprocessv2.py first to create the index."
            )
            logger.error(error_msg)
            raise FileNotFoundError(error_msg)
            
        # Check for manifest.json which indicates multi-model indices
        manifest_path = os.path.join(self.index_path, "manifest.json")
        if os.path.exists(manifest_path):
            logger.info(f"Loading indices from manifest at {manifest_path}")
            try:
                with open(manifest_path, 'r') as f:
                    manifest = json.load(f)
                
                # Get the models from the manifest
                models = manifest.get("models", [])
                if not models:
                    raise ValueError("No models found in manifest")
                    
                logger.info(f"Found {len(models)} models in manifest")
                
                # Use the first model for simplicity
                # In a production system, you might want to use all models or select based on query
                model_name = models[0]
                logger.info(f"Loading index for model: {model_name}")
                
                # Create a safe directory name from the model name
                safe_name = model_name.replace('/', '-').replace(':', '-')
                model_dir = os.path.join(self.index_path, safe_name)
                
                if not os.path.exists(model_dir):
                    raise ValueError(f"Model directory not found: {model_dir}")
                
                # Update the embedding model to match the index
                self.embedding_model = HuggingFaceEmbeddings(
                    model_name=model_name,
                    model_kwargs={'device': self.device},
                    encode_kwargs={'normalize_embeddings': True}
                )
                
                # Load the index
                self.index = FAISS.load_local(
                    str(model_dir), 
                    self.embedding_model,
                    allow_dangerous_deserialization=True
                )
                logger.info(f"Successfully loaded index for model {model_name}")
                
            except Exception as e:
                logger.error(f"Error loading multi-model index: {str(e)}")
                raise
        else:
            # Try loading the legacy single-model index
            logger.info(f"Loading legacy index from {self.index_path}")
            try:
                # Initialize the embedding model
                embedding_model = HuggingFaceEmbeddings(
                    model_name=self.embedding_model.model_name,
                    model_kwargs={'device': self.device},
                    encode_kwargs={'normalize_embeddings': True}
                )
                
                # Load the index
                try:
                    self.index = FAISS.load_local(
                        self.index_path, 
                        embedding_model,
                        allow_dangerous_deserialization=True
                    )
                    logger.info(f"Successfully loaded legacy index with {len(self.index.docstore._dict)} documents")
                except Exception as e:
                    logger.error(f"Error loading index files: {str(e)}")
                    error_msg = (
                        f"Failed to load FAISS index from {self.index_path}. "
                        "Please run preprocess.py or preprocessv2.py to create a valid index."
                    )
                    raise FileNotFoundError(error_msg)
            except Exception as e:
                logger.error(f"Error loading legacy index: {str(e)}")
                raise

    def retrieve_documents(self, query: str, k: int = 5, use_neo4j: bool = True) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents for a given query with optional Neo4j entity enhancement.
        
        Args:
            query (str): The search query
            k (int): Number of documents to retrieve
            use_neo4j (bool): Whether to use Neo4j for entity-aware retrieval
            
        Returns:
            List[Dict[str, Any]]: List of retrieved documents with their metadata
        """
        if self.index is None:
            try:
                self.load_index()
            except FileNotFoundError as e:
                logger.warning(f"RAG index not found: {e}")
                logger.warning("Returning empty results. Please run document preprocessing to create the index.")
                return []
            except Exception as e:
                logger.error(f"Error loading RAG index: {e}")
                return []
            
        try:
            # Enhance query with Neo4j entities if available
            enhanced_query = query
            if use_neo4j and self.neo4j_service and self.neo4j_service.is_available():
                try:
                    # Get related entities from Neo4j
                    entities = self.neo4j_service.get_related_entities(query, limit=5)
                    if entities:
                        # Extract entity names and add to query
                        entity_names = [entity.get("name", "") for entity in entities if entity.get("name")]
                        if entity_names:
                            enhanced_query = f"{query} {' '.join(entity_names)}"
                            logger.info(f"Enhanced query with {len(entity_names)} entities: {entity_names}")
                except Exception as e:
                    logger.warning(f"Failed to enhance query with Neo4j entities: {e}")
            
            # First retrieve more candidates using vector search
            initial_k = max(20, k * 4)  # Retrieve more candidates for reranking
            results = self.index.similarity_search_with_score(enhanced_query, k=initial_k)
            
            logger.info(f"Retrieved {len(results)} initial candidates from vector search")
            
            # If we got fewer results than requested k, just return them
            if len(results) <= k:
                return [
                    {
                        'content': doc.page_content,
                        'metadata': doc.metadata,
                        'score': score
                    }
                    for doc, score in results
                ]
                
            # Prepare data for reranking
            documents = [doc.page_content for doc, _ in results]
            doc_metadata = [doc.metadata for doc, _ in results]
            
            # Use original vector similarity scores (cross-encoder disabled for reliability)
            # Extract original scores from the search results
            original_scores = [score for _, score in results]
            
            # Create document-score pairs using original vector scores
            doc_score_pairs = list(zip(documents, doc_metadata, original_scores))
            
            # Sort by original vector score (higher is better)
            doc_score_pairs.sort(key=lambda x: x[2], reverse=True)
            
            # Add document source diversity
            diverse_results = []
            seen_sources = set()
            
            # Take top results while prioritizing diversity
            for content, metadata, score in doc_score_pairs:
                source = metadata.get('source', 'unknown')
                # Only add if we haven't seen this source yet
                if source not in seen_sources:
                    diverse_results.append((content, metadata, score))
                    seen_sources.add(source)
                    # Stop when we have enough diverse results
                    if len(diverse_results) >= k:
                        break
            
            # If we don't have enough diverse results, add more from top results
            if len(diverse_results) < k:
                for content, metadata, score in doc_score_pairs:
                    source = metadata.get('source', 'unknown')
                    if source in seen_sources:
                        # Skip if we've already added a document from this source
                        continue
                    
                    diverse_results.append((content, metadata, score))
                    seen_sources.add(source)
                    if len(diverse_results) >= k:
                        break
                    
            # If we still don't have enough, fill with highest scored documents regardless of source
            if len(diverse_results) < k:
                for content, metadata, score in doc_score_pairs:
                    pair_tuple = (content, metadata, score)
                    if pair_tuple not in diverse_results:
                        diverse_results.append(pair_tuple)
                        if len(diverse_results) >= k:
                            break
            
            logger.info(f"Reranked results with diversity, selected {len(diverse_results)} documents from {len(seen_sources)} unique sources")
            
            # Format the results
            return [
                {
                    'content': content,
                    'metadata': metadata,
                    'score': float(score)  # Ensure score is a Python float
                }
                for content, metadata, score in diverse_results
            ]
        except Exception as e:
            logger.error(f"Error retrieving documents: {str(e)}")
            raise

if __name__ == '__main__':
    try:
        # Example usage
        retriever = DocumentRetriever()
        
        print("\nDocument Retriever CLI Tool")
        print("===========================")
        print("Enter a query to test retrieval, or 'exit' to quit.")
        
        while True:
            # Get query from user input
            query = input("\nEnter your query: ")
            
            # Exit condition
            if query.lower() in ['exit', 'quit', 'q']:
                print("Exiting retriever tool.")
                break
                
            if not query.strip():
                print("Query cannot be empty. Please try again.")
                continue
            
            print(f"\nSearching for: '{query}'")
            
            # Perform retrieval
            results = retriever.retrieve_documents(query)
            
            # Display results
            print(f"\nFound {len(results)} relevant documents:")
            for i, result in enumerate(results, 1):
                print(f"\n{i}. Score: {result['score']:.4f}")
                source = result['metadata'].get('source')
                print(f"Source: {source}")
                content_preview = result['content'][:200] + "..." if len(result['content']) > 200 else result['content']
                print(f"Content: {content_preview}")
            
            if not results:
                print("No relevant documents found.")
                
    except FileNotFoundError as e:
        print(f"\nError: {str(e)}")
        print("\nPlease run preprocess.py first to create the index.")
    except Exception as e:
        print(f"\nError: {str(e)}")
        print("\nPossible solutions:")
        print("1. Make sure you have run preprocess.py to create the index")
        print("2. Check if the index directory exists at 'vector_store'")
        print("3. Verify that all required dependencies are installed")
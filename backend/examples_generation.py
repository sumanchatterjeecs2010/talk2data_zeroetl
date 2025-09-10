"""
Examples demonstrating different ways to use the ResponseGenerator.
This file shows various configurations and use cases.
"""

from generation import ResponseGenerator
from retrieval import DocumentRetriever

def main():
    # Initialize the document retriever (needed for all examples)
    retriever = DocumentRetriever()
    retriever.load_index()
    
    # Sample query
    query = "What are the key financial metrics in the documents?"
    
    # Get relevant documents
    retrieved_docs = retriever.retrieve_documents(query, k=3)
    
    # Example 1: Using Local LLM (Ollama with gemma3)
    print("\n=== Example 1: Local LLM (gemma3:4b) ===")
    generator_local = ResponseGenerator(
        use_local=True,
        model_name="gemma3:4b",  # Using gemma3 model
        model_config={
            "temperature": 0.7,
            "num_ctx": 4096,
            "num_thread": 4
        }
    )
    result = generator_local.generate_response(query, retrieved_docs)
    print(f"Response: {result['response']}")
    
    # Example 2: Using Local LLM (Ollama with llama3)
    # print("\n=== Example 2: Local LLM (llama3) ===")
    # generator_local_llama = ResponseGenerator(
    #     use_local=True,
    #     model_name="llama3"  # Using default configuration from .env
    # )
    # result = generator_local_llama.generate_response(query, retrieved_docs)
    # print(f"Response: {result['response']}")
    
    # Example 3: Using OpenAI (gpt-4o with max_tokens)
    print("\n=== Example 3: OpenAI (gpt-4o) ===")
    generator_openai = ResponseGenerator(
        use_openai=True,
        model_name="gpt-4o",
        model_config={
            "temperature": 0.7,
            "max_tokens": 500  # For gpt-4o, use max_tokens
        }
    )
    result = generator_openai.generate_response(query, retrieved_docs)
    print(f"Response: {result['response']}")
    
    # Example 4: Using OpenAI (o3-mini) with default configuration
    print("\n=== Example 4: OpenAI (o3-mini) ===")
    generator_openai_mini = ResponseGenerator(
        use_openai=True,
        model_name="o3-mini"  # Note: o3-mini does not support temperature parameter
    )
    result = generator_openai_mini.generate_response(query, retrieved_docs)
    print(f"Response: {result['response']}")
    
    # Example 5: Using Perplexity (sonar) with and without RAG
    print("\n=== Example 5: Perplexity (sonar) with RAG ===")
    generator_perplexity_rag = ResponseGenerator(
        use_websearch=True,
        model_name="sonar",
        model_config={
            "temperature": 0.2,  # Default temperature for Perplexity
            "max_tokens": 500,
            "model_kwargs": {
                "frequency_penalty": 1.0,
                "presence_penalty": 0.0,
                "top_p": 0.9,
                "web_search_options": {
                    "search_context_size": "high"
                }
            }
        }
    )
    result = generator_perplexity_rag.generate_response(query, retrieved_docs)
    print(f"Response with RAG: {result['response']}")
    
    print("\n=== Example 5b: Perplexity (sonar) without RAG ===")
    generator_perplexity_direct = ResponseGenerator(
        use_websearch=True,
        model_name="sonar",
        model_config={
            "temperature": 0.2,
            "max_tokens": 500,
            "model_kwargs": {
                "frequency_penalty": 1.0,
                "presence_penalty": 0.0,
                "top_p": 0.9,
                "web_search_options": {
                    "search_context_size": "high"
                }
            }
        },
        use_rag=False  # Disable RAG for direct query
    )
    result = generator_perplexity_direct.generate_response(query, [])  # Empty list for no context
    print(f"Response without RAG: {result['response']}")
    
    # Example 6: Using Default Configuration
    print("\n=== Example 7: Using Default Configuration ===")
    generator_default = ResponseGenerator(
        use_local=True,  # Will use gemma3:4b by default
        model_name="gemma3:4b"  # Explicitly set the model name
    )
    result = generator_default.generate_response(query, retrieved_docs)
    print(f"Response: {result['response']}")
    
    # Example 7: Custom Query with Different k Values
    # print("\n=== Example 8: Custom Query with Different k Values ===")
    # custom_query = "What are the total expenses?"
    # # Get more documents for this query
    # custom_docs = retriever.retrieve_documents(custom_query, k=5)
    # generator = ResponseGenerator(use_local=True)
    # result = generator.generate_response(custom_query, custom_docs)
    # print(f"Response: {result['response']}")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nError: {str(e)}")
        print("\nPossible solutions:")
        print("1. Make sure you have run preprocess.py first to create the index")
        print("2. Check if your .env file is properly configured")
        print("3. For local models, ensure Ollama is running (ollama serve)")
        print("4. For API models, verify your API keys are correct")
        print("5. Check if you have documents in the docs4rag directory") 
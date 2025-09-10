import httpx
from typing import List, Dict, Any, Union
import os
import sys
import json
import traceback
import logging
from pathlib import Path
from datetime import datetime

# Add the backend directory to the path when running directly
if __name__ == "__main__":
    CURRENT_DIR = Path(__file__).resolve().parent
    BACKEND_DIR = CURRENT_DIR.parent
    PROJECT_ROOT = BACKEND_DIR.parent
    sys.path.append(str(BACKEND_DIR))
    sys.path.append(str(PROJECT_ROOT))

from config.config import (
    OLLAMA_BASE_URL, 
    OLLAMA_MODEL,
    SYSTEM_PROMPT, 
    STREAM,
    INCLUDE_DOCUMENT_CONTEXT,
    OLLAMA_REQUEST_TIMEOUT
)
from config.logging_config import llm_logger

class OllamaService:
    """
    Service for interacting with locally hosted Ollama models like gemma3:4b.
    This service handles API communication with the Ollama server.
    """
    
    def __init__(self, 
                 base_url: str = None, 
                 model: str = None, 
                 system_prompt: str = None,
                 temperature: float = 0.7,
                 top_p: float = 0.9,
                 top_k: int = 40,
                 num_ctx: int = 4096,
                 max_tokens: int = 1024):
        """
        Initialize OllamaService.
        
        Args:
            base_url: URL of the Ollama server (defaults to OLLAMA_BASE_URL from config)
            model: Model name to use (defaults to OLLAMA_MODEL from config)
            system_prompt: System prompt to use (defaults to SYSTEM_PROMPT from config)
            temperature: Controls randomness (0.0 to 1.0)
            top_p: Controls diversity via nucleus sampling
            top_k: Controls diversity via limiting vocabulary options
            num_ctx: Context window size
            max_tokens: Maximum number of tokens to generate
        """
        self.base_url = base_url or OLLAMA_BASE_URL
        self.model = model or OLLAMA_MODEL
        self.system_prompt = system_prompt or SYSTEM_PROMPT
        self.temperature = temperature
        self.top_p = top_p
        self.top_k = top_k
        self.num_ctx = num_ctx
        self.max_tokens = max_tokens
        
        llm_logger.info(f"Initialized OllamaService with model {self.model} at {self.base_url}")

    async def chat_completion(self, 
                             messages: List[Dict[str, Any]], 
                             stream: bool = False) -> Dict[str, Any]:
        """
        Generate a chat completion from the Ollama API based on message history.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content' keys
            stream: Whether to stream the response
            
        Returns:
            Dictionary containing the generated response
        """
        try:
            llm_logger.info(f"======== OLLAMA SERVICE: CHAT COMPLETION ========")
            llm_logger.info(f"Model: {self.model}")
            llm_logger.info(f"Input message count: {len(messages)}")
            llm_logger.info(f"Parameters: temp={self.temperature}, top_p={self.top_p}, top_k={self.top_k}, max_tokens={self.max_tokens}")
            
            # Format messages for Ollama
            formatted_messages = []
            
            # Add system message if it's not already included
            has_system = any(msg.get("role") == "system" for msg in messages)
            final_system_prompt = self.system_prompt
            # Append Markdown instruction to the system prompt
            markdown_instruction = "\n\nPlease format your entire response using Github Flavored Markdown. Use appropriate formatting for lists (using 4 spaces for indentation of nested lists), tables, code blocks, bold text, etc."
            if final_system_prompt:
                final_system_prompt += markdown_instruction
            formatted_messages.append({
                "role": "system",
                "content": final_system_prompt
            })
            
            # Add the rest of the messages
            for i, msg in enumerate(messages):
                # Extract the role and content
                role = msg.get('role', 'user')
                
                # Handle different content formats
                content = msg.get('content', '')
                content_type = type(content).__name__
                
                if isinstance(content, dict) and 'value' in content:
                    content = content['value']
                    llm_logger.debug(f"Message {i+1}: Extracted content from 'value' key")
                elif isinstance(content, dict) and 'text' in content:
                    content = content['text']
                    llm_logger.debug(f"Message {i+1}: Extracted content from 'text' key")
                
                # Log message details
                content_preview = content[:50] + "..." if len(content) > 50 else content
                llm_logger.debug(f"Message {i+1}: role={role}, type={content_type}, content={content_preview}")
                    
                formatted_messages.append({
                    "role": role,
                    "content": content
                })
            
            llm_logger.info(f"Sending {len(formatted_messages)} messages to Ollama API")
            
            # Construct the payload
            payload = {
                "model": self.model,
                "messages": formatted_messages,
                "stream": stream,
                "options": {
                    "temperature": self.temperature,
                    "top_p": self.top_p,
                    "top_k": self.top_k,
                    "num_ctx": self.num_ctx,
                    "max_tokens": self.max_tokens
                }
            }
            
            llm_logger.debug(f"Ollama API payload: {json.dumps(payload, ensure_ascii=False)}")
            
            # Send request to Ollama API
            llm_logger.info(f"Sending request to Ollama API at {self.base_url}")
            start_time = datetime.now()
            
            async with httpx.AsyncClient() as client:
                try:
                    response = await client.post(
                        f"{self.base_url}/api/chat",
                        json=payload,
                        timeout=OLLAMA_REQUEST_TIMEOUT
                    )
                    
                    end_time = datetime.now()
                    duration = (end_time - start_time).total_seconds()
                    llm_logger.info(f"Received response in {duration:.2f} seconds (status: {response.status_code})")
                    
                    if response.status_code != 200:
                        error_msg = f"Ollama API error: {response.status_code} - {response.text}"
                        llm_logger.error(error_msg)
                        return {"error": error_msg}
                    
                    data = response.json()
                    
                    # Log token usage if available
                    if 'eval_count' in data:
                        llm_logger.info(f"Tokens: {data.get('eval_count', 'N/A')}")
                    if 'prompt_eval_count' in data:
                        llm_logger.info(f"Prompt tokens: {data.get('prompt_eval_count', 'N/A')}")
                    
                    # Extract and return the response content
                    response_message = data.get("message", {})
                    if not response_message:
                        error_msg = "No response message received from Ollama API"
                        llm_logger.error(error_msg)
                        return {"error": error_msg}
                    
                    content = response_message.get("content", "")
                    content_preview = content[:100] + "..." if len(content) > 100 else content
                    llm_logger.info(f"Response content: {content_preview}")
                    llm_logger.info(f"Response length: {len(content)} characters")
                    llm_logger.info(f"======== OLLAMA SERVICE: COMPLETE ========")
                    
                    return {
                        "role": "assistant",
                        "content": content,
                        "model": self.model
                    }
                
                except httpx.ReadTimeout:
                    error_msg = f"Request to Ollama API timed out after {OLLAMA_REQUEST_TIMEOUT} seconds"
                    llm_logger.error(error_msg)
                    llm_logger.info(f"======== OLLAMA SERVICE: ERROR ========")
                    return {"error": error_msg}
                except httpx.ConnectTimeout:
                    error_msg = "Failed to connect to Ollama API. Is Ollama running?"
                    llm_logger.error(error_msg)
                    llm_logger.info(f"======== OLLAMA SERVICE: ERROR ========")
                    return {"error": error_msg}
                except httpx.ConnectError:
                    error_msg = "Connection error. Is Ollama running?"
                    llm_logger.error(error_msg)
                    llm_logger.info(f"======== OLLAMA SERVICE: ERROR ========")
                    return {"error": error_msg}
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            llm_logger.error(f"{error_msg}\n{traceback.format_exc()}")
            llm_logger.info(f"======== OLLAMA SERVICE: ERROR ========")
            return {"error": error_msg}
            
    async def generate_with_context(self, query: str, context: str = "") -> Dict[str, Any]:
        """
        Generate a response incorporating a context and query.
        
        Args:
            query: The user's query
            context: Additional context to include
            
        Returns:
            Dictionary containing the generated response
        """
        # Format messages with system prompt, context (if provided), and query
        messages = [
            {
                "role": "system",
                "content": self.system_prompt
            }
        ]
        
        # Add context if provided
        if context:
            messages.append({
                "role": "user", 
                "content": f"Here is some context information: {context}"
            })
            messages.append({
                "role": "assistant",
                "content": "I'll use this context to answer your questions."
            })
        
        # Add user query
        messages.append({
            "role": "user",
            "content": query
        })
        
        # Call the chat completion API
        return await self.chat_completion(messages)

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the current model.
        
        Returns:
            Dictionary with model information
        """
        return {
            "provider": "ollama",
            "model": self.model,
            "config": {
                "temperature": self.temperature,
                "top_p": self.top_p,
                "top_k": self.top_k,
                "num_ctx": self.num_ctx,
                "max_tokens": self.max_tokens
            }
        }

# For testing
if __name__ == "__main__":
    import asyncio
    
    async def test_ollama():
        service = OllamaService()
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Tell me about Gemma 3."}
        ]
        response = await service.chat_completion(messages)
        print(f"Response: {response.get('content', '')}")
        
        # Test with context
        context = "Gemma 3 is an open model by Google based on Gemini technology."
        query = "What is Gemma 3?"
        response = await service.generate_with_context(query, context)
        print(f"Response with context: {response.get('content', '')}")
    
    asyncio.run(test_ollama()) 
import os
import sys
import json
import traceback
import logging
from typing import List, Dict, Any, Union, Optional
from pathlib import Path
import httpx
from datetime import datetime

# Add the backend directory to the path when running directly
if __name__ == "__main__":
    CURRENT_DIR = Path(__file__).resolve().parent
    BACKEND_DIR = CURRENT_DIR.parent
    PROJECT_ROOT = BACKEND_DIR.parent
    sys.path.append(str(BACKEND_DIR))
    sys.path.append(str(PROJECT_ROOT))
    
    # Load environment variables when running directly
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BACKEND_DIR, ".env"))
    print(f"Loaded environment from: {os.path.join(BACKEND_DIR, '.env')}")

from config.logging_config import llm_logger
from config.config import PERPLEXITY_API_KEY

class PerplexityService:
    """
    Service for interacting with Perplexity AI models like sonar and sonar-pro.
    This service handles API communication with the Perplexity API.
    """
    
    def __init__(self, 
                 api_key: str = None,
                 model: str = "sonar",
                 system_prompt: str = "You are a helpful AI assistant.",
                 temperature: float = 0.7,
                 max_tokens: int = 1024,
                 top_p: float = 0.9,
                 presence_penalty: float = 0.0,
                 frequency_penalty: float = 0.0,
                 web_search: bool = True,
                 web_search_context_size: str = "high"):
        """
        Initialize PerplexityService.
        
        Args:
            api_key: Perplexity API key (defaults to PERPLEXITY_API_KEY environment variable)
            model: Model name to use (defaults to sonar-small-chat)
            system_prompt: System prompt to use
            temperature: Controls randomness (0.0 to 1.0)
            max_tokens: Maximum number of tokens to generate
            top_p: Controls diversity via nucleus sampling
            presence_penalty: Penalizes tokens already in the context
            frequency_penalty: Penalizes frequent tokens
            web_search: Whether to use web search capabilities
            web_search_context_size: Size of web search context ("medium" or "high")
        """
        # Use provided API key, env variable, or config value
        self.api_key = api_key or os.getenv("PERPLEXITY_API_KEY") or PERPLEXITY_API_KEY
        
        if not self.api_key:
            raise ValueError("Perplexity API key not provided and not found in environment variables or config")
            
        # Set the API base URL
        self.api_base = "https://api.perplexity.ai/chat/completions"
        
        # Model settings
        self.model = model
        self.system_prompt = system_prompt
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.top_p = top_p
        self.presence_penalty = presence_penalty
        self.frequency_penalty = frequency_penalty
        
        # Web search settings
        self.web_search = web_search
        self.web_search_context_size = web_search_context_size
        
        llm_logger.info(f"Initialized PerplexityService with model {self.model}, web_search={self.web_search}")
    
    async def chat_completion(self, 
                             messages: List[Dict[str, Any]], 
                             stream: bool = False) -> Dict[str, Any]:
        """
        Generate a chat completion from the Perplexity API based on message history.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content' keys
            stream: Whether to stream the response (not supported for Perplexity)
            
        Returns:
            Dictionary containing the generated response
        """
        try:
            llm_logger.info(f"======== PERPLEXITY SERVICE: CHAT COMPLETION ========")
            llm_logger.info(f"Model: {self.model}")
            llm_logger.info(f"Input message count: {len(messages)}")
            llm_logger.info(f"Parameters: temp={self.temperature}, top_p={self.top_p}, max_tokens={self.max_tokens}, " +
                         f"freq_penalty={self.frequency_penalty}, pres_penalty={self.presence_penalty}")
            llm_logger.info(f"Web search: {self.web_search}, context size: {self.web_search_context_size if self.web_search else 'N/A'}")
            
            # Format messages for Perplexity
            formatted_messages = []
            
            # Add system message if it's not already included
            has_system = any(msg.get("role") == "system" for msg in messages)
            if not has_system and self.system_prompt:
                llm_logger.info(f"Adding system prompt: {self.system_prompt[:50]}..." if len(self.system_prompt) > 50 else f"Adding system prompt: {self.system_prompt}")
                formatted_messages.append({
                    "role": "system",
                    "content": self.system_prompt
                })
            
            # Add the rest of the messages
            for i, msg in enumerate(messages):
                # Extract the role and content
                role = msg.get('role', 'user')
                
                # Convert ai to assistant if needed
                if role == "ai":
                    role = "assistant"
                    llm_logger.debug(f"Message {i+1}: Converted 'ai' role to 'assistant'")
                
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
            
            llm_logger.info(f"Sending {len(formatted_messages)} messages to Perplexity API")
            
            # Handle streaming (not supported for Perplexity)
            if stream:
                llm_logger.warning("Streaming not supported for Perplexity API")
                llm_logger.info(f"======== PERPLEXITY SERVICE: ERROR ========")
                return {"error": "Streaming not supported for Perplexity API"}
            
            # Construct the payload
            payload = {
                "model": self.model,
                "messages": formatted_messages,
                "max_tokens": self.max_tokens,
                "temperature": self.temperature,
                "top_p": self.top_p,
                "frequency_penalty": self.frequency_penalty,
                "presence_penalty": self.presence_penalty
            }
            
            # Add web search if enabled
            if self.web_search:
                payload["context_source"] = {
                    "type": "web_search",
                    "options": {
                        "context_size": self.web_search_context_size
                    }
                }
                llm_logger.info(f"Web search enabled with context size: {self.web_search_context_size}")
            
            llm_logger.debug(f"Perplexity API payload: {json.dumps(payload, ensure_ascii=False)}")
            
            # Send request to Perplexity API
            llm_logger.info(f"Sending request to Perplexity API")
            start_time = datetime.now()
            
            async with httpx.AsyncClient() as client:
                try:
                    response = await client.post(
                        "https://api.perplexity.ai/chat/completions",
                        headers={
                            "Content-Type": "application/json",
                            "Authorization": f"Bearer {self.api_key}"
                        },
                        json=payload,
                        timeout=60.0  # Longer timeout due to web search
                    )
                    
                    end_time = datetime.now()
                    duration = (end_time - start_time).total_seconds()
                    llm_logger.info(f"Received response in {duration:.2f} seconds (status: {response.status_code})")
                    
                except httpx.ReadTimeout:
                    error_msg = "Request to Perplexity API timed out"
                    llm_logger.error(error_msg)
                    llm_logger.info(f"======== PERPLEXITY SERVICE: ERROR ========")
                    return {"error": error_msg}
                except httpx.RequestError as e:
                    error_msg = f"Request error: {str(e)}"
                    llm_logger.error(error_msg)
                    llm_logger.info(f"======== PERPLEXITY SERVICE: ERROR ========")
                    return {"error": error_msg}
            
                if response.status_code != 200:
                    error_msg = f"Perplexity API error: {response.status_code} - {response.text}"
                    llm_logger.error(error_msg)
                    llm_logger.info(f"======== PERPLEXITY SERVICE: ERROR ========")
                    return {"error": error_msg}
                
                # Parse the response
                try:
                    data = response.json()
                    llm_logger.info(f"Successfully parsed JSON response")
                except json.JSONDecodeError as e:
                    error_msg = f"Failed to parse response JSON: {str(e)}"
                    llm_logger.error(f"{error_msg}\nResponse text: {response.text}")
                    llm_logger.info(f"======== PERPLEXITY SERVICE: ERROR ========")
                    return {"error": error_msg}
                
                # Log token usage if available
                if 'usage' in data:
                    usage = data.get('usage', {})
                    llm_logger.info(f"Prompt tokens: {usage.get('prompt_tokens', 'N/A')}")
                    llm_logger.info(f"Completion tokens: {usage.get('completion_tokens', 'N/A')}")
                    llm_logger.info(f"Total tokens: {usage.get('total_tokens', 'N/A')}")
                
                # Extract and return the response content
                if not data.get("choices"):
                    error_msg = "No choices found in Perplexity API response"
                    llm_logger.error(error_msg)
                    llm_logger.info(f"======== PERPLEXITY SERVICE: ERROR ========")
                    return {"error": error_msg}
                    
                response_message = data.get("choices", [{}])[0].get("message", {})
                if not response_message:
                    error_msg = "No response message received from Perplexity API"
                    llm_logger.error(error_msg)
                    llm_logger.info(f"======== PERPLEXITY SERVICE: ERROR ========")
                    return {"error": error_msg}
                
                content = response_message.get("content", "")
                content_preview = content[:100] + "..." if len(content) > 100 else content
                llm_logger.info(f"Response content: {content_preview}")
                llm_logger.info(f"Response length: {len(content)} characters")
                
                result = {
                    "role": "assistant",
                    "content": content,
                    "model": self.model
                }
                
                # Add web search info if available
                if web_search_info := data.get("web_search_info"):
                    result["web_search_info"] = web_search_info
                    llm_logger.info(f"Web search info included in response: {len(web_search_info.get('search_results', []))} results")
                    
                    # Log search results
                    for i, result in enumerate(web_search_info.get('search_results', [])[:3]):
                        title = result.get('title', 'Unknown Title')
                        url = result.get('url', 'Unknown URL')
                        llm_logger.info(f"Search result {i+1}: {title} - {url}")
                
                llm_logger.info(f"======== PERPLEXITY SERVICE: COMPLETE ========")
                return result
                
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            llm_logger.error(f"{error_msg}\n{traceback.format_exc()}")
            llm_logger.info(f"======== PERPLEXITY SERVICE: ERROR ========")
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
        info = {
            "provider": "perplexity",
            "model": self.model,
            "config": {
                "temperature": self.temperature,
                "top_p": self.top_p,
                "max_tokens": self.max_tokens,
                "frequency_penalty": self.frequency_penalty,
                "presence_penalty": self.presence_penalty,
                "web_search": self.web_search
            }
        }
        
        if self.web_search:
            info["config"]["web_search_context_size"] = self.web_search_context_size
            
        return info

# For testing
if __name__ == "__main__":
    import asyncio
    
    async def test_perplexity():
        # Use default model (sonar)
        service = PerplexityService()
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "What are the latest AI developments?"}
        ]
        response = await service.chat_completion(messages)
        print(f"Response: {response.get('content', '')}")
        
        # Test with web search disabled
        service_no_search = PerplexityService(web_search=False)
        response_no_search = await service_no_search.chat_completion(messages)
        print(f"Response (no web search): {response_no_search.get('content', '')}")
    
    asyncio.run(test_perplexity()) 
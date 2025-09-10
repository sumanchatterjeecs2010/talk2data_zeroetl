import os
import sys
import json
import traceback
import logging
from typing import List, Dict, Any, Union, Optional
from pathlib import Path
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

import openai
from openai import OpenAI
from config.logging_config import llm_logger
from config.config import OPENAI_API_KEY

class OpenAIService:
    """
    Service for interacting with OpenAI models like gpt-4o and o3-mini.
    This service handles API communication with the OpenAI API.
    """
    
    def __init__(self, 
                 api_key: str = None,
                 model: str = "gpt-4o",
                 system_prompt: str = "You are a helpful AI assistant.",
                 temperature: float = 0.7,
                 top_p: float = 1.0,
                 max_tokens: int = 1024,
                 frequency_penalty: float = 0.0,
                 presence_penalty: float = 0.0):
        """
        Initialize OpenAIService.
        
        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY environment variable)
            model: Model name to use (defaults to gpt-4o)
            system_prompt: System prompt to use
            temperature: Controls randomness (0.0 to 1.0)
            top_p: Controls diversity via nucleus sampling
            max_tokens: Maximum number of tokens to generate
            frequency_penalty: Penalizes frequent tokens
            presence_penalty: Penalizes tokens already in the context
        """
        # Use provided API key, env variable, or config value
        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or OPENAI_API_KEY
        
        if not self.api_key:
            raise ValueError("OpenAI API key not provided and not found in environment variables or config")
            
        self.model = model
        self.system_prompt = system_prompt
        self.temperature = temperature
        self.top_p = top_p
        self.max_tokens = max_tokens
        self.frequency_penalty = frequency_penalty
        self.presence_penalty = presence_penalty
        
        # Initialize OpenAI client
        self.client = OpenAI(api_key=self.api_key)
        
        # Special handling for o3-mini
        if model == "o3-mini":
            # o3-mini has issues with temperature=0, so we set it to a small value
            self.temperature = max(0.01, self.temperature)
        
        llm_logger.info(f"Initialized OpenAIService with model {self.model}")
    
    async def chat_completion(self, 
                             messages: List[Dict[str, Any]], 
                             stream: bool = False) -> Dict[str, Any]:
        """
        Generate a chat completion from the OpenAI API based on message history.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content' keys
            stream: Whether to stream the response
            
        Returns:
            Dictionary containing the generated response
        """
        try:
            llm_logger.info(f"======== OPENAI SERVICE: CHAT COMPLETION ========")
            llm_logger.info(f"Model: {self.model}")
            llm_logger.info(f"Input message count: {len(messages)}")
            llm_logger.info(f"Parameters: temp={self.temperature}, top_p={self.top_p}, max_tokens={self.max_tokens}, " + 
                         f"freq_penalty={self.frequency_penalty}, pres_penalty={self.presence_penalty}")
            
            # Format messages for OpenAI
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
                
                # Convert assistant to 'assistant' if needed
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
            
            llm_logger.info(f"Sending {len(formatted_messages)} messages to OpenAI API")
            
            # Create client and record start time
            client = openai.AsyncOpenAI(api_key=self.api_key)
            llm_logger.info(f"Sending request to OpenAI API for model {self.model}")
            start_time = datetime.now()
            
            # Prepare parameters based on model type
            params = {
                "model": self.model,
                "messages": formatted_messages,
                "stream": stream
            }
            
            # Add model-specific parameters
            if self.model.lower() == "o3-mini":
                # o3-mini only supports max_completion_tokens
                params["max_completion_tokens"] = self.max_tokens
                llm_logger.info(f"Using max_completion_tokens={self.max_tokens} for o3-mini model")
                llm_logger.debug(f"Parameters for o3-mini: {params}")
            else:
                # Other models support all parameters
                params.update({
                    "temperature": self.temperature,
                    "top_p": self.top_p,
                    "max_tokens": self.max_tokens,
                    "frequency_penalty": self.frequency_penalty,
                    "presence_penalty": self.presence_penalty
                })
                llm_logger.info(f"Using standard parameters for {self.model} model")
                llm_logger.debug(f"Parameters for {self.model}: {params}")
            
            response = await client.chat.completions.create(**params)
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            llm_logger.info(f"Received response in {duration:.2f} seconds")
            
            if stream:
                # Return a streaming response object
                llm_logger.info(f"Returning streaming response (not logging content)")
                llm_logger.info(f"======== OPENAI SERVICE: COMPLETE ========")
                return response
            
            # Log token usage if available
            if hasattr(response, 'usage'):
                llm_logger.info(f"Prompt tokens: {response.usage.prompt_tokens}")
                llm_logger.info(f"Completion tokens: {response.usage.completion_tokens}")
                llm_logger.info(f"Total tokens: {response.usage.total_tokens}")
            
            # Extract content from the response
            content = response.choices[0].message.content
            content_preview = content[:100] + "..." if len(content) > 100 else content
            llm_logger.info(f"Response content: {content_preview}")
            llm_logger.info(f"Response length: {len(content)} characters")
            llm_logger.info(f"======== OPENAI SERVICE: COMPLETE ========")
            
            return {
                "role": "assistant",
                "content": content,
                "model": self.model
            }
            
        except openai.RateLimitError as e:
            error_msg = f"OpenAI API rate limit exceeded: {str(e)}"
            llm_logger.error(error_msg)
            llm_logger.info(f"======== OPENAI SERVICE: ERROR ========")
            return {"error": error_msg}
        except openai.APIConnectionError as e:
            error_msg = f"Failed to connect to OpenAI API: {str(e)}"
            llm_logger.error(error_msg)
            llm_logger.info(f"======== OPENAI SERVICE: ERROR ========")
            return {"error": error_msg}
        except openai.APIError as e:
            error_msg = f"OpenAI API error: {str(e)}"
            llm_logger.error(error_msg)
            llm_logger.info(f"======== OPENAI SERVICE: ERROR ========")
            return {"error": error_msg}
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            llm_logger.error(f"{error_msg}\n{traceback.format_exc()}")
            llm_logger.info(f"======== OPENAI SERVICE: ERROR ========")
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
            "provider": "openai",
            "model": self.model,
            "config": {
                "temperature": self.temperature,
                "top_p": self.top_p,
                "max_tokens": self.max_tokens,
                "frequency_penalty": self.frequency_penalty,
                "presence_penalty": self.presence_penalty
            }
        }

# For testing
if __name__ == "__main__":
    import asyncio
    
    async def test_openai():
        service = OpenAIService()
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "What is GPT-4o?"}
        ]
        response = await service.chat_completion(messages)
        print(f"Response: {response.get('content', '')}")
        
        # Test with context
        context = "GPT-4o is OpenAI's latest multimodal model, released in May 2024."
        query = "When was GPT-4o released?"
        response = await service.generate_with_context(query, context)
        print(f"Response with context: {response.get('content', '')}")
    
    asyncio.run(test_openai()) 
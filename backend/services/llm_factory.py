import os
import sys
import logging
from typing import Dict, Any, Optional, Union
from pathlib import Path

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

from .ollama_service import OllamaService
from .openai_service import OpenAIService
from .perplexity_service import PerplexityService
from config.logging_config import llm_logger
from config.config import OPENAI_API_KEY, PERPLEXITY_API_KEY

class LLMFactory:
    """
    Factory class for creating LLM service instances based on provider type
    """
    
    @staticmethod
    def create_service(
        provider: str = None,
        model: str = None, 
        api_key: str = None,
        system_prompt: str = "You are a helpful AI assistant.",
        **kwargs
    ) -> Union[OllamaService, OpenAIService, PerplexityService]:
        """
        Create and return an appropriate LLM service based on provider and model.
        
        Args:
            provider: The provider name ('ollama', 'openai', or 'perplexity')
            model: The model name to use
            api_key: API key (if required)
            system_prompt: Default system prompt to use
            **kwargs: Additional arguments to pass to the service
            
        Returns:
            An instance of the appropriate LLM service
            
        Raises:
            ValueError: If provider is unsupported or configuration is invalid
        """
        # Determine provider from environment if not specified
        if not provider:
            provider = os.getenv("LLM_PROVIDER", "ollama").lower()
        else:
            provider = provider.lower()
            
        # Log configuration attempt
        llm_logger.info(f"Creating LLM service for provider: {provider}, model: {model}")
        
        # Create appropriate service based on provider
        if provider == "ollama":
            # Set default model for Ollama if not specified
            if not model:
                model = os.getenv("OLLAMA_MODEL", "gemma3:4b")
                
            # Create Ollama service
            service = OllamaService(
                base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
                model=model,
                system_prompt=system_prompt,
                **kwargs
            )
            
        elif provider == "openai":
            # Set default model for OpenAI if not specified
            if not model:
                model = os.getenv("OPENAI_MODEL", "gpt-4o")
                
            # Get API key from params, environment, or config
            api_key = api_key or os.getenv("OPENAI_API_KEY") or OPENAI_API_KEY
            if not api_key:
                raise ValueError("OpenAI API key must be provided either in parameters, environment variables, or config")
                
            # Create OpenAI service
            service = OpenAIService(
                api_key=api_key,
                model=model,
                system_prompt=system_prompt,
                **kwargs
            )
            
        elif provider == "perplexity":
            # Set default model for Perplexity if not specified
            if not model:
                model = os.getenv("PERPLEXITY_MODEL", "sonar")
                
            # Get API key from params, environment, or config
            api_key = api_key or os.getenv("PERPLEXITY_API_KEY") or PERPLEXITY_API_KEY
            if not api_key:
                raise ValueError("Perplexity API key must be provided either in parameters, environment variables, or config")
                
            # Create Perplexity service
            service = PerplexityService(
                api_key=api_key,
                model=model,
                system_prompt=system_prompt,
                **kwargs
            )
            
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")
            
        llm_logger.info(f"Successfully created {provider} service with model {model}")
        return service
        
    @staticmethod
    def get_available_providers() -> Dict[str, Dict[str, Any]]:
        """
        Get information about available LLM providers and their default configuration
        
        Returns:
            Dictionary with provider information
        """
        return {
            "ollama": {
                "default_model": os.getenv("OLLAMA_MODEL", "gemma3:4b"),
                "requires_api_key": False,
                "supports_streaming": True,
                "supports_context": True,
                "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
            },
            "openai": {
                "default_model": os.getenv("OPENAI_MODEL", "gpt-4o"),
                "requires_api_key": True,
                "supports_streaming": True,
                "supports_context": True,
                "has_api_key": bool(os.getenv("OPENAI_API_KEY"))
            },
            "perplexity": {
                "default_model": os.getenv("PERPLEXITY_MODEL", "sonar"),
                "requires_api_key": True,
                "supports_streaming": False,
                "supports_context": True,
                "supports_web_search": True,
                "has_api_key": bool(os.getenv("PERPLEXITY_API_KEY"))
            }
        }

# For testing
if __name__ == "__main__":
    # Example of creating different services
    try:
        # Create Ollama service
        ollama_service = LLMFactory.create_service(provider="ollama")
        print(f"Created Ollama service with model: {ollama_service.model}")
        
        # Try to create OpenAI service (requires API key)
        if os.getenv("OPENAI_API_KEY"):
            openai_service = LLMFactory.create_service(provider="openai")
            print(f"Created OpenAI service with model: {openai_service.model}")
            
        # Try to create Perplexity service (requires API key)
        if os.getenv("PERPLEXITY_API_KEY"):
            perplexity_service = LLMFactory.create_service(provider="perplexity")
            print(f"Created Perplexity service with model: {perplexity_service.model}")
            
        # Print available providers
        providers = LLMFactory.get_available_providers()
        print("\nAvailable providers:")
        for provider, config in providers.items():
            available = (not config.get("requires_api_key")) or config.get("has_api_key", False)
            status = "✅ Ready" if available else "❌ Missing API key"
            print(f"- {provider}: {config.get('default_model')} ({status})")
            
    except Exception as e:
        print(f"Error during testing: {e}") 
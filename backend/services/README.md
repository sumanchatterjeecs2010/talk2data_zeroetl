# LLM Services

This directory contains service classes for interacting with different LLM providers:

- `OllamaService`: For locally hosted Ollama models like `gemma3:12b`
- `OpenAIService`: For OpenAI API models like `gpt-4o`
- `PerplexityService`: For Perplexity models like `sonar-small-chat` with web search capabilities
- `LLMFactory`: Factory class to create appropriate service instances

## Usage

### Using the Factory (Recommended)

The easiest way to work with different LLM providers is to use the `LLMFactory`:

```python
from services import LLMFactory

# Create a service based on provider name
ollama_service = LLMFactory.create_service(provider="ollama", model="gemma3:12b")
openai_service = LLMFactory.create_service(
    provider="openai", 
    model="gpt-4o",
    api_key="your-api-key"  # Optional, will use environment variable if not provided
)
perplexity_service = LLMFactory.create_service(
    provider="perplexity", 
    model="sonar-small-chat",
    web_search=True
)

# Get response from any service using the same interface
response = await ollama_service.generate_with_context("Tell me about Python")
print(response.get("content"))
```

### Using Services Directly

You can also instantiate services directly:

```python
from services import OllamaService, OpenAIService, PerplexityService

# Create specific service instances
ollama = OllamaService(model="gemma3:12b")
openai = OpenAIService(model="gpt-4o", api_key="your-api-key")
perplexity = PerplexityService(model="sonar-small-chat", web_search=True)

# Generate chat completions
messages = [
    {"role": "system", "content": "You are a helpful AI assistant."},
    {"role": "user", "content": "What is Python?"}
]

response = await ollama.chat_completion(messages)
print(response.get("content"))
```

## Configuration

Services can be configured through environment variables or direct parameters:

### Ollama
- `OLLAMA_BASE_URL`: URL of the Ollama server (default: "http://localhost:11434")
- `OLLAMA_MODEL`: Default model to use (default: "gemma3:12b")

### OpenAI
- `OPENAI_API_KEY`: Your OpenAI API key
- `OPENAI_MODEL`: Default model to use (default: "gpt-4o")

### Perplexity
- `PERPLEXITY_API_KEY`: Your Perplexity API key
- `PERPLEXITY_MODEL`: Default model to use (default: "sonar-small-chat")

## Running Tests

Each service file includes a test section that can be run directly:

```bash
# Make sure you're in the backend directory first
cd backend

# Then run the service files
python services/ollama_service.py
python services/openai_service.py
python services/perplexity_service.py
python services/llm_factory.py
```

## Common Interface

All service classes implement the same core methods:

- `chat_completion(messages, stream=False)`: Generate completions from messages
- `generate_with_context(query, context="")`: Generate response with optional context
- `get_model_info()`: Get information about the current model configuration 
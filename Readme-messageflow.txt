# Talk2Data Message Flow Architecture

## Complete Request Flow
```
User Input → MainPanel → API Service → Backend → LLM Service → Backend → API Service → MainPanel → ConversationMessage
```

## Detailed Component Flow

### 1. User Interaction
```
User types message → MainPanel (InputContainer) → handleSend()
```

### 2. Frontend Processing
```
MainPanel → API Service (api.js) → HTTP request with requestId
```

### 3. Backend Processing
```
FastAPI Backend → Document Processor → RAG System → LLM Service (Ollama/OpenAI/Perplexity)
```

### 4. Response Generation
```
LLM Service → Backend → Response formatting → API Service → MainPanel
```

### 5. UI Rendering
```
MainPanel → ConversationMessage → Content rendering (Markdown, Charts, Tables, etc.)
```

## Telemetry Integration
```
Request ID Generation → Frontend → Backend → Jaeger Dashboard
```

## Key Components

### Frontend Components
- **MainPanel**: Main chat interface
- **InputContainer**: Message input area
- **MessagesContainer**: Scrollable message area
- **ConversationMessage**: Individual message rendering
- **API Service**: HTTP client for backend communication

### Backend Components
- **FastAPI Server**: Main backend API
- **Document Processor**: Handles file uploads and processing
- **RAG System**: Retrieval-Augmented Generation
- **LLM Factory**: Manages different LLM providers
- **Vector Store**: FAISS for document embeddings

### LLM Services
- **Ollama**: Local LLM (default: gemma3:4b)
- **OpenAI**: Cloud LLM service
- **Perplexity**: Alternative cloud LLM

## Error Handling Flow
```
Error → Backend Logging → Frontend Error Display → User Notification
```

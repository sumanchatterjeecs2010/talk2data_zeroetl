# Talk2Data: Technical Implementation Guide
## For Development & IT Teams

---

## 🏗️ **System Architecture Overview**

### **Core Components**
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend       │    │   Data Layer    │
│   (React)       │◄──►│   (FastAPI)     │◄──►│   (DuckDB)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   AI Services   │
                       │   (LLM + Neo4j) │
                       └─────────────────┘
```

### **Technology Stack**
- **Frontend**: React 18, Material-UI, Chart.js
- **Backend**: FastAPI, Python 3.12
- **Database**: DuckDB (analytical), Neo4j (knowledge graph)
- **AI/ML**: OpenAI GPT-4o, Sentence Transformers, FAISS
- **Infrastructure**: Docker, OpenTelemetry, Uvicorn

---

## 🔧 **Installation & Setup**

### **Prerequisites**
```bash
# Python 3.12
# Node.js 18+
# Docker (for Neo4j)
# Git
```

### **Backend Setup**
```bash
# Clone repository
git clone [repository-url]
cd talk2data_working

# Create virtual environment
python -m venv t2d-venv-3.12
source t2d-venv-3.12/bin/activate  # Linux/Mac
# or
t2d-venv-3.12\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt

# Start Neo4j (Docker)
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/Jamb05ee@321s \
  -e NEO4J_PLUGINS=["apoc"] \
  neo4j:latest

# Start backend
cd backend
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### **Frontend Setup**
```bash
cd frontend
npm install
npm run dev
```

---

## 📊 **Data Integration**

### **DuckDB Configuration**
```python
# backend/services/duckdb_service.py
class DuckDBService:
    def __init__(self):
        self.conn = duckdb.connect('zeroetl.duckdb')
        self.setup_views()
    
    def setup_views(self):
        # Create views for CSV files
        self.conn.execute("""
            CREATE VIEW demo.medtronics_sales AS 
            SELECT * FROM read_csv('demo_data/medtronics_sales.csv')
        """)
```

### **Neo4j Knowledge Graph Setup**
```python
# backend/services/neo4j_service.py
class Neo4jService:
    def create_medtronics_knowledge_graph(self, catalog):
        # Create entities from database schema
        # Create relationships between entities
        # Index for fast queries
```

### **RAG Document Processing**
```python
# backend/preprocess.py
def preprocess_documents():
    # Process PDFs, Word docs, etc.
    # Create embeddings
    # Build FAISS index
```

---

## 🎯 **API Endpoints**

### **Core Endpoints**
```python
# Enhanced Chat (Main Interface)
POST /api/enhanced-chat
{
    "messages": [{"role": "user", "content": "query"}],
    "user_id": "string",
    "use_context": true,
    "use_kg": true,
    "provider": "openai",
    "model": "gpt-4o"
}

# Health Check
GET /health

# Knowledge Graph Refresh
POST /api/refresh-knowledge-graph

# File Upload
POST /api/upload
```

### **Response Format**
```json
{
    "status": "success",
    "request_id": "uuid",
    "response": {
        "role": "assistant",
        "content": "response text",
        "model": "gpt-4o",
        "sources": ["document1.pdf", "document2.pdf"],
        "table_names": ["vw_sales_devices"],
        "attachments": [
            {
                "type": "table",
                "data": {
                    "columns": ["product", "revenue"],
                    "rows": [["Pacemaker X1", 20800000]]
                }
            }
        ]
    }
}
```

---

## 🧠 **AI Integration**

### **Intent Classification**
```python
# backend/services/intent_classifier.py
def classify_intent(query: str, use_kg: bool = False) -> str:
    # Heuristic classification
    # Neo4j enhancement (optional)
    # Returns: "duckdb", "rag", or "hybrid"
```

### **SQL Generation**
```python
# backend/services/sql_generator.py
class SchemaAwareSQLGenerator:
    async def generate_sql(self, question: str, catalog: Dict, use_neo4j: bool = True):
        # Get Neo4j table suggestions
        # Build enhanced prompt
        # Generate SQL with LLM
        # Return clean SQL query
```

### **Document Retrieval**
```python
# backend/retrieval.py
class DocumentRetriever:
    def retrieve_documents(self, query: str, use_neo4j: bool = True):
        # Enhance query with Neo4j entities
        # Vector search with FAISS
        # Rerank with cross-encoder
        # Return relevant documents
```

---

## 🔒 **Security & Configuration**

### **Environment Variables**
```bash
# .env file
OPENAI_API_KEY=your_openai_key
NEO4J_URI=neo4j://127.0.0.1:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=Jamb05ee@321s
NEO4J_DB=zeroetl
```

### **Security Features**
- **API Authentication**: JWT tokens
- **Data Encryption**: TLS 1.3
- **Access Control**: Role-based permissions
- **Audit Logging**: Complete query tracking

---

## 📈 **Monitoring & Observability**

### **OpenTelemetry Integration**
```python
# backend/config/telemetry.py
def setup_telemetry():
    # Distributed tracing
    # Performance metrics
    # Error tracking
```

### **Logging Configuration**
```python
# backend/config/logging_config.py
def setup_logging():
    # Structured logging
    # Request/response tracking
    # Error monitoring
```

---

## 🚀 **Deployment**

### **Docker Deployment**
```dockerfile
# Dockerfile
FROM python:3.12-slim
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### **Production Configuration**
```yaml
# docker-compose.yml
version: '3.8'
services:
  backend:
    build: .
    ports:
      - "8000:8000"
    environment:
      - NEO4J_URI=neo4j://neo4j:7687
    depends_on:
      - neo4j
  
  neo4j:
    image: neo4j:latest
    ports:
      - "7474:7474"
      - "7687:7687"
    environment:
      - NEO4J_AUTH=neo4j/password
```

---

## 🔧 **Customization**

### **Adding New Data Sources**
```python
# 1. Add CSV files to demo_data/
# 2. Update DuckDBService.setup_views()
# 3. Refresh Neo4j knowledge graph
# 4. Test with natural language queries
```

### **Custom Business Rules**
```python
# backend/services/business_rules.py
class BusinessRuleEngine:
    def apply_rules(self, query: str, context: Dict) -> Dict:
        # Custom business logic
        # Data validation
        # Access control
```

### **Custom LLM Prompts**
```python
# backend/services/prompt_templates.py
class PromptTemplates:
    def get_sql_prompt(self, schema: str, suggestions: List) -> str:
        # Custom prompt engineering
        # Domain-specific instructions
```

---

## 🧪 **Testing**

### **Unit Tests**
```bash
# Run tests
pytest tests/

# Coverage report
pytest --cov=backend tests/
```

### **Integration Tests**
```bash
# Test API endpoints
pytest tests/integration/

# Test AI components
pytest tests/ai/
```

### **Performance Tests**
```bash
# Load testing
locust -f tests/performance/locustfile.py
```

---

## 📊 **Performance Optimization**

### **Caching Strategy**
```python
# Redis caching for frequent queries
# Neo4j query result caching
# LLM response caching
```

### **Database Optimization**
```python
# DuckDB query optimization
# Neo4j index optimization
# FAISS index tuning
```

### **LLM Optimization**
```python
# Prompt optimization
# Response streaming
# Batch processing
```

---

## 🔄 **Maintenance**

### **Regular Tasks**
- **Knowledge Graph Updates**: Weekly refresh
- **Document Index Updates**: On document changes
- **Performance Monitoring**: Daily checks
- **Security Updates**: Monthly reviews

### **Backup Strategy**
```bash
# Database backups
pg_dump neo4j > backup.sql

# Document backups
rsync -av docs4rag/ backup/docs4rag/

# Configuration backups
cp -r config/ backup/config/
```

---

## 🆘 **Troubleshooting**

### **Common Issues**

#### **Neo4j Connection Issues**
```bash
# Check Neo4j status
docker ps | grep neo4j

# Check logs
docker logs neo4j

# Restart if needed
docker restart neo4j
```

#### **LLM API Issues**
```python
# Check API key
echo $OPENAI_API_KEY

# Test connection
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
     https://api.openai.com/v1/models
```

#### **DuckDB Issues**
```python
# Check database file
ls -la zeroetl.duckdb

# Test connection
python -c "import duckdb; print(duckdb.connect('zeroetl.duckdb').execute('SELECT 1').fetchone())"
```

---

## 📞 **Support & Resources**

### **Documentation**
- **API Docs**: http://localhost:8000/docs
- **Code Documentation**: Inline comments
- **Architecture Diagrams**: /docs/architecture/

### **Community**
- **GitHub Issues**: Report bugs and feature requests
- **Slack Channel**: Internal team communication
- **Knowledge Base**: Internal wiki

### **Training**
- **Developer Onboarding**: 2-day training program
- **API Usage**: 1-day workshop
- **Advanced Features**: 3-day deep dive

---

*Talk2Data Technical Implementation Guide - Version 1.0*

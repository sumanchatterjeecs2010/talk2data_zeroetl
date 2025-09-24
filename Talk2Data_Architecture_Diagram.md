# Talk2Data ZeroETL - Visual Architecture Diagrams

## System Overview Diagram

```mermaid
graph TB
    subgraph "User Layer"
        U[Business Users]
        A[Analysts]
        M[Managers]
    end
    
    subgraph "Frontend Layer"
        UI[React Frontend]
        CHAT[Chat Interface]
        UPLOAD[File Upload]
        VIZ[Visualizations]
    end
    
    subgraph "API Gateway"
        API[FastAPI Backend]
        AUTH[Authentication]
        ROUTE[Request Routing]
    end
    
    subgraph "Processing Layer"
        INTENT[Intent Classifier]
        RAG[RAG Engine]
        ZEROETL[ZeroETL Pipeline]
        LLM[LLM Factory]
    end
    
    subgraph "Data Layer"
        DUCKDB[(DuckDB)]
        NEO4J[(Neo4j)]
        VECTOR[(Vector Store)]
        FILES[File Storage]
    end
    
    subgraph "External Services"
        OLLAMA[Ollama Local]
        OPENAI[OpenAI Cloud]
        PERPLEXITY[Perplexity AI]
    end
    
    U --> UI
    A --> UI
    M --> UI
    
    UI --> CHAT
    UI --> UPLOAD
    UI --> VIZ
    
    CHAT --> API
    UPLOAD --> API
    VIZ --> API
    
    API --> AUTH
    API --> ROUTE
    
    ROUTE --> INTENT
    ROUTE --> RAG
    ROUTE --> ZEROETL
    
    INTENT --> LLM
    RAG --> LLM
    ZEROETL --> LLM
    
    LLM --> OLLAMA
    LLM --> OPENAI
    LLM --> PERPLEXITY
    
    RAG --> VECTOR
    RAG --> FILES
    
    ZEROETL --> DUCKDB
    ZEROETL --> NEO4J
    
    INTENT --> DUCKDB
    INTENT --> NEO4J
```

## ZeroETL Pipeline Flow

```mermaid
graph LR
    subgraph "ZeroETL Processing Pipeline"
        A[CSV Upload] --> B[Structure Analysis]
        B --> C[Entity Extraction]
        C --> D[View Creation]
        D --> E[Knowledge Graph Update]
    end
    
    subgraph "Data Schemas"
        F[Demo Schema<br/>Raw Data]
        G[Federation Schema<br/>Cross-Source Joins]
        H[Analytics Schema<br/>Aggregated Metrics]
        I[Semantic Schema<br/>Business KPIs]
    end
    
    subgraph "Knowledge Graph"
        J[Neo4j Entities]
        K[Business Relationships]
        L[Context Awareness]
    end
    
    B --> F
    C --> G
    D --> H
    D --> I
    E --> J
    E --> K
    E --> L
```

## Data Flow Architecture

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant B as Backend
    participant I as Intent Classifier
    participant R as RAG Engine
    participant D as DuckDB
    participant N as Neo4j
    participant L as LLM Service
    
    U->>F: Natural Language Query
    F->>B: HTTP Request
    B->>I: Classify Intent
    I->>N: Get Context
    N-->>I: Business Context
    
    alt DuckDB Query
        I->>D: Generate SQL
        D-->>I: Query Results
        I->>L: Format Response
    else RAG Query
        I->>R: Document Search
        R-->>I: Relevant Documents
        I->>L: Generate Response
    else Hybrid Query
        I->>D: Data Query
        I->>R: Document Search
        D-->>I: Data Results
        R-->>I: Document Context
        I->>L: Combined Response
    end
    
    L-->>I: AI Response
    I-->>B: Formatted Response
    B-->>F: JSON Response
    F-->>U: Rich UI Display
```

## Technology Stack Architecture

```mermaid
graph TB
    subgraph "Frontend Stack"
        REACT[React 18]
        VITE[Vite]
        MUI[Material-UI]
        CHART[Chart.js]
        MERMAID[Mermaid]
    end
    
    subgraph "Backend Stack"
        FASTAPI[FastAPI]
        PYTHON[Python 3.12]
        UVICORN[Uvicorn]
        PYDANTIC[Pydantic]
    end
    
    subgraph "AI/ML Stack"
        OLLAMA[Ollama]
        OPENAI[OpenAI GPT-4o]
        PERPLEXITY[Perplexity]
        TRANSFORMERS[Sentence Transformers]
        FAISS[FAISS Vector Store]
    end
    
    subgraph "Data Stack"
        DUCKDB[DuckDB]
        NEO4J[Neo4j]
        PANDAS[Pandas]
        SQLITE[SQLite]
    end
    
    subgraph "Infrastructure"
        DOCKER[Docker]
        K8S[Kubernetes]
        NGINX[Nginx]
        TELEMETRY[OpenTelemetry]
    end
    
    REACT --> FASTAPI
    VITE --> PYTHON
    MUI --> UVICORN
    CHART --> PYDANTIC
    
    FASTAPI --> OLLAMA
    PYTHON --> OPENAI
    UVICORN --> PERPLEXITY
    PYDANTIC --> TRANSFORMERS
    
    OLLAMA --> DUCKDB
    OPENAI --> NEO4J
    PERPLEXITY --> PANDAS
    TRANSFORMERS --> SQLITE
    
    DUCKDB --> DOCKER
    NEO4J --> K8S
    PANDAS --> NGINX
    SQLITE --> TELEMETRY
```

## Security & Governance Architecture

```mermaid
graph TB
    subgraph "Security Layer"
        AUTH[Authentication]
        AUTHZ[Authorization]
        ENCRYPT[Encryption]
        AUDIT[Audit Logging]
    end
    
    subgraph "Data Governance"
        PRIVACY[Data Privacy]
        COMPLIANCE[Compliance]
        RETENTION[Data Retention]
        ACCESS[Access Controls]
    end
    
    subgraph "Enterprise Integration"
        SSO[Single Sign-On]
        LDAP[LDAP/AD]
        API_SEC[API Security]
        WEBHOOK[Webhooks]
    end
    
    subgraph "Monitoring"
        TRACING[Distributed Tracing]
        METRICS[Performance Metrics]
        LOGS[Centralized Logging]
        ALERTS[Alerting]
    end
    
    AUTH --> PRIVACY
    AUTHZ --> COMPLIANCE
    ENCRYPT --> RETENTION
    AUDIT --> ACCESS
    
    PRIVACY --> SSO
    COMPLIANCE --> LDAP
    RETENTION --> API_SEC
    ACCESS --> WEBHOOK
    
    SSO --> TRACING
    LDAP --> METRICS
    API_SEC --> LOGS
    WEBHOOK --> ALERTS
```

## Deployment Architecture

```mermaid
graph TB
    subgraph "Production Environment"
        subgraph "Load Balancer"
            LB[Nginx Load Balancer]
        end
        
        subgraph "Frontend Tier"
            FE1[Frontend Pod 1]
            FE2[Frontend Pod 2]
            FE3[Frontend Pod N]
        end
        
        subgraph "Backend Tier"
            BE1[Backend Pod 1]
            BE2[Backend Pod 2]
            BE3[Backend Pod N]
        end
        
        subgraph "Data Tier"
            DB1[DuckDB Primary]
            DB2[DuckDB Replica]
            NEO[Neo4j Cluster]
            VEC[Vector Store]
        end
        
        subgraph "External Services"
            LLM1[Ollama Service]
            LLM2[OpenAI API]
            LLM3[Perplexity API]
        end
        
        subgraph "Monitoring"
            JAEGER[Jaeger Tracing]
            PROM[Prometheus Metrics]
            GRAF[Grafana Dashboard]
        end
    end
    
    LB --> FE1
    LB --> FE2
    LB --> FE3
    
    FE1 --> BE1
    FE2 --> BE2
    FE3 --> BE3
    
    BE1 --> DB1
    BE2 --> DB2
    BE3 --> NEO
    
    BE1 --> VEC
    BE2 --> LLM1
    BE3 --> LLM2
    
    BE1 --> LLM3
    BE2 --> JAEGER
    BE3 --> PROM
    
    JAEGER --> GRAF
    PROM --> GRAF
```

## Business Value Flow

```mermaid
graph LR
    subgraph "Input Sources"
        CSV[CSV Files]
        DOCS[Documents]
        QUERIES[Natural Language]
    end
    
    subgraph "Processing"
        ZEROETL[ZeroETL Pipeline]
        RAG[RAG Processing]
        AI[AI Analysis]
    end
    
    subgraph "Outputs"
        INSIGHTS[Business Insights]
        CHARTS[Visualizations]
        REPORTS[Automated Reports]
        KPIS[Real-time KPIs]
    end
    
    subgraph "Business Value"
        DECISIONS[Faster Decisions]
        EFFICIENCY[Operational Efficiency]
        INNOVATION[Data Innovation]
        COMPETITIVE[Competitive Advantage]
    end
    
    CSV --> ZEROETL
    DOCS --> RAG
    QUERIES --> AI
    
    ZEROETL --> INSIGHTS
    RAG --> CHARTS
    AI --> REPORTS
    
    INSIGHTS --> DECISIONS
    CHARTS --> EFFICIENCY
    REPORTS --> INNOVATION
    KPIS --> COMPETITIVE
```

---

*These diagrams provide visual representations of the Talk2Data ZeroETL architecture that can be used in presentations, documentation, and technical discussions with enterprise stakeholders.*


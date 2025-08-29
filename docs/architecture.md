# Zitouna Bank AI Compliance Assistant - Architecture Overview

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Zitouna Bank AI Assistant                    │
├─────────────────────────────────────────────────────────────────┤
│                        Frontend Layer                           │
├─────────────────────────────────┬───────────────────────────────┤
│            RAG Chat             │        Deep Analysis          │
│     (Threading + Progress)      │    (Reasoning Transparency)   │
├─────────────────────────────────┴───────────────────────────────┤
│                     Business Logic Layer                        │
├─────────────────┬──────────────────────┬────────────────────────┤
│  Integrated     │    Multi-Layered     │     Configuration      │
│  Conversation   │    Doc Routing       │    + Performance       │
├─────────────────┴──────────────────────┴────────────────────────┤
│                          Data Layer                             │
├─────────────────┬──────────────────────┬────────────────────────┤
│  ChromaDB       │     Advanced Doc     │      Ollama            │
│  (Cached)       │     Processing       │   (Local Models)       │
└─────────────────┴──────────────────────┴────────────────────────┘
```

## 📁 Component Overview

### **RAG Chat System (`chat_rag/`)**
- **Purpose**: Conversational banking compliance assistance
- **Key Files**: `chat_ui.py`, `rag_query.py`
- **Models**: DeepSeek-R1 (primary), Llama 3.2:3b (integrated conversation)
- **Features**: Threading architecture, progress indicators, French banking terminology

### **Deep Analysis System (`deep_analysis/`)**
- **Purpose**: Comprehensive document analysis with reasoning transparency
- **Key Files**: `deep_analyzer.py`, `document_analyzer.py`, `document_loader.py`
- **Models**: DeepSeek-R1 with think-tag reasoning extraction
- **Features**: Multi-layered routing, intelligent page filtering, structured output

### **Document Processing (`document_processing/`)**
- **Purpose**: Advanced document ingestion and preprocessing
- **Key Files**: `load_docs.py`
- **Features**: Multi-method table extraction, banking-specific chunking, context preservation

### **Core Infrastructure (`core/`)**
- **Purpose**: Configuration management and optimized components
- **Key Files**: `config.py`, `embedding.py`
- **Features**: Centralized configuration, cached embedding functions, performance optimization

### **System Utilities (`utils/`)**
- **Purpose**: Monitoring, testing, and system management
- **Key Files**: `benchmark.py`, `warmup.py`
- **Features**: Health checks, performance testing, system initialization

## 🔄 Data Flow

### **RAG Chat Flow**
```
User Query → Integrated Context Analysis (Llama 3.2) → Vector Search (ChromaDB) → 
Context Building → DeepSeek-R1 Processing → Response + Sources + Threading UI
```

### **Deep Analysis Flow**
```
Analysis Request → Multi-Layered Routing (LLM→Keyword→Fallback) → 
Document Selection → Advanced Loading → Think-Tag Reasoning → 
Structured Results → Export Options
```

## 🛠️ Technology Stack

| Component | Technology | Purpose | Integration |
|-----------|------------|---------|-------------|
| **Frontend** | Streamlit | Professional banking UI | Threading-based responsiveness |
| **Primary LLM** | DeepSeek-R1 | Reasoning & analysis | Think-tag extraction |
| **Conversation AI** | Llama 3.2:3b | Context understanding | Integrated within RAG |
| **Embeddings** | Nomic Embed Text | Vector representations | French banking optimization |
| **Vector DB** | ChromaDB | Document retrieval | Performance caching |
| **Doc Processing** | PyMuPDF | Advanced PDF extraction | Multi-method table detection |
| **Model Server** | Ollama | Local LLM hosting | Complete data sovereignty |
| **Backend** | Python 3.8+ | Modular architecture | Enterprise scalability |

## ⚙️ Configuration Management

### **Model Configuration**
```python
# src/core/config.py
class Config:
    LLM_MODEL = "deepseek-r1"           # Primary reasoning model
    CONVERSATION_MODEL = "llama3.2:3b"  # Integrated conversation AI
    EMBEDDING_MODEL = "nomic-embed-text" # French banking embeddings
    
    # Performance optimization
    OLLAMA_NUM_CTX = 32768              # Large context for banking docs
    VECTOR_SEARCH_K = 3                 # Balanced retrieval
    CHUNK_SIZE = 1000                   # Optimized chunking
    CHUNK_OVERLAP = 200                 # Context preservation
```

### **Banking-Specific Settings**
```python
# French banking terminology
BANKING_KEYWORDS = ["KYC", "AML", "PEP", "due diligence", "conformité"]

# Performance optimization
CACHING_ENABLED = True
THREADING_ENABLED = True
PROGRESS_INDICATORS = True
```

## 🏛️ Banking Compliance Features

### **Data Sovereignty**
- **Local Processing**: 100% on-premises, no external API calls
- **Secure Storage**: Banking-grade document and vector storage
- **Audit Trail**: Comprehensive logging for regulatory compliance

### **Regulatory Transparency**
- **Think-Tag Reasoning**: Auditable AI decision processes
- **Source Attribution**: Complete document citations
- **Professional Reports**: Banking-standard documentation

## 📊 Performance Characteristics

| Metric | RAG Chat | Deep Analysis | Optimization |
|--------|----------|---------------|--------------|
| **Response Time** | 20-50 seconds | 2-5 minutes | Caching + Threading |
| **Context Size** | 8K-32K tokens | 32K+ tokens | Intelligent management |
| **Accuracy** | High (with sources) | Very High (with reasoning) | Banking terminology |
| **Concurrency** | Multi-user | Sequential | Resource management |
| **Memory Usage** | Optimized | Efficient | Smart caching |

## 🚀 Deployment Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Streamlit     │    │     Ollama      │    │    ChromaDB     │
│   Frontend      │◄──►│   Model Server  │    │  Vector Store   │
│   Port: 8501    │    │   Port: 11434   │    │   (Embedded)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │   File System   │
                    │   Documents +   │
                    │   Configuration │
                    └─────────────────┘
```

## 🔒 Security & Compliance Architecture

### **Network Isolation**
- Internal banking network deployment
- No external connectivity required

### **Data Protection**
- Encrypted document storage
- Secure model storage
- Audit logging enabled
- Access control integration

### **Regulatory Compliance**
- Banking regulation alignment
- French regulatory compliance
- Comprehensive audit trails

## 🎯 Enterprise Features

### **Scalability**
- Modular architecture for easy expansion
- Configuration-driven document management
- Performance optimization for large deployments

### **Monitoring**
- Health check systems
- Performance benchmarking
- Resource utilization tracking
- Error reporting and recovery

### **Maintenance**
- Automated system warmup
- Backup and recovery procedures
- Version control and updates
- Professional documentation
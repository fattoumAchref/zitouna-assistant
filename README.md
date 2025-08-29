# 🏛️ Zitouna Bank - AI Compliance Assistant

A sophisticated AI-powered compliance assistant designed for banking environments, featuring advanced RAG capabilities, deep document analysis with reasoning transparency, and professional banking interface.

## 🌟 Overview

This enterprise-grade AI compliance assistant empowers Zitouna Bank staff to navigate complex banking regulations, policies, and procedures with unprecedented efficiency. Built with a privacy-first architecture, all processing happens locally ensuring complete data sovereignty and regulatory compliance.

### 🎯 Key Features

- **🔒 Complete Data Sovereignty**: 100% local processing - no sensitive data leaves your infrastructure
- **💬 Conversational Intelligence**: Context-aware RAG chat with French banking terminology optimization
- **🔍 Deep Analysis with Reasoning**: Comprehensive document analysis featuring AI reasoning transparency
- **🏛️ Multi-Layered Document Routing**: Intelligent LLM → keyword → fallback routing system
- **🧵 Threading Architecture**: Professional non-blocking UI with detailed progress indicators
- **📊 Advanced Document Processing**: Multi-method table extraction with context preservation
- **🎨 Professional Banking Interface**: Zitouna Bank themed UI with banking aesthetics
- **📈 Enterprise Performance**: Comprehensive caching, monitoring, and optimization
- **🔧 Production Ready**: Health checks, benchmarking, and deployment documentation

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Zitouna Bank AI Assistant                    │
├─────────────────────────────────────────────────────────────────┤
│                        Frontend Layer                           │
├─────────────────────────────────┬───────────────────────────────┤
│               Chat RAG          │        Deep Analysis          │
│     (Integrated Conversation)   │    (Reasoning Transparency)   │
├─────────────────────────────────┴───────────────────────────────┤
│                     Business Logic Layer                        │
├─────────────────┬──────────────────────┬────────────────────────┤
│    RAG Engine   │    Multi-Layered     │     Configuration      │
│  (Threading)    │    Doc Routing       │      Management        │
├─────────────────┴──────────────────────┴────────────────────────┤
│                          Data Layer                             │
├─────────────────┬──────────────────────┬────────────────────────┤
│  ChromaDB       │     Document         │      Ollama            │
│ (Optimized)     │     Processing       │   (Local Models)       │
└─────────────────┴──────────────────────┴────────────────────────┘
```

## 🛠️ Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Frontend** | Streamlit 1.28+ | Professional banking interface |
| **Primary LLM** | DeepSeek-R1 | Advanced reasoning and analysis |
| **Conversation AI** | Llama 3.2:3b | Integrated context understanding |
| **Vector Database** | ChromaDB | Optimized document retrieval |
| **Document Processing** | PyMuPDF | Advanced PDF and table extraction |
| **Embeddings** | Nomic Embed Text | French banking terminology support |
| **Model Server** | Ollama | Local LLM hosting and management |
| **Backend** | Python 3.8+ | Modular application architecture |

## 📋 Prerequisites

### System Requirements
- **Operating System**: Windows 10/11, Linux, or macOS
- **Python**: 3.8 - 3.11 (3.9+ recommended)
- **Memory**: 16GB RAM minimum, 32GB recommended
- **Storage**: 15GB free space (models + documents + cache)
- **CPU**: 4+ cores (8+ recommended for optimal performance)
- **GPU**: Optional (NVIDIA for acceleration)

### Required Software
- **[Ollama](https://ollama.com/)** - Local LLM server
- **Git** - Version control
- **Python pip** - Package management

## 🚀 Installation & Setup

### 1. Clone Repository
```bash
git clone [your-repository-url]
cd RAG_Ollama_Deepseek_Streamlit
```

### 2. Python Environment Setup
```bash
# Create isolated virtual environment
python -m venv venv

# Activate environment
# Windows
venv\Scripts\activate

# macOS/Linux  
source venv/bin/activate

# Upgrade pip
python -m pip install --upgrade pip
```

### 3. Install Dependencies
```bash
# Install all required packages
pip install -r requirements.txt

# Verify installation
pip list | grep streamlit
```

### 4. Ollama & Model Setup
```bash
# Start Ollama service (keep running)
ollama serve

# In a new terminal, download required models
ollama pull deepseek-r1        # Primary LLM (8GB)
ollama pull llama3.2:3b        # Conversation AI (2GB)
ollama pull nomic-embed-text   # Embeddings (1GB)

# Verify models are installed
ollama list
```

### 5. Document Preparation
```bash
# Create data directories
mkdir -p data/compliance
mkdir -p data/chroma

# Copy your compliance PDFs to data/compliance/
# Example: copy bank_policies.pdf data/compliance/

# Load documents into the system
python src/document_processing/load_docs.py --reset
```

### 6. Configuration
```bash
# Copy and customize configuration
cp config/documents.json.example config/documents.json

# Edit configuration file to match your documents
# Update paths, descriptions, and metadata
```

### 7. Launch Application
```bash
# Start the main application
streamlit run src/main.py

# Access at: http://localhost:8501
```

**🎉 Application ready for banking compliance operations!**

## 📁 Project Structure

```
RAG_Ollama_Deepseek_Streamlit/
├── 📁 src/                           # Modular source code
│   ├── 📁 chat_rag/                  # RAG chat system
│   │   ├── chat_ui.py               # Professional chat interface
│   │   └── rag_query.py             # Integrated RAG processing
│   │
│   ├── 📁 deep_analysis/             # Deep document analysis
│   │   ├── deep_analyzer.py         # Analysis with reasoning transparency
│   │   ├── document_analyzer.py     # Multi-layered routing
│   │   ├── document_loader.py       # Advanced document processing
│   │   └── deep_analysis_ui.py      # Analysis interface
│   │
│   ├── 📁 document_processing/       # Document ingestion
│   │   └── load_docs.py             # Sophisticated document loader
│   │
│   ├── 📁 core/                     # Core components
│   │   ├── config.py                # Centralized configuration
│   │   └── embedding.py             # Optimized embedding functions
│   │
│   ├── 📁 utils/                    # System utilities
│   │   ├── warmup.py                # System initialization
│   │   └── benchmark.py             # Performance testing & health checks
│   │
│   └── main.py                      # Professional entry point
│
├── 📁 data/                         # Data storage
│   ├── compliance/                  # Source documents
│   ├── chroma/                     # Vector database
│   └── ZITOUNA.png                 # Bank logo
│
├── 📁 config/                       # Configuration management
│   └── documents.json              # Document registry
│
├── 📁 docs/                        # Comprehensive documentation
│   ├── api/                        # API documentation
│   ├── user_guide/                 # User guides
│   ├── technical/                  # Deployment guides
│   └── architecture.md             # System architecture
│
└── README.md                       # This file
```

## 💡 Usage Guide

### 🗣️ RAG Chat Interface

**Perfect for**: Quick compliance questions, policy lookups, procedural guidance

```
Example queries:
• "Quelle est notre politique KYC pour les entreprises?"
• "Comment effectuer une vérification PEP?"
• "Quelles sont les sanctions en cas de non-conformité AML?"
• "Peux-tu expliquer les étapes de cette procédure?"
```

**Features:**
- Integrated conversational intelligence (20-50 seconds)
- Automatic French banking terminology expansion
- Source document citations with page numbers
- Context preservation across conversation turns
- Professional progress indicators

### 🔍 Deep Analysis Interface

**Perfect for**: Comprehensive document analysis, control point identification, reasoning validation

```
Example analyses:
• "Identifier tous les points de contrôle dans cette procédure"
• "Analyser le workflow complet avec les acteurs responsables"
• "Extraire tous les risques et mesures de mitigation"
```

**Features:**
- Multi-layered document routing with confidence scoring
- Think-tag reasoning extraction for transparency
- Structured analysis output with export capabilities
- Intelligent page filtering for large documents
- Downloadable results (TXT format)

## ⚙️ Configuration

### Model Settings
```python
# Primary configuration in src/core/config.py
class Config:
    # Models
    LLM_MODEL = "deepseek-r1"           # Primary reasoning model
    CONVERSATION_MODEL = "llama3.2:3b"  # Integrated conversation AI
    EMBEDDING_MODEL = "nomic-embed-text" # French banking embeddings
    
    # Performance
    VECTOR_SEARCH_K = 3                 # Documents per query
    CHUNK_SIZE = 1000                   # Text chunk size
    CHUNK_OVERLAP = 200                 # Overlap between chunks
    OLLAMA_NUM_CTX = 32768             # Context window size
```

### Document Registry
```json
// config/documents.json
{
  "documents": [
    {
      "id": "kyc_policy",
      "file_path": "data/compliance/KYC_Policy.pdf",
      "title": "Know Your Customer Policy",
      "description": "Comprehensive KYC procedures and guidelines",
      "category": "compliance",
      "department": "Risk Management",
      "keywords": ["KYC", "client verification", "due diligence"]
    }
  ]
}
```

## 🔧 Advanced Features

### 📊 Performance Monitoring & Health Checks
```bash
# Comprehensive system health check
python src/utils/benchmark.py --health

# Full performance benchmarking
python src/utils/benchmark.py

# System warmup for optimal performance
python src/utils/warmup.py

# Monitor system resources
htop  # Linux/macOS
taskmgr  # Windows
```

### 🔍 Debugging & Monitoring
```bash
# Health check specific components
curl http://localhost:11434/api/version  # Ollama status

# Test database connectivity
python -c "from src.core.embedding import get_embedding_function; print('ChromaDB OK')"

# Enable detailed logging
LOG_LEVEL=DEBUG streamlit run src/main.py
```

## 🛠️ Troubleshooting

### Common Issues & Solutions

#### 🔴 "Assistant IA s'initialise encore"
**Cause**: Models still loading or Ollama not responding
```bash
# Check Ollama status
ollama list
curl http://localhost:11434/api/version

# Restart if needed
ollama serve
```

#### 🔴 "Aucun document trouvé pour cette requête"
**Cause**: Documents not loaded or query too specific
```bash
# Reload documents
python src/document_processing/load_docs.py --reset

# Test database
python src/utils/benchmark.py --health
```

#### 🔴 Memory Issues
**Cause**: Insufficient RAM for large models
```bash
# Reduce context size in config.py
OLLAMA_NUM_CTX = 16384  # Instead of 32768

# Monitor memory usage
python src/utils/benchmark.py --quick
```

## 🔒 Security & Banking Compliance

### 🛡️ Data Protection
- **Complete Local Processing**: All data remains within banking infrastructure
- **No External Dependencies**: Zero external API calls or data transmission

### 📋 Regulatory Features
- **Think-Tag Reasoning**: Transparent AI decision-making for audit trails
- **Source Attribution**: Complete document citations for regulatory validation
- **Banking Documentation**: Professional reports suitable for compliance review
- **Data Sovereignty**: 100% local processing meeting banking security requirements

### 🔐 Banking Security Best Practices
- Deploy on internal banking networks only
- Implement role-based access control
- Regular security audits and updates
- Comprehensive user access logging

## 📚 Documentation

Comprehensive documentation available:

- **📖 [User Guide](docs/user_guide/getting_started.md)** - Banking compliance workflows
- **🏗️ [Architecture](docs/architecture.md)** - Technical system design
- **⚙️ [API Documentation](docs/api/)** - Developer integration guide
- **🚀 [Deployment Guide](docs/technical/deployment.md)** - Production deployment

## 🎯 Banking Industry Features

### French Banking Compliance
- Optimized for French regulatory terminology
- Central Bank of Tunisia compliance
- MENA region banking standards
- Cross-jurisdictional regulatory support

## 📝 Version History

### Version 2.0.0 (Current)
- ✨ **Enterprise Architecture**: Modular, production-ready system
- ✨ **Deep Analysis**: Think-tag reasoning transparency
- ✨ **Threading System**: Professional non-blocking UI
- ✨ **Multi-Layered Routing**: Intelligent document selection
- 🔧 **Performance**: Comprehensive caching and optimization
- 🔧 **Monitoring**: Health checks and benchmarking
- 🔧 **Documentation**: Complete deployment and user guides

### Version 1.0.0
- 🎉 **Foundation**: Basic RAG chat functionality
- 🎉 **Document Processing**: PDF ingestion pipeline
- 🎉 **Initial UI**: Streamlit interface prototype

## 📄 License

This project is proprietary software developed for Zitouna Bank's internal use. All rights reserved.

---

**🏛️ Built for Zitouna Bank's Digital Banking Excellence**

*Transforming Banking Compliance through Intelligent AI Technology*
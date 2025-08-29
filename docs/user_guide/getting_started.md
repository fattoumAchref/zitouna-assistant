# Getting Started - Zitouna Bank AI Assistant

## 🚀 Quick Start

### Prerequisites
- Python 3.8+ with virtual environment
- Ollama installed with required models (deepseek-r1, llama3.2:3b, nomic-embed-text)
- ChromaDB functioning
- Banking compliance documents loaded

### Starting the Application

1. **Navigate to project directory**:
   ```bash
   cd RAG_Ollama_Deepseek_Streamlit
   ```

2. **Activate environment & start application**:
   ```bash
   # Activate virtual environment
   source venv/bin/activate  # Linux/Mac
   venv\Scripts\activate     # Windows
   
   # Start the application
   streamlit run src/main.py
   ```

3. **Access the professional interface**:
   - Open browser to `http://localhost:8501`
   - Wait for system initialization (green checkmark)
   - Select between RAG Chat or Deep Analysis

## 💬 Using the RAG Chat Interface

### Optimized Banking Queries
- **Policy Questions**: "Quelle est notre politique KYC pour les entreprises?"
- **Procedure Guidance**: "Comment effectuer une vérification PEP?"
- **Regulatory Compliance**: "Quelles sont les sanctions pour non-conformité AML?"
- **Process Understanding**: "Expliquer les étapes d'ouverture de compte"

### Advanced Conversational Features
- **Context Preservation**: Ask follow-up questions naturally
- **Source Verification**: Click "Documents consultés" to see page-level citations
- **Progress Monitoring**: Watch detailed processing stages
- **Error Recovery**: System handles issues gracefully with clear messaging

### Tips for Optimal Results
1. **Banking Specificity**: "Procédure d'ouverture de compte entreprise" vs "ouverture compte"
2. **French Optimization**: System optimized for French banking terminology
3. **Conversational Flow**: "Peux-tu donner plus de détails sur l'étape 3?"
4. **Acronym Usage**: Use KYC, AML, PEP - system automatically expands

## 🔍 Using Deep Analysis with Reasoning Transparency

### Document Analysis Capabilities

#### Comprehensive Control Points Analysis
**Use When**: Need to identify all control/verification points in banking procedures
**Example**: "Identifier tous les points de contrôle dans la procédure d'ouverture de compte"

**Expected Output**:
```
ANALYSE: Points de Contrôle Identifiés

1. Vérification d'identité
   - Acteur: Agent commercial
   - Documents: Pièce d'identité officielle
   - Critères: Photo, validité, cohérence

2. Validation des revenus
   - Acteur: Responsable crédit
   - Documents: Justificatifs de revenus
   - Critères: Régularité, montant, source

[Think-Tag Reasoning Visible]
```

### Step-by-Step Deep Analysis Process

1. **Access Analysis Interface**: Click "🔍 Analyse Documentaire Approfondie"

2. **Formulate Analysis Request**: 
   ```
   Identifier tous les points de contrôle dans la procédure d'ouverture 
   de compte avec les acteurs responsables et critères de validation
   ```

3. **Document Selection Process**:
   - System performs multi-layered routing (LLM → keyword → fallback)
   - Confidence scoring displayed
   - Document selection reasoning shown

4. **Monitor Analysis Progress**:
   - Document loading and processing
   - Content analysis and think-tag reasoning
   - Result structuring and export preparation

5. **Review Comprehensive Results**:
   - Structured analysis with clear sections
   - Think-tag reasoning transparency
   - Source attributions and page references
   - Download as TXT for compliance documentation

### Analysis Best Practices for Banking Compliance

#### For Control Point Identification
- **Comprehensive Request**: "Identifier TOUS les points de contrôle"
- **Structured Format**: "sous forme de tableau avec acteurs responsables"
- **Validation Criteria**: "incluant les critères de validation"
- **Risk Assessment**: "avec évaluation des risques associés"

#### For Workflow Analysis
- **Complete Process**: "Analyser le workflow complet étape par étape"
- **Actor Mapping**: "avec tous les acteurs et leurs responsabilités"
- **Timing Information**: "incluant les délais et échéances"
- **Decision Points**: "avec les points de décision critiques"

#### For Compliance Validation
- **Regulatory Framework**: "selon les normes bancaires en vigueur"
- **Gap Analysis**: "identifier les écarts de conformité"
- **Improvement Recommendations**: "avec suggestions d'amélioration"

## 🏛️ Banking-Specific Features

### French Banking Terminology Optimization
- **Automatic Expansion**: KYC → Know Your Customer / Connaissance Client
- **Context Understanding**: "PEP" understood in political context
- **Regulatory References**: Automatic recognition of banking regulations

### Professional Banking Workflow
- **Executive Presentations**: Professional interface suitable for management
- **Compliance Documentation**: Export capabilities for regulatory reports
- **Audit Trail Support**: Transparent reasoning for regulatory validation

## 🛠️ Troubleshooting & Optimization

### Performance Optimization Tips

1. **Query Optimization**: 10-100 words optimal for RAG queries
2. **Analysis Timing**: Use deep analysis during off-peak hours for best performance
3. **Sequential Processing**: Wait for previous analysis to complete before starting new one
4. **Document Size**: Use deep analysis for comprehensive review of large documents

### System Health Monitoring
```bash
# Quick system health check
python src/utils/benchmark.py --health

# Check Ollama status
curl http://localhost:11434/api/version

# Verify document database
python -c "from src.core.embedding import get_embedding_function; print('System OK')"
```

### Banking Environment Best Practices
- **Network Security**: Ensure internal network deployment
- **Performance Monitoring**: Regular health checks and performance validation
- **Documentation**: Maintain comprehensive logs for compliance audits
- **User Training**: Regular training on optimal query formulation

## 🎯 Advanced Banking Use Cases

### Executive Reporting
- Generate comprehensive compliance summaries
- Extract key risk indicators from procedures
- Create executive briefings on regulatory changes

### Audit Preparation
- Document all control points systematically
- Verify compliance gaps and requirements
- Prepare audit-ready documentation with source attribution

### Regulatory Change Management
- Analyze impact of new regulations on existing procedures
- Identify required procedure updates
- Map regulatory requirements to internal processes

### Training and Knowledge Management
- Extract training materials from complex procedures
- Create simplified process guides
- Support onboarding with interactive procedure guidance
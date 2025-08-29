# Configuration file for RAG system optimization
import os

class Config:
    # Database settings
    CHROMA_PATH = "./data/chroma"
    
    # Model settings
    LLM_MODEL = "deepseek-r1"
    REWRITER_MODEL = "llama3.2:3b"
    EMBEDDING_MODEL = "nomic-embed-text"
    
    # Performance settings
    VECTOR_SEARCH_K = 3  # Number of similar documents to retrieve
    CHUNK_SIZE = 1000    # Optimized chunk size
    CHUNK_OVERLAP = 200  # Optimized overlap
    BATCH_SIZE = 100     # Batch size for document processing
    
    # Ollama settings
    OLLAMA_NUM_CTX = 8192        # Context window size
    OLLAMA_TIMEOUT = 180.0        # Request timeout
    OLLAMA_NUM_PREDICT = 1024     # Max tokens to generate
    OLLAMA_TEMPERATURE = 0.1     # Lower temperature for more focused responses
    
    # UI settings
    PAGE_TITLE = "Zitouna assitant"
    PAGE_ICON = "💻"
    
    # Data settings
    DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))),"data")

    @classmethod
    def get_ollama_options(cls):
        """Get optimized Ollama options for better performance."""
        return {
            "num_ctx": cls.OLLAMA_NUM_CTX,
            "num_predict": cls.OLLAMA_NUM_PREDICT,
            "temperature": cls.OLLAMA_TEMPERATURE,
            "timeout": cls.OLLAMA_TIMEOUT
        }

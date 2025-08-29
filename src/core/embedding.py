from langchain_community.embeddings.ollama import OllamaEmbeddings
from langchain_community.embeddings.bedrock import BedrockEmbeddings
from functools import lru_cache
from core.config import Config

# Cache embedding model to avoid recreating expensive connections
_embedding_function_cache = None

def get_embedding_function():
    """Get cached embedding function to avoid recreating it multiple times."""
    global _embedding_function_cache
    if _embedding_function_cache is None:
        _embedding_function_cache = OllamaEmbeddings(
            model=Config.EMBEDDING_MODEL
        )
    return _embedding_function_cache
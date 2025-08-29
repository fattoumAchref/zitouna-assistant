"""Core shared components."""
from .config import Config
from .embedding import get_embedding_function

__all__ = ["Config", "get_embedding_function"]
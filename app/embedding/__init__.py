"""Embedding module public API.

Exposes the EmbeddingService coordinator, data models, and the
LangChain-backed OllamaEmbedder provider for use across the pipeline.
"""

from __future__ import annotations

from app.embedding.exceptions import (
    EmbeddingBatchError,
    EmbeddingConfigError,
    EmbeddingConnectionError,
    EmbeddingDimensionError,
    EmbeddingError,
    EmbeddingModelError,
    EmbeddingTimeoutError,
    EmptyChunkError,
)
from app.embedding.models import EmbeddedChunk, EmbeddingBatch
from app.embedding.providers.base import BaseEmbedder
from app.embedding.providers.langchain_ollama import LangChainOllamaEmbedder
from app.embedding.service import EmbeddingService

__all__ = [
    # Service
    "EmbeddingService",
    # Models
    "EmbeddedChunk",
    "EmbeddingBatch",
    # Providers
    "BaseEmbedder",
    "LangChainOllamaEmbedder",
    # Exceptions
    "EmbeddingError",
    "EmptyChunkError",
    "EmbeddingModelError",
    "EmbeddingConnectionError",
    "EmbeddingTimeoutError",
    "EmbeddingDimensionError",
    "EmbeddingBatchError",
    "EmbeddingConfigError",
]

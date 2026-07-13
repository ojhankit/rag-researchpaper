"""Document Chunking and Splitting module.

Provides models and services to parse, split, and contextualize large markdown documents
into smaller semantic, header-aware chunks ready for embedding.
"""

from __future__ import annotations

from app.chunking.models import Chunk, ChunkMetadata
from app.chunking.splitter import HeaderAwareChunker, get_token_counter

__all__ = ["Chunk", "ChunkMetadata", "HeaderAwareChunker", "get_token_counter"]

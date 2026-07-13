"""Unit tests for the embedding module.

All LangChain / Ollama network calls are mocked so tests run
fully offline and complete in milliseconds.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.chunking.models import Chunk, ChunkMetadata
from app.embedding import (
    EmbeddedChunk,
    EmbeddingBatch,
    EmbeddingService,
    LangChainOllamaEmbedder,
)
from app.embedding.exceptions import (
    EmbeddingBatchError,
    EmbeddingConfigError,
    EmbeddingDimensionError,
    EmbeddingModelError,
    EmptyChunkError,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_chunk(text: str = "Hello world.", index: int = 0) -> Chunk:
    """Build a minimal Chunk for testing."""
    return Chunk.create(
        text=text,
        metadata=ChunkMetadata(
            source_path="test.pdf",
            headers=["Intro"],
            chunk_index=index,
            token_count=len(text.split()),
        ),
    )


def _fake_vector(dim: int = 768) -> list[float]:
    """Return a deterministic float vector of length dim."""
    return [0.1] * dim


# ---------------------------------------------------------------------------
# LangChainOllamaEmbedder — configuration validation
# ---------------------------------------------------------------------------

class TestLangChainOllamaEmbedderConfig:
    @patch("app.embedding.providers.langchain_ollama.OllamaEmbeddings")
    def test_raises_on_empty_model(self, _mock_lc: MagicMock) -> None:
        with pytest.raises(EmbeddingConfigError, match="model name"):
            LangChainOllamaEmbedder(model="")

    @patch("app.embedding.providers.langchain_ollama.OllamaEmbeddings")
    def test_raises_on_zero_dimensions(self, _mock_lc: MagicMock) -> None:
        with pytest.raises(EmbeddingConfigError, match="dimensions"):
            LangChainOllamaEmbedder(model="nomic-embed-text", expected_dimensions=0)

    @patch("app.embedding.providers.langchain_ollama.OllamaEmbeddings")
    def test_raises_on_non_positive_batch_size(self, _mock_lc: MagicMock) -> None:
        with pytest.raises(EmbeddingConfigError, match="Batch size"):
            LangChainOllamaEmbedder(model="nomic-embed-text", batch_size=0)

    @patch("app.embedding.providers.langchain_ollama.OllamaEmbeddings")
    def test_raises_on_negative_retries(self, _mock_lc: MagicMock) -> None:
        with pytest.raises(EmbeddingConfigError, match="Retries"):
            LangChainOllamaEmbedder(model="nomic-embed-text", retries=-1)

    @patch("app.embedding.providers.langchain_ollama.OllamaEmbeddings")
    def test_properties_return_expected_values(self, _mock_lc: MagicMock) -> None:
        embedder = LangChainOllamaEmbedder(
            model="nomic-embed-text",
            expected_dimensions=768,
        )
        assert embedder.model_name == "nomic-embed-text"
        assert embedder.dimensions == 768


# ---------------------------------------------------------------------------
# LangChainOllamaEmbedder — embed()
# ---------------------------------------------------------------------------

class TestLangChainOllamaEmbedderEmbed:
    @pytest.fixture
    def embedder(self) -> LangChainOllamaEmbedder:
        with patch("app.embedding.providers.langchain_ollama.OllamaEmbeddings") as mock_cls:
            instance = mock_cls.return_value
            instance.embed_documents.return_value = [_fake_vector(768)]
            emb = LangChainOllamaEmbedder(
                model="nomic-embed-text",
                expected_dimensions=768,
                batch_size=32,
                retries=0,
            )
            emb._client = instance
            return emb

    def test_returns_empty_list_for_empty_input(self, embedder: LangChainOllamaEmbedder) -> None:
        assert embedder.embed([]) == []

    def test_raises_on_blank_text(self, embedder: LangChainOllamaEmbedder) -> None:
        with pytest.raises(EmptyChunkError):
            embedder.embed(["  "])

    def test_returns_one_vector_per_text(self, embedder: LangChainOllamaEmbedder) -> None:
        embedder._client.embed_documents.return_value = [_fake_vector(768)]
        result = embedder.embed(["Some text."])
        assert len(result) == 1
        assert len(result[0]) == 768

    def test_splits_into_sub_batches(self) -> None:
        """Verify that texts > batch_size are split into multiple embed_documents calls."""
        with patch("app.embedding.providers.langchain_ollama.OllamaEmbeddings") as mock_cls:
            instance = mock_cls.return_value
            # Return 2 vectors per call (batch_size=2)
            instance.embed_documents.side_effect = [
                [_fake_vector(768), _fake_vector(768)],
                [_fake_vector(768)],
            ]
            embedder = LangChainOllamaEmbedder(
                model="nomic-embed-text",
                expected_dimensions=768,
                batch_size=2,
                retries=0,
            )
            embedder._client = instance

            result = embedder.embed(["a", "b", "c"])

        assert len(result) == 3
        assert instance.embed_documents.call_count == 2

    def test_raises_on_batch_size_mismatch(self, embedder: LangChainOllamaEmbedder) -> None:
        embedder._client.embed_documents.return_value = []  # 0 vectors for 1 input
        with pytest.raises(EmbeddingBatchError):
            embedder.embed(["Some text."])

    def test_raises_on_dimension_mismatch(self, embedder: LangChainOllamaEmbedder) -> None:
        embedder._client.embed_documents.return_value = [[0.1] * 512]  # wrong dim
        with pytest.raises(EmbeddingDimensionError):
            embedder.embed(["Some text."])

    def test_raises_model_error_after_exhausting_retries(self) -> None:
        with patch("app.embedding.providers.langchain_ollama.OllamaEmbeddings") as mock_cls:
            instance = mock_cls.return_value
            instance.embed_documents.side_effect = RuntimeError("server error")
            embedder = LangChainOllamaEmbedder(
                model="nomic-embed-text",
                expected_dimensions=768,
                retries=0,
            )
            embedder._client = instance

            with pytest.raises(EmbeddingModelError):
                embedder.embed(["text"])


# ---------------------------------------------------------------------------
# EmbeddingService
# ---------------------------------------------------------------------------

class TestEmbeddingService:
    @pytest.fixture
    def mock_embedder(self) -> MagicMock:
        embedder = MagicMock(spec=LangChainOllamaEmbedder)
        embedder.model_name = "nomic-embed-text"
        embedder.dimensions = 768
        return embedder

    def test_returns_empty_batch_for_no_chunks(self, mock_embedder: MagicMock) -> None:
        service = EmbeddingService(embedder=mock_embedder)
        batch = service.embed_chunks([])
        assert batch.count == 0
        mock_embedder.embed.assert_not_called()

    def test_returns_one_embedded_chunk_per_input(self, mock_embedder: MagicMock) -> None:
        mock_embedder.embed.return_value = [_fake_vector(768)]
        service = EmbeddingService(embedder=mock_embedder)
        chunk = _make_chunk("Hello VAD world.")

        batch = service.embed_chunks([chunk])

        assert batch.count == 1
        assert batch.model_name == "nomic-embed-text"
        assert batch.items[0].chunk == chunk
        assert len(batch.items[0].embedding) == 768
        assert batch.items[0].model_name == "nomic-embed-text"

    def test_calls_embed_with_chunk_texts(self, mock_embedder: MagicMock) -> None:
        mock_embedder.embed.return_value = [_fake_vector(768), _fake_vector(768)]
        service = EmbeddingService(embedder=mock_embedder)
        chunks = [_make_chunk("First chunk.", 0), _make_chunk("Second chunk.", 1)]

        service.embed_chunks(chunks)

        mock_embedder.embed.assert_called_once_with(["First chunk.", "Second chunk."])

    def test_preserves_chunk_order_in_batch(self, mock_embedder: MagicMock) -> None:
        vec_a = [0.1] * 768
        vec_b = [0.9] * 768
        mock_embedder.embed.return_value = [vec_a, vec_b]
        service = EmbeddingService(embedder=mock_embedder)
        chunk_a = _make_chunk("A", 0)
        chunk_b = _make_chunk("B", 1)

        batch = service.embed_chunks([chunk_a, chunk_b])

        assert batch.items[0].embedding == vec_a
        assert batch.items[1].embedding == vec_b

    def test_embedded_chunk_dimensions_field_matches_vector_length(
        self, mock_embedder: MagicMock
    ) -> None:
        mock_embedder.embed.return_value = [_fake_vector(768)]
        service = EmbeddingService(embedder=mock_embedder)
        batch = service.embed_chunks([_make_chunk()])
        assert batch.items[0].dimensions == 768

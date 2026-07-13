"""Unit tests for the chunking and splitting module."""

from __future__ import annotations

import pytest

from app.chunking import Chunk, ChunkMetadata, HeaderAwareChunker, get_token_counter


class TestTokenCounter:
    def test_fallback_token_counter(self) -> None:
        counter = get_token_counter()
        # Fallback is len(text) // 4
        assert counter("abcd") == 1
        assert counter("abcdefgh") == 2
        assert counter("") == 1  # max(1, len // 4)


class TestHeaderAwareChunker:
    @pytest.fixture
    def chunker(self) -> HeaderAwareChunker:
        # Use default character estimation for tests to run locally and fast
        return HeaderAwareChunker(chunk_size=50, chunk_overlap=10, prepend_headers=True)

    def test_chunks_empty_document(self, chunker: HeaderAwareChunker) -> None:
        chunks = chunker.chunk_document("", "paper.pdf")
        assert chunks == []

    def test_parses_headings_hierarchy(self, chunker: HeaderAwareChunker) -> None:
        markdown = (
            "# Main Title\n\n"
            "Intro paragraph.\n\n"
            "## 1. Section One\n\n"
            "Section one paragraph.\n\n"
            "### 1.1 Subsection\n\n"
            "Subsection paragraph.\n\n"
            "## 2. Section Two\n\n"
            "Section two paragraph."
        )

        chunks = chunker.chunk_document(markdown, "paper.pdf", title="Main Title", authors=["Alice"])

        # Check total chunks created
        assert len(chunks) > 0

        # Verify the structure of the chunks
        # Chunk 1: Main Title / Intro paragraph
        assert chunks[0].metadata.headers == ["Main Title"]
        assert "Main Title\n\nIntro paragraph." in chunks[0].text

        # Find subsection chunk
        sub_chunk = next(c for c in chunks if any("Subsection" in h for h in c.metadata.headers))
        assert sub_chunk.metadata.headers == ["Main Title", "1. Section One", "1.1 Subsection"]
        assert "Main Title > 1. Section One > 1.1 Subsection\n\nSubsection paragraph." in sub_chunk.text

    def test_splits_large_sections_using_semchunk(self) -> None:
        # Small chunk size to force split
        chunker = HeaderAwareChunker(chunk_size=10, chunk_overlap=2, prepend_headers=False)
        
        # Word tokenized estimate would split this text into multiple chunks
        long_text = "This is a very long section content that will definitely exceed the small token limit we configured."
        chunks = chunker.chunk_document(long_text, "paper.pdf")

        assert len(chunks) > 1
        # Recombined chunks text (ignoring potential overlaps) should resemble the original content
        recombined = " ".join(c.text for c in chunks)
        assert "long section" in recombined

    def test_deterministic_id_generation(self, chunker: HeaderAwareChunker) -> None:
        markdown = "# Title\n\nSome content text."
        chunks1 = chunker.chunk_document(markdown, "paper.pdf", title="Title")
        chunks2 = chunker.chunk_document(markdown, "paper.pdf", title="Title")

        assert len(chunks1) == 1
        assert len(chunks2) == 1
        assert chunks1[0].id == chunks2[0].id

        # Different index or path should produce a different ID
        different_path_chunks = chunker.chunk_document(markdown, "other.pdf", title="Title")
        assert different_path_chunks[0].id != chunks1[0].id

    def test_no_prepend_headers(self) -> None:
        chunker = HeaderAwareChunker(chunk_size=100, prepend_headers=False)
        markdown = "# Title\n\nSome content."
        chunks = chunker.chunk_document(markdown, "paper.pdf")
        
        assert len(chunks) == 1
        assert chunks[0].text == "Some content."
        assert chunks[0].metadata.headers == ["Title"]

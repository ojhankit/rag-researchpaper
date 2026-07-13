"""Header-aware semantic document splitter using semchunk."""

from __future__ import annotations

import re
from typing import Callable

import semchunk
import transformers

from app.chunking.models import Chunk, ChunkMetadata
from app.utils.logger import get_logger

logger = get_logger()


def get_token_counter(model_name: str | None = None) -> Callable[[str], int]:
    """Create a token counting function for a specific model or local fallback.

    Args:
        model_name: Name of the HuggingFace model tokenizer to use.

    Returns:
        A function that takes a string and returns the estimated token count.
    """
    if model_name:
        try:
            # Try to load locally first to prevent downloading or network delays
            tokenizer = transformers.AutoTokenizer.from_pretrained(model_name, local_files_only=True)
            logger.debug("Loaded local tokenizer for model '{}'", model_name)
            return lambda text: len(tokenizer.encode(text))
        except Exception:
            try:
                # Try downloading if not found locally (will cache locally)
                tokenizer = transformers.AutoTokenizer.from_pretrained(model_name)
                logger.info("Loaded tokenizer for model '{}'", model_name)
                return lambda text: len(tokenizer.encode(text))
            except Exception as exc:
                logger.warning(
                    "Could not load tokenizer for '{}', falling back to character estimation. Error: {}",
                    model_name,
                    exc,
                )

    # Fallback token counter: ~4 characters per token
    return lambda text: max(1, len(text) // 4)


class HeaderAwareChunker:
    """Splits markdown documents into semantically coherent, header-contextualized chunks."""

    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 64,
        tokenizer_name: str | None = None,
        prepend_headers: bool = True,
    ) -> None:
        """Initialize the chunker with layout and token settings.

        Args:
            chunk_size: Target maximum token count per chunk.
            chunk_overlap: Target token overlap between consecutive chunks.
            tokenizer_name: Tokenizer identifier for counting tokens.
            prepend_headers: If True, prepends the hierarchical heading path
                (e.g., "Intro > Context\n\n") to the chunk's text and counts it
                within the token limit.
        """
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap
        self._token_counter = get_token_counter(tokenizer_name)
        self._prepend_headers = prepend_headers

    def chunk_document(
        self,
        markdown_text: str,
        source_path: str,
        title: str | None = None,
        authors: list[str] | None = None,
    ) -> list[Chunk]:
        """Split a markdown document into hierarchical, size-bounded chunks.

        Args:
            markdown_text: The clean normalized markdown document text.
            source_path: Path to the original document file.
            title: Best-effort document title.
            authors: List of document authors.

        Returns:
            A list of Chunk objects representing the document.
        """
        if not markdown_text.strip():
            return []

        # 1. Parse markdown text into section content grouped by active headers stack
        sections = self._parse_sections(markdown_text)
        chunks: list[Chunk] = []
        chunk_index = 0

        # 2. Process each section individually
        for headers, content in sections:
            if not content.strip():
                continue

            # Calculate prefix and its token size if prepending headers
            prefix = ""
            prefix_tokens = 0
            if self._prepend_headers and headers:
                prefix = " > ".join(headers) + "\n\n"
                prefix_tokens = self._token_counter(prefix)

            # Adjust chunk size and overlap to account for the injected header prefix
            eff_chunk_size = max(5, self._chunk_size - prefix_tokens)
            eff_chunk_overlap = min(self._chunk_overlap, eff_chunk_size // 2)

            # Build chunker for this specific section configuration
            chunker = semchunk.chunkerify(self._token_counter, eff_chunk_size)
            raw_splits = chunker(content, overlap=eff_chunk_overlap)

            # 3. Build Chunk models with metadata
            for split in raw_splits:
                # Prepend the contextual header prefix to the chunk's final text
                final_text = prefix + split
                token_count = self._token_counter(final_text)

                metadata = ChunkMetadata(
                    source_path=source_path,
                    title=title,
                    authors=authors or [],
                    headers=headers,
                    chunk_index=chunk_index,
                    token_count=token_count,
                )

                chunks.append(Chunk.create(text=final_text, metadata=metadata))
                chunk_index += 1

        logger.info("Chunked '{}' into {} chunks", source_path, len(chunks))
        return chunks

    def _parse_sections(self, markdown_text: str) -> list[tuple[list[str], str]]:
        """Parse markdown into sections, keeping track of active heading stack.

        Args:
            markdown_text: Input markdown text.

        Returns:
            A list of tuples, where each tuple contains:
                - A list of active headers representing the current stack.
                - The accumulated text content of the section.
        """
        sections: list[tuple[list[str], str]] = []
        # Level 1 to 6 heading stack
        current_headers = ["", "", "", "", "", ""]
        current_content: list[str] = []

        header_pattern = re.compile(r"^(#{1,6})\s+(.*)$")

        for line in markdown_text.splitlines():
            match = header_pattern.match(line)
            if match:
                # If we have accumulated text content, finalize the current section
                if any(c.strip() for c in current_content):
                    active_headers = [h for h in current_headers if h]
                    sections.append((active_headers, "\n".join(current_content).strip()))
                    current_content = []

                # Update the heading stack
                level = len(match.group(1))
                title = match.group(2).strip()

                current_headers[level - 1] = title
                # Clear all deeper levels
                for i in range(level, 6):
                    current_headers[i] = ""
            else:
                current_content.append(line)

        # Finalize the last section
        if any(c.strip() for c in current_content):
            active_headers = [h for h in current_headers if h]
            sections.append((active_headers, "\n".join(current_content).strip()))

        return sections

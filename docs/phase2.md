# RAG Pipeline Status & Design: Cleaning, Normalizing, and Chunking

This document outlines the current state of the Local Research Paper RAG system and explains the design and integration steps required to implement Phase 3 (Document Cleaning & Normalization) and Phase 4 (Intelligent Chunking).

---

## 1. What Is Done Till Now

The project has established a production-grade codebase with a modular structure, strong typing, configuration-driven settings, and unit tests.

### Phase 1: Project Foundation (Completed)
*   **Project Structure**: Initialized with `uv` for package management, Ruff/MyPy for linting and type-safety, and pytest.
*   **Settings Management**: Configured central settings in `app/config/settings.py` for Ollama, Qdrant, embeddings, and models.
*   **Structured Logging**: Configured Loguru for robust logging.

### Phase 2: Document Ingestion (Completed)
*   **PDF Ingestion & Validation**: Created `app/ingestion/converters/docling_converter.py` using IBM's Docling engine to extract text, tables, figures, and metadata from research papers.
*   **Exporters**:
    *   `markdown.py`: Writes the initial document body in markdown format (`paper.md`).
    *   `metadata.py`: Validates and saves the document metadata in JSON format (`metadata.json`).
    *   `assets.py`: Saves tables as Markdown data and extracts/saves figures as PNG files under `tables/` and `figures/`.
*   **Pipeline Coordination**: Created `app/ingestion/pipeline.py` to orchestrate validation, conversion, and exports via dependency injection.
*   **CLI Interface**: Implemented `scripts/ingest.py` as a Typer CLI entry point to batch ingest single PDFs or directories.

---

## 2. Phase 3: Document Cleaning & Normalization (Planned)

Raw markdown converted from PDFs often contains layout artifacts, ligatures, encoding glitches, and redundant line breaks. The goal of this phase is to refine the text to maximize search readability and embedding quality.

### What Needs to Be Done:
1.  **Unicode Normalization**:
    *   Apply `unicodedata.normalize("NFKC", text)` to standardize Unicode representations.
    *   Standardize curly quotes/apostrophes (`“`, `”`, `‘`, `’`) to standard ASCII equivalents (`"`, `'`).
    *   Standardize various hyphens/dashes (`—`, `–`) to basic hyphens (`-`).
    *   Remove non-breaking spaces or decorative whitespace.
2.  **Ligature Restoration**:
    *   Map ligatures introduced during PDF text extraction back to standard characters (e.g., `ﬁ` -> `fi`, `ﬂ` -> `fl`, `ﬀ` -> `ff`, `ﬃ` -> `ffi`, `ﬄ` -> `ffl`).
3.  **Layout Artifact Cleanup**:
    *   Strip trailing whitespaces from lines.
    *   Collapse multiple consecutive empty lines into a single blank line.
    *   Remove Docling-specific placeholder comments like `<!-- image -->`.
4.  **Modular Implementation**:
    *   Create a clean, extensible cleaner interface `app/cleaning/base.py` and implement standard text cleaners.

---

## 3. Phase 4: Intelligent Chunking (Planned)

Standard chunking methods split text based solely on character count or token limits. This causes chunks to lose structural context (e.g., losing the section header details) or split mid-sentence. We will implement **Header-Aware, Semantic-Aware Chunking**.

### What Needs to Be Done:
1.  **Markdown Header Parsing**:
    *   Parse the cleaned markdown file line-by-line or block-by-block.
    *   Detect markdown headers (`#`, `##`, `###`, etc.) and maintain a stack of active headers (e.g., `["2. Methodology", "2.2. Feature Fusion Techniques"]`).
2.  **Hierarchical Context Preservation**:
    *   Group paragraphs, lists, and tables under their corresponding heading stack.
    *   When creating chunks, inject this hierarchical path into the chunk's content or metadata. For example:
        > **Context**: *Methodology > Feature Fusion Techniques*
        > **Text**: *To integrate MFCC features with PTM representations, we explore...*
3.  **Semantic Chunk Splitting with `semchunk`**:
    *   For sections that exceed the embedding model's token limit, use `semchunk` (specifically `semchunk.chunkerify`) to split the text.
    *   `semchunk` recursively splits text at paragraphs, sentences, and words to avoid splitting mid-sentence while keeping chunks within the target token size.
4.  **Schema Definitions**:
    *   Define Pydantic schemas in `app/chunking/models.py`:
        *   `ChunkMetadata`: Stores source file name, document title, parent headers (e.g. `["Methodology", "Feature Fusion"]`), chunk sequence index, and token count.
        *   `Chunk`: Stores a unique chunk ID (e.g., deterministic hash of the text + metadata), the chunk text (including injected header context), and the metadata object.
5.  **Output Exporting**:
    *   Save generated chunks as a JSON Lines (`chunks.jsonl`) file in the document's output folder. Each line contains a complete `Chunk` record.

---

## 4. Integration Blueprint

To wire these phases into the existing codebase, we will perform the following steps:

```text
 PDF 
  │
  ▼ [DoclingConverter]
ConvertedDocument (In-Memory)
  │
  ▼ [MarkdownCleaner]
Cleaned Markdown text
  │
  ▼ [MarkdownExporter] -> Writes paper.md
  │
  ▼ [HeaderAwareChunker] -> Parses paper.md hierarchy & calls semchunk
  │
  ▼ [ChunksExporter] -> Writes chunks.jsonl
```

### Steps:
1.  **Create Components**:
    *   Write the cleaning code under `app/cleaning/`.
    *   Write the chunking schemas and splitter under `app/chunking/`.
2.  **Update Ingestion Pipeline**:
    *   Modify `app/ingestion/pipeline.py` to accept the `MarkdownCleaner` and `HeaderAwareChunker` via constructor injection.
    *   Update `IngestionPipeline.run()` to clean the markdown before writing it, then run the chunker on the cleaned markdown, and write `chunks.jsonl`.
3.  **Update CLI options**:
    *   In `scripts/ingest.py`, add `--chunk-size` (default: 512) and `--chunk-overlap` (default: 64) parameters, wire them up to the chunker, and run.
4.  **Verify & Test**:
    *   Write unit tests in `tests/test_cleaning.py` and `tests/test_chunking.py`.
    *   Test the end-to-end flow on `data/raw/papers/paper1.pdf` and check the generated output directory.

# Local Research Paper RAG

A production-oriented **Local Retrieval-Augmented Generation (RAG)** system for research papers, designed to run entirely on local infrastructure. The project focuses on clean architecture, modern Python practices, and building each component from first principles instead of relying on large framework abstractions.

The primary objective is to ingest research papers (especially arXiv PDFs), preserve their structure, and build a high-quality retrieval pipeline capable of answering questions using local Large Language Models (LLMs).

> **Project Status:** 🚧 Under Active Development

---

## Vision

Most RAG tutorials focus on connecting a few libraries together. This project aims to understand and implement the complete RAG pipeline as a production-quality software system.

The long-term goals include:

* Structured document ingestion
* Intelligent document preprocessing
* Semantic chunking
* High-quality embeddings
* Hybrid retrieval
* Local LLM inference
* Evaluation and benchmarking
* Production-ready API

---

# Planned Pipeline

```text
PDF
│
├── Document Ingestion
├── Document Cleaning
├── Intelligent Chunking
├── Embedding Generation
├── Vector Database
├── Hybrid Retrieval
├── Reranking
├── Local LLM (Ollama)
└── Grounded Answer with Citations
```

---

# Technology Stack

### Core

* Python 3.13+
* uv
* Git

### AI & RAG

* Docling
* LangChain *(planned)*
* Ollama *(planned)*
* Qdrant *(planned)*

### Development

* Pydantic v2
* Loguru
* Typer
* orjson
* Ruff
* MyPy
* Pytest

---

# Current Project Structure

```text
local-rag/

├── app/
├── data/
├── docs/
├── scripts/
├── tests/
├── .cache/
├── pyproject.toml
└── README.md
```

The project follows a modular architecture where each component has a single responsibility.

---

# Progress

## ✅ Phase 1 — Project Foundation (Completed)

Completed tasks:

* Project initialization using `uv`
* Modular project structure
* Development environment setup
* Dependency management
* Cache management for AI models
* Logging architecture planning
* Coding standards and architecture guidelines
* Documentation structure
* Testing strategy
* Production-oriented project organization

---

## 🚧 Phase 2 — Document Ingestion (In Progress)

Current focus:

* PDF validation
* Docling integration
* Markdown export
* Metadata extraction
* Figure extraction
* Table extraction
* Reusable ingestion pipeline
* CLI interface
* Unit tests

---

## 📌 Upcoming Phases

### Phase 3

* Document cleaning
* Markdown normalization
* Artifact removal
* Unicode normalization

### Phase 4

* Intelligent chunking
* Header-aware splitting
* Semantic chunk merging
* Chunk metadata generation

### Phase 5

* Local embedding generation
* Embedding benchmarking

### Phase 6

* Qdrant integration
* Vector indexing
* Metadata filtering

### Phase 7

* Hybrid retrieval
* BM25
* Dense retrieval
* Cross-encoder reranking

### Phase 8

* Ollama integration
* Prompt engineering
* Streaming responses
* Citation generation

### Phase 9

* Evaluation framework
* Retrieval benchmarks
* Performance analysis

### Phase 10

* FastAPI
* Docker
* CI/CD
* Production deployment

---

# Engineering Principles

This project follows the following software engineering practices:

* SOLID principles
* Separation of Concerns
* Dependency Injection
* Composition over Inheritance
* Strong typing
* Modular architecture
* Production-quality logging
* Unit testing
* Configuration-driven development

---

# Learning Objectives

This project is being developed as a learning exercise to gain a deeper understanding of modern RAG systems beyond high-level frameworks.

Key areas of focus include:

* Research paper processing
* Document understanding
* Retrieval system design
* Local LLM deployment
* Software architecture for AI applications
* Performance optimization
* Evaluation methodologies

---

# Project Status

The repository is under active development, with features being implemented incrementally. Each phase is designed to be independently testable and documented before moving to the next stage.

Contributions, suggestions, and discussions are always welcome.

---

## License

This project is intended for educational and research purposes.

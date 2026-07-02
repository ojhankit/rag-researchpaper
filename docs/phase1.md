# Phase 1 – Project Setup & Architecture Learnings

## Objective

The goal of Phase 1 was to build a strong foundation for a production-grade Local RAG system instead of a simple proof of concept. The emphasis was on clean architecture, maintainability, and scalability.

---

## Key Learnings

### 1. Plan the architecture before writing code

A well-defined architecture prevents tightly coupled code and makes future development easier. Identifying the major stages of the RAG pipeline beforehand helps separate responsibilities.

Planned pipeline:

```text
PDF
→ Ingestion
→ Cleaning
→ Chunking
→ Embeddings
→ Vector Database
→ Retrieval
→ LLM
→ Response
```

---

### 2. Organize code by responsibility

Instead of writing everything in a single script, organize the project into modules where each directory has one clear purpose.

Examples:

* `ingestion/` – document conversion
* `chunking/` – text chunk generation
* `retriever/` – search logic
* `llm/` – LLM interaction
* `utils/` – shared utilities

This improves readability, testing, and future maintenance.

---

### 3. Use modern Python practices

Throughout the project, follow modern Python standards:

* Python 3.12+
* `pathlib` instead of `os.path`
* Type hints
* Small reusable functions
* Dependency injection
* Google-style docstrings
* Avoid global state

These practices make the code easier to understand and maintain.

---

### 4. Manage dependencies with `uv`

`uv` provides:

* Fast package installation
* Virtual environment management
* Dependency locking
* Reproducible environments

This simplifies project setup compared to traditional `pip` workflows.

---

### 5. Centralize configuration

Avoid hardcoding paths, model names, or URLs.

Store configurable values in environment variables and access them through a settings module. This keeps the application flexible across development and production environments.

---

### 6. Prefer structured logging

Use Loguru instead of `print()`.

Benefits:

* Better debugging
* Log levels
* File logging
* Cleaner application output

Logging becomes especially valuable as the project grows.

---

### 7. Keep external caches inside the project

Create dedicated cache directories for downloaded models:

```text
.cache/
    huggingface/
    docling/
```

Benefits:

* Faster subsequent runs
* Cleaner project organization
* Easier reproducibility

---

### 8. Think in pipelines, not scripts

Instead of building large scripts, design each stage as an independent pipeline that performs one task and passes its output to the next stage.

This approach makes debugging and testing significantly easier.

---

## Engineering Principles Adopted

* Single Responsibility Principle (SRP)
* Separation of Concerns
* Composition over Inheritance
* Strong typing
* Modular design
* Testability
* Configuration over hardcoding

---

## Outcome

By the end of Phase 1, the project has:

* A scalable folder structure
* A reproducible Python environment
* Development tools configured
* Clear architectural direction
* A foundation ready for implementing the document ingestion pipeline

The next phase focuses on converting research papers into structured Markdown, metadata, figures, and tables using Docling.

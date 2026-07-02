from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Local RAG"

    ollama_url: str = "http://localhost:11434"

    qdrant_url: str = "http://localhost:6333"

    embedding_model: str = "nomic-embed-text"

    llm_model: str = "qwen3:8b"

    class Config:
        env_file = ".env"


settings = Settings()
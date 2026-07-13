from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class EmbeddingSettings(BaseModel):
    model: str = "nomic-embed-text"
    dimensions: int = 768
    batch_size: int = 64
    timeout: float = 60.0
    retries: int = 3


class OllamaSettings(BaseModel):
    base_url: str = "http://localhost:11434"


class QdrantSettings(BaseModel):
    url: str = "http://localhost:6333"


class LLMSettings(BaseModel):
    model: str = "qwen3:8b"


class Settings(BaseSettings):
    app_name: str = "Local RAG"

    embedding: EmbeddingSettings = EmbeddingSettings()
    ollama: OllamaSettings = OllamaSettings()
    qdrant: QdrantSettings = QdrantSettings()
    llm: LLMSettings = LLMSettings()

    raw_data_dir : str
    processed_dir : str

    hf_home: str
    docling_cache : str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
    )


settings = Settings()
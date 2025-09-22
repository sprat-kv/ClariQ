"""Centralized settings management for G-SIA."""

import os
from typing import Optional, List
from pathlib import Path
from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables once
load_dotenv()


class DatabaseSettings(BaseSettings):
    """Database configuration."""
    
    user: str = Field(..., env="DB_USER")
    password: str = Field(..., env="DB_PASSWORD") 
    host: str = Field("localhost", env="DB_HOST")
    port: str = Field("5432", env="DB_PORT")
    name: str = Field(..., env="DB_NAME")
    app_db_name: str = Field(..., env="DB_APP_DB_NAME")
    
    model_config = {"env_prefix": "DB_", "extra": "ignore"}


class QdrantSettings(BaseSettings):
    """Qdrant vector database configuration."""
    
    url: str = Field("http://localhost:6333", env="QDRANT_URL")
    api_key: Optional[str] = Field(None, env="QDRANT_API_KEY")
    collection_name: str = Field("policy_documents", env="QDRANT_COLLECTION")
    vector_size: int = Field(1536, env="QDRANT_VECTOR_SIZE")
    
    model_config = {"env_prefix": "QDRANT_", "extra": "ignore"}


class OpenAISettings(BaseSettings):
    """OpenAI API configuration."""
    
    api_key: str = Field(..., env="OPENAI_API_KEY")
    policy_model: str = Field("gpt-4.1", env="OPENAI_POLICY_MODEL")
    sql_model: str = Field("gpt-5-mini", env="OPENAI_SQL_MODEL")
    rewriter_model: str = Field("gpt-5-mini", env="OPENAI_REWRITER_MODEL")
    embedding_model: str = Field("text-embedding-ada-002", env="OPENAI_EMBEDDING_MODEL")
    
    model_config = {"env_prefix": "OPENAI_", "extra": "ignore"}


class AgentSettings(BaseSettings):
    """Agent-specific configuration."""
    
    # Chunking settings
    target_chunk_size: int = Field(800, env="CHUNK_TARGET_SIZE")
    max_chunk_size: int = Field(1200, env="CHUNK_MAX_SIZE")
    overlap_size: int = Field(100, env="CHUNK_OVERLAP_SIZE")
    
    # SQL Agent settings
    max_query_length: int = Field(2000, env="SQL_MAX_QUERY_LENGTH")
    allowed_tables: Optional[List[str]] = Field(None, env="SQL_ALLOWED_TABLES")
    
    # Policy Agent settings
    policy_score_threshold: float = Field(0.7, env="POLICY_SCORE_THRESHOLD")
    policy_search_limit: int = Field(8, env="POLICY_SEARCH_LIMIT")
    
    model_config = {"env_prefix": "AGENT_", "extra": "ignore"}


class Settings(BaseSettings):
    """Main application settings."""
    
    # Environment
    environment: str = Field("development", env="ENVIRONMENT")
    debug: bool = Field(False, env="DEBUG")
    
    # Paths
    project_root: Path = Field(default_factory=lambda: Path(__file__).parent.parent.parent.parent)
    policy_corpus_dir: str = Field("policy_corpus/output", env="POLICY_CORPUS_DIR")
    
    # Performance
    enable_caching: bool = Field(True, env="ENABLE_CACHING")
    cache_ttl: int = Field(3600, env="CACHE_TTL")  # 1 hour
    
    # Workflow
    enable_sql_execution: bool = Field(True, env="ENABLE_SQL_EXECUTION")
    enable_checkpoints: bool = Field(True, env="ENABLE_CHECKPOINTS")
    
    # Component settings
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    qdrant: QdrantSettings = Field(default_factory=QdrantSettings)
    openai: OpenAISettings = Field(default_factory=OpenAISettings)
    agents: AgentSettings = Field(default_factory=AgentSettings)
    
    model_config = {"env_file": ".env", "case_sensitive": False, "extra": "ignore"}


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()

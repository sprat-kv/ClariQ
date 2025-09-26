"""
Agent configuration classes for G-SIA.

This module defines configuration classes for all agents,
eliminating hardcoded values and providing type safety.
"""

from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from pathlib import Path


@dataclass
class BaseAgentConfig:
    """Base configuration for all agents."""
    
    # LLM Configuration
    model: str = "gpt-4.1"
    temperature: float = 0.0
    max_tokens: Optional[int] = None
    
    # Logging Configuration
    log_level: str = "INFO"
    enable_debug: bool = False
    
    # Common Settings
    timeout_seconds: int = 30
    retry_attempts: int = 3
    
    def __post_init__(self):
        """Validate configuration after initialization."""
        if self.temperature < 0.0 or self.temperature > 2.0:
            raise ValueError(f"Temperature must be between 0.0 and 2.0, got {self.temperature}")
        
        if self.timeout_seconds <= 0:
            raise ValueError(f"Timeout must be positive, got {self.timeout_seconds}")


@dataclass
class PolicyAgentConfig(BaseAgentConfig):
    """Configuration for Policy Agent."""
    
    # Model Configuration
    model: str = "gpt-4.1"
    temperature: float = 0.0
    
    # Vector Store Configuration
    collection_name: str = "policy_documents"
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: Optional[str] = None
    
    # Chunking Configuration
    target_chunk_size: int = 800
    max_chunk_size: int = 1200
    min_chunk_size: int = 200
    overlap_size: int = 100
    
    # Retrieval Configuration
    default_limit: int = 8
    default_score_threshold: float = 0.7
    
    # Policy Documents
    policy_documents_dir: str = "policy_corpus/output"
    
    def __post_init__(self):
        """Validate Policy Agent configuration."""
        super().__post_init__()
        
        if self.target_chunk_size <= 0:
            raise ValueError(f"Target chunk size must be positive, got {self.target_chunk_size}")
        
        if self.max_chunk_size < self.target_chunk_size:
            raise ValueError(f"Max chunk size ({self.max_chunk_size}) must be >= target chunk size ({self.target_chunk_size})")
        
        if self.overlap_size < 0:
            raise ValueError(f"Overlap size must be non-negative, got {self.overlap_size}")


@dataclass
class QueryRewriterConfig(BaseAgentConfig):
    """Configuration for Query Rewriter Agent."""
    
    # Model Configuration
    model: str = "gpt-5-mini"
    temperature: float = 0.1  # Slightly higher for creativity
    
    # Rewriting Configuration
    max_rewrite_attempts: int = 3
    confidence_threshold: float = 0.7
    
    # PII Detection
    enable_pii_detection: bool = True
    strict_mode: bool = True
    
    def __post_init__(self):
        """Validate Query Rewriter configuration."""
        super().__post_init__()
        
        if self.max_rewrite_attempts <= 0:
            raise ValueError(f"Max rewrite attempts must be positive, got {self.max_rewrite_attempts}")
        
        if not 0.0 <= self.confidence_threshold <= 1.0:
            raise ValueError(f"Confidence threshold must be between 0.0 and 1.0, got {self.confidence_threshold}")


@dataclass
class SQLAgentConfig(BaseAgentConfig):
    """Configuration for SQL Agent."""
    
    # Model Configuration
    model: str = "gpt-5-mini"
    temperature: float = 0.0
    
    # Query Configuration
    max_query_length: int = 2000
    max_result_rows: int = 1000
    allowed_tables: Optional[List[str]] = None
    
    # Security Configuration
    enable_security_validation: bool = True
    strict_sql_validation: bool = True
    
    # Database Configuration
    query_timeout_seconds: int = 30
    
    def __post_init__(self):
        """Validate SQL Agent configuration."""
        super().__post_init__()
        
        if self.max_query_length <= 0:
            raise ValueError(f"Max query length must be positive, got {self.max_query_length}")
        
        if self.max_result_rows <= 0:
            raise ValueError(f"Max result rows must be positive, got {self.max_result_rows}")


def load_agent_config(config_type: str, **overrides) -> BaseAgentConfig:
    """
    Load agent configuration with optional overrides.
    
    Args:
        config_type: Type of agent config ('policy', 'rewriter', 'sql')
        **overrides: Configuration overrides
        
    Returns:
        Configured agent instance
    """
    configs = {
        "policy": PolicyAgentConfig,
        "rewriter": QueryRewriterConfig, 
        "sql": SQLAgentConfig
    }
    
    if config_type not in configs:
        raise ValueError(f"Unknown config type: {config_type}. Available: {list(configs.keys())}")
    
    config_class = configs[config_type]
    return config_class(**overrides)


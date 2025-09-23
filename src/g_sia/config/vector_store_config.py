"""
Vector store configuration for G-SIA.

This module centralizes vector store configuration
for Qdrant and other vector databases.
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass
class VectorStoreConfig:
    """Vector store configuration with environment variable support."""
    
    # Qdrant Configuration
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: Optional[str] = None
    collection_name: str = "policy_documents"
    
    # Embedding Configuration
    embedding_model: str = "text-embedding-ada-002"
    vector_size: int = 1536
    distance_metric: str = "cosine"
    
    # Search Configuration
    default_limit: int = 8
    default_score_threshold: float = 0.7
    max_search_results: int = 50
    
    # Chunking Configuration
    target_chunk_size: int = 800
    max_chunk_size: int = 1200
    min_chunk_size: int = 200
    overlap_size: int = 100
    
    # Processing Configuration
    batch_size: int = 100
    enable_parallel_processing: bool = True
    max_workers: int = 4
    
    def __init__(self, **kwargs):
        """Initialize with environment variables as defaults."""
        # Qdrant settings
        self.qdrant_url = kwargs.get('qdrant_url', os.getenv('QDRANT_URL', 'http://localhost:6333'))
        self.qdrant_api_key = kwargs.get('qdrant_api_key', os.getenv('QDRANT_API_KEY'))
        self.collection_name = kwargs.get('collection_name', os.getenv('QDRANT_COLLECTION', 'policy_documents'))
        
        # Embedding settings
        self.embedding_model = kwargs.get('embedding_model', os.getenv('EMBEDDING_MODEL', 'text-embedding-ada-002'))
        self.vector_size = int(kwargs.get('vector_size', os.getenv('VECTOR_SIZE', '1536')))
        self.distance_metric = kwargs.get('distance_metric', os.getenv('DISTANCE_METRIC', 'cosine'))
        
        # Search settings
        self.default_limit = int(kwargs.get('default_limit', os.getenv('DEFAULT_SEARCH_LIMIT', '8')))
        self.default_score_threshold = float(kwargs.get('default_score_threshold', os.getenv('DEFAULT_SCORE_THRESHOLD', '0.7')))
        self.max_search_results = int(kwargs.get('max_search_results', os.getenv('MAX_SEARCH_RESULTS', '50')))
        
        # Chunking settings
        self.target_chunk_size = int(kwargs.get('target_chunk_size', os.getenv('TARGET_CHUNK_SIZE', '800')))
        self.max_chunk_size = int(kwargs.get('max_chunk_size', os.getenv('MAX_CHUNK_SIZE', '1200')))
        self.min_chunk_size = int(kwargs.get('min_chunk_size', os.getenv('MIN_CHUNK_SIZE', '200')))
        self.overlap_size = int(kwargs.get('overlap_size', os.getenv('OVERLAP_SIZE', '100')))
        
        # Processing settings
        self.batch_size = int(kwargs.get('batch_size', os.getenv('BATCH_SIZE', '100')))
        self.enable_parallel_processing = kwargs.get('enable_parallel_processing', 
                                                   os.getenv('ENABLE_PARALLEL_PROCESSING', 'true').lower() == 'true')
        self.max_workers = int(kwargs.get('max_workers', os.getenv('MAX_WORKERS', '4')))
        
        # Validate configuration
        self._validate()
    
    def _validate(self):
        """Validate configuration parameters."""
        if not self.qdrant_url:
            raise ValueError("Qdrant URL is required")
        
        if self.vector_size <= 0:
            raise ValueError(f"Vector size must be positive: {self.vector_size}")
        
        if not 0.0 <= self.default_score_threshold <= 1.0:
            raise ValueError(f"Score threshold must be between 0.0 and 1.0: {self.default_score_threshold}")
        
        if self.target_chunk_size <= 0:
            raise ValueError(f"Target chunk size must be positive: {self.target_chunk_size}")
        
        if self.max_chunk_size < self.target_chunk_size:
            raise ValueError(f"Max chunk size ({self.max_chunk_size}) must be >= target chunk size ({self.target_chunk_size})")
    
    def get_qdrant_config(self) -> Dict[str, Any]:
        """Get Qdrant client configuration."""
        config = {
            'url': self.qdrant_url,
            'collection_name': self.collection_name
        }
        
        if self.qdrant_api_key:
            config['api_key'] = self.qdrant_api_key
        
        return config
    
    def get_embedding_config(self) -> Dict[str, Any]:
        """Get embedding configuration."""
        return {
            'model': self.embedding_model,
            'vector_size': self.vector_size,
            'distance_metric': self.distance_metric
        }
    
    def get_chunking_config(self) -> Dict[str, Any]:
        """Get chunking configuration."""
        return {
            'target_chunk_size': self.target_chunk_size,
            'max_chunk_size': self.max_chunk_size,
            'min_chunk_size': self.min_chunk_size,
            'overlap_size': self.overlap_size
        }


# Global vector store configuration instance
VECTOR_STORE_CONFIG = VectorStoreConfig()

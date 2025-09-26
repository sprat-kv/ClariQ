"""
Database configuration for G-SIA.

This module centralizes database-related configuration
and connection parameters.
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass
class DatabaseConfig:
    """Database configuration with environment variable support."""
    
    # Connection Parameters
    host: str = "localhost"
    port: int = 5432
    database: str = "healthcare_db"
    user: str = "postgres"
    password: str = ""
    
    # Connection Pool Settings
    pool_size: int = 5
    max_overflow: int = 10
    pool_timeout: int = 30
    pool_recycle: int = 3600
    
    # Query Settings
    query_timeout: int = 30
    max_result_rows: int = 1000
    
    # Security Settings
    ssl_mode: str = "prefer"
    connect_args: Optional[Dict[str, Any]] = None
    
    def __init__(self, **kwargs):
        """Initialize with environment variables as defaults."""
        # Load from environment variables
        self.host = kwargs.get('host', os.getenv('DB_HOST', 'localhost'))
        self.port = int(kwargs.get('port', os.getenv('DB_PORT', '5432')))
        self.database = kwargs.get('database', os.getenv('DB_NAME', 'healthcare_db'))
        self.user = kwargs.get('user', os.getenv('DB_USER', 'postgres'))
        self.password = kwargs.get('password', os.getenv('DB_PASSWORD', ''))
        
        # Pool settings
        self.pool_size = kwargs.get('pool_size', int(os.getenv('DB_POOL_SIZE', '5')))
        self.max_overflow = kwargs.get('max_overflow', int(os.getenv('DB_MAX_OVERFLOW', '10')))
        self.pool_timeout = kwargs.get('pool_timeout', int(os.getenv('DB_POOL_TIMEOUT', '30')))
        self.pool_recycle = kwargs.get('pool_recycle', int(os.getenv('DB_POOL_RECYCLE', '3600')))
        
        # Query settings
        self.query_timeout = kwargs.get('query_timeout', int(os.getenv('DB_QUERY_TIMEOUT', '30')))
        self.max_result_rows = kwargs.get('max_result_rows', int(os.getenv('DB_MAX_RESULT_ROWS', '1000')))
        
        # Security settings
        self.ssl_mode = kwargs.get('ssl_mode', os.getenv('DB_SSL_MODE', 'prefer'))
        self.connect_args = kwargs.get('connect_args', {})
        
        # Validate required parameters
        self._validate()
    
    def _validate(self):
        """Validate configuration parameters."""
        if not self.database:
            raise ValueError("Database name is required")
        
        if not self.user:
            raise ValueError("Database user is required")
        
        if self.port <= 0 or self.port > 65535:
            raise ValueError(f"Invalid port number: {self.port}")
        
        if self.pool_size <= 0:
            raise ValueError(f"Pool size must be positive: {self.pool_size}")
    
    def get_connection_string(self) -> str:
        """Get SQLAlchemy connection string."""
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    def get_engine_kwargs(self) -> Dict[str, Any]:
        """Get SQLAlchemy engine keyword arguments."""
        return {
            'pool_size': self.pool_size,
            'max_overflow': self.max_overflow,
            'pool_timeout': self.pool_timeout,
            'pool_recycle': self.pool_recycle,
            'connect_args': self.connect_args
        }


# Global database configuration instance
DATABASE_CONFIG = DatabaseConfig()


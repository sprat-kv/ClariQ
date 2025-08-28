"""Storage interfaces for G-SIA."""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional


class VectorStoreInterface(ABC):
    """Interface for vector storage systems."""
    
    @abstractmethod
    def add_chunks(self, chunks: List[Any], batch_size: int = 100) -> bool:
        """Add chunks to vector store."""
        pass
    
    @abstractmethod
    def search_similar(
        self,
        query: str,
        limit: int = 10,
        score_threshold: float = 0.7,
        filter_conditions: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar content."""
        pass
    
    @abstractmethod
    def get_collection_info(self) -> Dict[str, Any]:
        """Get collection information."""
        pass


class DatabaseInterface(ABC):
    """Interface for database operations."""
    
    @abstractmethod
    def test_connection(self) -> bool:
        """Test database connectivity."""
        pass
    
    @abstractmethod
    def execute_safe_query(self, query: str, params: Optional[Any] = None) -> Dict[str, Any]:
        """Execute query safely."""
        pass
    
    @abstractmethod
    def get_table_info(self) -> Dict[str, Any]:
        """Get database schema information."""
        pass




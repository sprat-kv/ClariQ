"""
High-performance agent manager with singleton pattern and connection pooling.

This module provides optimized agent instances with shared connections
and caching to eliminate redundant initializations and improve performance.
"""

import time
from typing import Optional, Dict, Any
from functools import lru_cache
import threading

# Lazy imports to avoid circular dependencies
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..agents.policy_agent import PolicyAgent
    from ..agents.query_rewriter import QueryRewriter  
    from ..agents.sql_agent import SQLAgent
from ..core.database import get_database_manager
from ..config import get_settings, get_logger
from ..utils.performance import timer

logger = get_logger(__name__)

# Thread-safe singleton instances
_agent_lock = threading.Lock()
_agent_instances = {}


class OptimizedAgentManager:
    """
    High-performance agent manager with connection pooling and caching.
    """
    
    def __init__(self):
        """Initialize the agent manager."""
        self.settings = get_settings()
        self._policy_agent = None
        self._query_rewriter = None
        self._sql_agent = None
        self._db_manager = None
        self._initialization_lock = threading.Lock()
    
    @property
    @timer
    def policy_agent(self) -> "PolicyAgent":
        """Get cached policy agent instance."""
        if self._policy_agent is None:
            with self._initialization_lock:
                if self._policy_agent is None:  # Double-check locking
                    logger.info("Initializing singleton policy agent...")
                    from ..agents.policy_agent import PolicyAgent
                    self._policy_agent = PolicyAgent()
                    # Initialize vector store once
                    if not self._policy_agent.is_ready():
                        logger.info("Initializing policy agent vector store...")
                        self._policy_agent.initialize_vector_store()
        return self._policy_agent
    
    @property
    @timer
    def query_rewriter(self) -> "QueryRewriter":
        """Get cached query rewriter instance."""
        if self._query_rewriter is None:
            with self._initialization_lock:
                if self._query_rewriter is None:  # Double-check locking
                    logger.info("Initializing singleton query rewriter...")
                    from ..agents.query_rewriter import QueryRewriter
                    self._query_rewriter = QueryRewriter()
        return self._query_rewriter
    
    @property
    @timer
    def sql_agent(self) -> Optional["SQLAgent"]:
        """Get cached SQL agent instance."""
        if not self.settings.enable_sql_execution:
            return None
            
        if self._sql_agent is None:
            with self._initialization_lock:
                if self._sql_agent is None:  # Double-check locking
                    logger.info("Initializing singleton SQL agent...")
                    from ..agents.sql_agent import SQLAgent
                    self._sql_agent = SQLAgent()
        return self._sql_agent
    
    @property
    @timer
    def db_manager(self):
        """Get cached database manager instance."""
        if not self.settings.enable_sql_execution:
            return None
            
        if self._db_manager is None:
            with self._initialization_lock:
                if self._db_manager is None:  # Double-check locking
                    self._db_manager = get_database_manager()
        return self._db_manager
    
    def check_readiness(self) -> Dict[str, bool]:
        """Check readiness of all agents."""
        readiness = {}
        
        try:
            readiness["policy_agent"] = self.policy_agent.is_ready()
        except Exception as e:
            logger.error(f"Policy Agent readiness check failed: {e}")
            readiness["policy_agent"] = False
        
        readiness["query_rewriter"] = True  # Always ready
        
        if self.sql_agent and self.db_manager:
            try:
                readiness["sql_agent"] = self.db_manager.test_connection()
            except Exception as e:
                logger.error(f"SQL Agent readiness check failed: {e}")
                readiness["sql_agent"] = False
        else:
            readiness["sql_agent"] = False
        
        readiness["system_ready"] = all(readiness.values())
        return readiness
    
    def warm_up(self) -> Dict[str, Any]:
        """Warm up all agents and connections."""
        logger.info("Warming up agent manager...")
        
        start_time = time.time()
        
        # Pre-initialize all agents
        _ = self.policy_agent
        _ = self.query_rewriter
        _ = self.sql_agent
        _ = self.db_manager
        
        # Check readiness
        readiness = self.check_readiness()
        
        warm_up_time = time.time() - start_time
        
        logger.info(f"Agent manager warmed up in {warm_up_time:.2f}s")
        
        return {
            "warm_up_time": warm_up_time,
            "readiness": readiness,
            "agents_initialized": {
                "policy_agent": self._policy_agent is not None,
                "query_rewriter": self._query_rewriter is not None,
                "sql_agent": self._sql_agent is not None,
                "db_manager": self._db_manager is not None
            }
        }


@lru_cache()
def get_agent_manager() -> OptimizedAgentManager:
    """Get singleton agent manager instance."""
    return OptimizedAgentManager()

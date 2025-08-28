"""
GovAI Secure Intelligence Assistant (G-SIA)

A compliance-aware AI chatbot for secure, policy-driven access to healthcare data.
"""

from .config import setup_logging, get_settings, get_logger
from .agents import PolicyAgent, QueryRewriter, SQLAgent
from .workflow import OptimizedLangGraphOrchestrator
from .core import DatabaseManager, QdrantPolicyVectorStore

# Setup logging on import
setup_logging()

__version__ = "0.1.0"
__all__ = [
    "PolicyAgent",
    "QueryRewriter", 
    "SQLAgent",
    "OptimizedLangGraphOrchestrator",
    "DatabaseManager",
    "QdrantPolicyVectorStore",
    "setup_logging",
    "get_settings",
    "get_logger"
]

"""Agent interfaces for G-SIA."""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from dataclasses import dataclass


@dataclass
class PolicyVerdict:
    """Policy analysis result."""
    verdict: str  # ALLOW, REWRITE, BLOCK
    reasoning: str
    confidence_score: float
    violated_policies: List[str]
    compliance_requirements: List[str]
    risk_level: str
    applicable_regulations: List[str]


@dataclass
class RewriteResult:
    """Query rewrite result."""
    success: bool
    rewritten_query: Optional[str]
    rewrite_strategy: str
    compliance_rationale: str
    confidence_score: float
    error: Optional[str] = None


@dataclass
class SQLResult:
    """SQL execution result."""
    success: bool
    generated_sql: Optional[str]
    data: List[Dict[str, Any]]
    row_count: int
    security_validation: Dict[str, Any]
    warnings: List[str]
    error: Optional[str] = None


class PolicyAgentInterface(ABC):
    """Interface for policy compliance agents."""
    
    @abstractmethod
    def get_policy_verdict(self, query: str, **kwargs) -> PolicyVerdict:
        """Analyze query for policy compliance."""
        pass
    
    @abstractmethod
    def is_ready(self) -> bool:
        """Check if agent is ready for processing."""
        pass


class QueryRewriterInterface(ABC):
    """Interface for query rewriting agents."""
    
    @abstractmethod
    def rewrite_query(
        self,
        original_query: str,
        violated_policies: List[str],
        compliance_requirements: List[str],
        suggested_modifications: str = ""
    ) -> RewriteResult:
        """Rewrite non-compliant query."""
        pass


class SQLAgentInterface(ABC):
    """Interface for SQL generation and execution agents."""
    
    @abstractmethod
    def process_query(self, natural_language_query: str) -> SQLResult:
        """Process natural language query to SQL execution."""
        pass
    
    @abstractmethod
    def generate_sql(self, query: str) -> Dict[str, Any]:
        """Generate SQL from natural language."""
        pass
    
    @abstractmethod
    def execute_sql(self, sql_query: str) -> Dict[str, Any]:
        """Execute SQL query safely."""
        pass




"""Workflow interfaces for G-SIA."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class WorkflowNodeInterface(ABC):
    """Interface for workflow nodes."""
    
    @abstractmethod
    def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the workflow node."""
        pass
    
    @abstractmethod
    def check_readiness(self) -> bool:
        """Check if node is ready for execution."""
        pass


class WorkflowOrchestratorInterface(ABC):
    """Interface for workflow orchestrators."""
    
    @abstractmethod
    def process_query(
        self,
        user_query: str,
        workflow_id: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Process query through workflow."""
        pass
    
    @abstractmethod
    def check_system_readiness(self) -> Dict[str, bool]:
        """Check system readiness."""
        pass




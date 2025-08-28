"""G-SIA Workflow package."""

from .optimized_orchestrator import OptimizedLangGraphOrchestrator, create_optimized_orchestrator
from .optimized_state import OptimizedWorkflowState, WorkflowStatus, PolicyVerdict, create_optimized_initial_state
from .optimized_nodes import OptimizedWorkflowNodes

# Aliases for backward compatibility
LangGraphOrchestrator = OptimizedLangGraphOrchestrator
WorkflowState = OptimizedWorkflowState
create_initial_state = create_optimized_initial_state
WorkflowNodes = OptimizedWorkflowNodes

__all__ = [
    "OptimizedLangGraphOrchestrator",
    "create_optimized_orchestrator",
    "OptimizedWorkflowState",
    "WorkflowStatus",
    "PolicyVerdict",
    "create_optimized_initial_state",
    "OptimizedWorkflowNodes",
    # Backward compatibility aliases
    "LangGraphOrchestrator",
    "WorkflowState",
    "create_initial_state",
    "WorkflowNodes"
]

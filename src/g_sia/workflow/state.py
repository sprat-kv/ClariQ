"""
Optimized state management for LangGraph workflow with minimal copying.

This module provides efficient state operations that minimize memory allocation
and copying overhead while maintaining thread safety.
"""

from typing import Dict, Any, List, Optional, TypedDict
from datetime import datetime
from enum import Enum
import uuid

from ..config import get_logger

logger = get_logger(__name__)


class WorkflowStatus(Enum):
    """Status of the workflow processing."""
    INITIALIZED = "initialized"
    POLICY_CHECK = "policy_check"
    POLICY_COMPLETE = "policy_complete"
    REWRITING = "rewriting"
    REWRITE_COMPLETE = "rewrite_complete"
    SQL_GENERATION = "sql_generation"
    SQL_EXECUTION = "sql_execution"
    AUDIT_LOGGING = "audit_logging"
    COMPLETED = "completed"
    FAILED = "failed"


class PolicyVerdict(Enum):
    """Policy verdict types."""
    ALLOW = "ALLOW"
    REWRITE = "REWRITE"
    BLOCK = "BLOCK"


class WorkflowState(TypedDict):
    """
    Optimized state structure with minimal overhead.
    
    Reduced from the original WorkflowState to only essential fields
    for better performance.
    """
    # Core fields (always present)
    workflow_id: str
    original_query: str
    status: str
    start_time: datetime
    agent_trail: List[str]
    success: bool
    warnings: List[str]
    
    # Optional fields (only populated when needed)
    policy_verdict: Optional[str]
    policy_confidence: Optional[float]
    rewritten_query: Optional[str]
    generated_sql: Optional[str]
    data_returned: Optional[List[Dict[str, Any]]]
    row_count: Optional[int]
    final_response: Optional[Dict[str, Any]]
    error_message: Optional[str]
    processing_time: Optional[float]
    audit_log_id: Optional[str]
    
    # Metadata (for extensibility)
    metadata: Dict[str, Any]


def create_initial_state(
    original_query: str,
    workflow_id: Optional[str] = None
) -> WorkflowState:
    """
    Create an optimized initial workflow state with minimal overhead.
    """
    if workflow_id is None:
        workflow_id = str(uuid.uuid4())
    
    return WorkflowState(
        # Core fields
        workflow_id=workflow_id,
        original_query=original_query,
        status=WorkflowStatus.INITIALIZED.value,
        start_time=datetime.now(),
        agent_trail=[],
        success=False,
        warnings=[],
        
        # Optional fields (None initially)
        policy_verdict=None,
        policy_confidence=None,
        rewritten_query=None,
        generated_sql=None,
        data_returned=None,
        row_count=None,
        final_response=None,
        error_message=None,
        processing_time=None,
        audit_log_id=None,
        
        # Metadata
        metadata={}
    )


def update_state_status(
    state: WorkflowState,
    new_status: WorkflowStatus,
    agent_name: Optional[str] = None
) -> WorkflowState:
    """
    Optimized state update with minimal copying.
    
    Modifies state in-place where safe for better performance.
    """
    # Update status in-place
    state["status"] = new_status.value
    
    # Add agent to trail efficiently
    if agent_name and agent_name not in state["agent_trail"]:
        state["agent_trail"].append(agent_name)
    
    return state


def add_warning(state: WorkflowState, warning: str) -> WorkflowState:
    """
    Add warning with minimal overhead.
    """
    state["warnings"].append(warning)
    return state


def set_error(state: WorkflowState, error_message: str) -> WorkflowState:
    """
    Set error state efficiently.
    """
    state["status"] = WorkflowStatus.FAILED.value
    state["success"] = False
    state["error_message"] = error_message
    
    # Calculate processing time efficiently
    if state["start_time"]:
        state["processing_time"] = (datetime.now() - state["start_time"]).total_seconds()
    
    return state


def finalize_state_optimized(state: OptimizedWorkflowState, success: bool = True) -> OptimizedWorkflowState:
    """
    Finalize state with minimal overhead.
    """
    state["status"] = WorkflowStatus.COMPLETED.value if success else WorkflowStatus.FAILED.value
    state["success"] = success
    
    # Calculate processing time efficiently
    if state["start_time"]:
        state["processing_time"] = (datetime.now() - state["start_time"]).total_seconds()
    
    return state


def get_state_summary_optimized(state: OptimizedWorkflowState) -> Dict[str, Any]:
    """
    Get optimized state summary for logging.
    """
    return {
        "workflow_id": state["workflow_id"],
        "status": state["status"],
        "agent_trail": state["agent_trail"],
        "policy_verdict": state["policy_verdict"],
        "has_rewritten_query": bool(state["rewritten_query"]),
        "has_sql": bool(state["generated_sql"]),
        "has_data": bool(state["data_returned"]),
        "success": state["success"],
        "error": state["error_message"],
        "warnings_count": len(state["warnings"]),
        "processing_time": state["processing_time"]
    }
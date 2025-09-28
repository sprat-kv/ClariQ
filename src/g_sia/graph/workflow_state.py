"""
Workflow state management for G-SIA LangGraph orchestration.

Defines the essential state structure that flows through the workflow,
keeping it minimal and focused on production needs.
"""

import json
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum


class WorkflowStatus(Enum):
    """Workflow processing status."""
    STARTED = "started"
    POLICY_CHECK = "policy_check"
    REWRITING = "rewriting"
    SQL_EXECUTION = "sql_execution"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    FAILED = "failed"


class PolicyVerdict(Enum):
    """Policy compliance verdicts."""
    ALLOW = "ALLOW"
    REWRITE = "REWRITE"
    BLOCK = "BLOCK"


@dataclass
class WorkflowState:
    """
    Essential workflow state for G-SIA query processing.
    
    Contains only the necessary fields for tracking query processing
    through policy check, rewriting, and SQL execution.
    """
    # Core fields
    query: str
    workflow_id: str
    status: WorkflowStatus = WorkflowStatus.STARTED
    start_time: datetime = field(default_factory=datetime.now)
    
    # Policy results
    verdict: Optional[str] = None
    reasoning: Optional[str] = None
    risk_level: Optional[str] = None
    violated_policies: Optional[List[str]] = None
    applicable_regulations: Optional[List[str]] = None
    compliance_requirements: Optional[List[str]] = None

    # Rewrite results
    rewritten_query: Optional[str] = None
    rewrite_strategy: Optional[str] = None

    # SQL results
    sql_query: Optional[str] = None
    data: Optional[List[Dict[str, Any]]] = None
    row_count: int = 0

    # Summary results
    summary: Optional[Dict[str, Any]] = None
    summary_success: bool = False
    summary_error: Optional[str] = None
    summary_model: Optional[str] = None

    # Visualization results
    should_visualize: bool = False
    visualization_type: Optional[str] = None
    visualization_reason: Optional[str] = None
    visualization_data: Optional[Dict[str, Any]] = None
    visualization_error: Optional[str] = None
    
    # Completion
    success: bool = False
    error: Optional[str] = None
    processing_time: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert state to dictionary for LangGraph compatibility."""
        return {
            "query": self.query,
            "workflow_id": self.workflow_id,
            "status": self.status.value,
            "start_time": self.start_time,
            "verdict": self.verdict,
            "reasoning": self.reasoning,
            "risk_level": self.risk_level,
            "violated_policies": self.violated_policies,
            "applicable_regulations": self.applicable_regulations,
            "compliance_requirements": self.compliance_requirements,
            "rewritten_query": self.rewritten_query,
            "rewrite_strategy": self.rewrite_strategy,
            "sql_query": self.sql_query,
            "data": self.data,
            "row_count": self.row_count,
            "success": self.success,
            "error": self.error,
            "processing_time": self.processing_time,
            "summary": self.summary,
            "summary_success": self.summary_success,
            "summary_error": self.summary_error,
            "summary_model": self.summary_model,
            "should_visualize": self.should_visualize,
            "visualization_type": self.visualization_type,
            "visualization_reason": self.visualization_reason,
            "visualization_data": self.visualization_data,
            "visualization_error": self.visualization_error,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'WorkflowState':
        """Create state from dictionary."""
        summary_data = data.get("summary")
        parsed_summary: Optional[Dict[str, Any]] = None

        if isinstance(summary_data, dict):
            parsed_summary = summary_data
        elif isinstance(summary_data, str) and summary_data.strip():
            try:
                parsed_summary = json.loads(summary_data)
            except Exception:
                parsed_summary = None

        return cls(
            query=data["query"],
            workflow_id=data["workflow_id"],
            status=WorkflowStatus(data.get("status", "started")),
            start_time=data.get("start_time", datetime.now()),
            verdict=data.get("verdict"),
            reasoning=data.get("reasoning"),
            risk_level=data.get("risk_level"),
            violated_policies=data.get("violated_policies"),
            applicable_regulations=data.get("applicable_regulations"),
            compliance_requirements=data.get("compliance_requirements"),
            rewritten_query=data.get("rewritten_query"),
            rewrite_strategy=data.get("rewrite_strategy"),
            sql_query=data.get("sql_query"),
            data=data.get("data"),
            row_count=data.get("row_count", 0),
            success=data.get("success", False),
            error=data.get("error"),
            processing_time=data.get("processing_time"),
            summary=parsed_summary,
            summary_success=data.get("summary_success", False),
            summary_error=data.get("summary_error"),
            summary_model=data.get("summary_model"),
            should_visualize=data.get("should_visualize", False),
            visualization_type=data.get("visualization_type"),
            visualization_reason=data.get("visualization_reason"),
            visualization_data=data.get("visualization_data"),
            visualization_error=data.get("visualization_error"),
        )
    
    def update_status(self, status: WorkflowStatus, error: Optional[str] = None):
        """Update workflow status."""
        self.status = status
        if error:
            self.error = error
            self.success = False
    
    def finalize(self, success: bool = True):
        """Finalize the workflow state."""
        self.success = success
        self.status = WorkflowStatus.COMPLETED if success else WorkflowStatus.FAILED
        self.processing_time = (datetime.now() - self.start_time).total_seconds()

    def to_summary_context(self) -> Dict[str, Any]:
        """Prepare context dictionary for response summarisation."""
        return {
            "query": self.query,
            "verdict": self.verdict,
            "reasoning": self.reasoning,
            "risk_level": self.risk_level,
            "violated_policies": self.violated_policies,
            "applicable_regulations": self.applicable_regulations,
            "compliance_requirements": self.compliance_requirements,
            "rewritten_query": self.rewritten_query,
            "rewrite_strategy": self.rewrite_strategy,
            "sql_query": self.sql_query,
            "row_count": self.row_count,
            "data": self.data,
            "should_visualize": self.should_visualize,
            "visualization_type": self.visualization_type,
            "visualization_reason": self.visualization_reason,
            "visualization_data": self.visualization_data,
        }


def create_workflow_state(query: str, workflow_id: Optional[str] = None) -> WorkflowState:
    """
    Create initial workflow state for a query.
    
    Args:
        query: User query to process
        workflow_id: Optional workflow ID (generated if not provided)
        
    Returns:
        Initial workflow state
    """
    if not workflow_id:
        import uuid
        workflow_id = str(uuid.uuid4())[:8]  # Short ID for readability
    
    return WorkflowState(query=query, workflow_id=workflow_id)


def format_result(state: WorkflowState) -> Dict[str, Any]:
    """
    Format workflow state into a standardized result.
    
    Args:
        state: Final workflow state
        
    Returns:
        Formatted result dictionary
    """
    result = {
        "success": state.success,
        "workflow_id": state.workflow_id,
        "status": state.status.value,
        "query": state.query,
        "verdict": state.verdict,
        "processing_time": state.processing_time
    }
    
    # Add policy information
    if state.reasoning:
        result["reasoning"] = state.reasoning
    if state.risk_level:
        result["risk_level"] = state.risk_level
    if state.violated_policies:
        result["violated_policies"] = state.violated_policies
    if state.applicable_regulations:
        result["applicable_regulations"] = state.applicable_regulations
    if state.compliance_requirements:
        result["compliance_requirements"] = state.compliance_requirements

    # Add rewrite information if applicable
    if state.rewritten_query:
        result["rewritten_query"] = state.rewritten_query
        result["rewrite_strategy"] = state.rewrite_strategy
    
    # Add SQL information if applicable
    if state.sql_query:
        result["sql_query"] = state.sql_query
        result["row_count"] = state.row_count
        result["data"] = state.data

    if state.summary:
        result["summary"] = state.summary
        result["summary_success"] = state.summary_success
        if state.summary_error:
            result["summary_error"] = state.summary_error
        if state.summary_model:
            result["summary_model"] = state.summary_model

    # Add visualization information if applicable
    if state.should_visualize:
        result["should_visualize"] = state.should_visualize
        result["visualization_type"] = state.visualization_type
        result["visualization_reason"] = state.visualization_reason
        if state.visualization_data:
            result["visualization_data"] = state.visualization_data
        if state.visualization_error:
            result["visualization_error"] = state.visualization_error

    # Add error if applicable
    if state.error:
        result["error"] = state.error
    
    return result
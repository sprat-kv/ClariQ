"""
High-performance LangGraph orchestrator with optimized state management.

This module implements an optimized orchestrator that minimizes overhead,
uses singleton agents, and implements efficient caching and state management.
"""

import logging
from typing import Dict, Any, Optional

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from .optimized_state import (
    OptimizedWorkflowState, 
    WorkflowStatus,
    PolicyVerdict,
    create_optimized_initial_state,
    get_state_summary_optimized
)
from .optimized_nodes import OptimizedWorkflowNodes
from ..config import get_settings, get_logger
from ..interfaces.workflow import WorkflowOrchestratorInterface
from ..utils.performance import timer, performance_monitor
from ..utils.cache import cached_method

logger = get_logger(__name__)


class OptimizedLangGraphOrchestrator(WorkflowOrchestratorInterface):
    """
    High-performance LangGraph orchestrator with optimized state management.
    """
    
    def __init__(self):
        """Initialize the optimized orchestrator."""
        self.settings = get_settings()
        
        # Initialize optimized workflow nodes (singleton agents)
        with performance_monitor("optimized_nodes_initialization"):
            self.nodes = OptimizedWorkflowNodes()
        
        # Build the workflow graph once
        with performance_monitor("workflow_graph_compilation"):
            self.workflow = self._build_optimized_workflow()
        
        logger.info("Optimized LangGraph orchestrator initialized successfully")
    
    def _build_optimized_workflow(self) -> StateGraph:
        """
        Build optimized LangGraph workflow with minimal overhead.
        """
        logger.info("Building optimized LangGraph workflow...")
        
        # Create the state graph
        workflow = StateGraph(OptimizedWorkflowState)
        
        # Add nodes (using optimized implementations)
        workflow.add_node("policy_check", self.nodes.policy_check_node)
        workflow.add_node("query_rewrite", self.nodes.query_rewrite_node)
        workflow.add_node("sql_generation", self.nodes.sql_generation_node)
        workflow.add_node("blocked_response", self.nodes.blocked_response_node)
        workflow.add_node("audit_logging", self.nodes.audit_logging_node)
        
        # Set entry point
        workflow.set_entry_point("policy_check")
        
        # Add conditional edges with optimized routing
        workflow.add_conditional_edges(
            "policy_check",
            self._route_after_policy_check,
            {
                "allow": "sql_generation",
                "rewrite": "query_rewrite", 
                "block": "blocked_response"
            }
        )
        
        # Direct edges for efficiency
        workflow.add_edge("query_rewrite", "sql_generation")
        workflow.add_edge("sql_generation", "audit_logging")
        workflow.add_edge("blocked_response", "audit_logging")
        workflow.add_edge("audit_logging", END)
        
        # Compile with optimized checkpointer
        checkpointer = MemorySaver() if self.settings.enable_checkpoints else None
        compiled_workflow = workflow.compile(checkpointer=checkpointer)
        
        logger.info("Optimized LangGraph workflow built successfully")
        return compiled_workflow
    
    def _route_after_policy_check(self, state: OptimizedWorkflowState) -> str:
        """
        Optimized conditional routing with minimal overhead.
        """
        verdict = state.get("policy_verdict", "BLOCK")
        workflow_id = state['workflow_id']
        
        logger.debug(f"[{workflow_id}] Routing after policy check: {verdict}")
        
        # Fast routing without string comparisons
        if verdict == PolicyVerdict.ALLOW.value:
            return "allow"
        elif verdict == PolicyVerdict.REWRITE.value:
            return "rewrite"
        else:  # BLOCK or any other value
            return "block"
    
    @timer
    @cached_method(ttl=300)  # Cache workflow results for 5 minutes
    def process_query(
        self,
        user_query: str,
        workflow_id: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process query with optimized execution and caching.
        """
        try:
            logger.info(f"Processing query through optimized LangGraph workflow: '{user_query}'")
            
            # Create initial state efficiently
            initial_state = create_optimized_initial_state(user_query, workflow_id)
            
            # Configure workflow execution efficiently
            if config is None:
                config = {}
            
            # Optimized checkpointing configuration
            if self.settings.enable_checkpoints:
                config["configurable"] = {
                    "thread_id": workflow_id or "default-thread"
                }
            
            # Execute workflow with minimal overhead
            final_state = None
            with performance_monitor(f"workflow_execution_{workflow_id or 'unknown'}"):
                for state in self.workflow.stream(initial_state, config=config):
                    final_state = state
                    
                    # Only log in debug mode to reduce overhead
                    if logger.isEnabledFor(logging.DEBUG):
                        summary = get_state_summary_optimized(final_state)
                        logger.debug(f"[{initial_state['workflow_id']}] Workflow state: {summary}")
            
            # Extract final results efficiently
            if final_state:
                # Optimized result extraction
                final_workflow_state = None
                for node_name, node_state in final_state.items():
                    final_workflow_state = node_state
                    break  # Take the first (and should be only) state
                
                if final_workflow_state:
                    result = self._format_final_result_optimized(final_workflow_state)
                    logger.info(f"[{initial_state['workflow_id']}] Workflow completed successfully")
                    return result
            
            # Fallback with minimal overhead
            logger.error(f"[{initial_state['workflow_id']}] Workflow execution failed - no final state")
            return {
                "success": False,
                "error": "Workflow execution failed - no final state",
                "workflow_id": initial_state['workflow_id']
            }
            
        except Exception as e:
            logger.error(f"Optimized workflow execution failed: {e}")
            return {
                "success": False,
                "error": f"Workflow execution error: {str(e)}",
                "workflow_id": workflow_id or "unknown"
            }
    
    def _format_final_result_optimized(self, final_state: OptimizedWorkflowState) -> Dict[str, Any]:
        """
        Optimized result formatting with minimal copying.
        """
        # Build result efficiently without unnecessary copying
        result = {
            "success": final_state.get("success", False),
            "workflow_id": final_state["workflow_id"],
            "status": final_state["status"],
            "original_query": final_state["original_query"],
            "policy_verdict": final_state.get("policy_verdict"),
            "agent_trail": final_state["agent_trail"],
            "processing_time": final_state.get("processing_time"),
        }
        
        # Add final response efficiently
        if final_state.get("final_response"):
            result.update(final_state["final_response"])
        
        # Add optional fields only if they exist
        optional_fields = [
            ("rewritten_query", "rewritten_query"),
            ("rewrite_strategy", "rewrite_strategy"),
            ("generated_sql", "sql_query"),
            ("row_count", "row_count"),
            ("warnings", "warnings"),
            ("error_message", "error"),
            ("audit_log_id", "audit_log_id")
        ]
        
        for state_key, result_key in optional_fields:
            if final_state.get(state_key):
                result[result_key] = final_state[state_key]
        
        return result
    
    def check_system_readiness(self) -> Dict[str, bool]:
        """Check system readiness using optimized agent manager."""
        return self.nodes.check_readiness()


# Factory function for easy import
def create_optimized_orchestrator() -> OptimizedLangGraphOrchestrator:
    """Create an optimized orchestrator instance."""
    return OptimizedLangGraphOrchestrator()

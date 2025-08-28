"""
High-performance workflow nodes for G-SIA with optimized state management.

This module implements optimized workflow nodes that minimize state copying,
use singleton agents, and implement efficient caching strategies.
"""

from typing import Dict, Any
import asyncio

from .optimized_state import (
    OptimizedWorkflowState, 
    WorkflowStatus, 
    PolicyVerdict,
    update_state_status_optimized, 
    add_warning_optimized, 
    set_error_optimized,
    finalize_state_optimized
)
from ..core.agent_manager import get_agent_manager
from ..config import get_settings, get_logger
from ..utils.performance import timer
from ..utils.cache import cached_method

logger = get_logger(__name__)


class OptimizedWorkflowNodes:
    """
    High-performance workflow nodes with optimized state management and caching.
    """
    
    def __init__(self):
        """Initialize optimized workflow nodes."""
        self.settings = get_settings()
        self.agent_manager = get_agent_manager()
        
        # Warm up agents during initialization
        logger.info("Warming up agent manager...")
        warm_up_result = self.agent_manager.warm_up()
        logger.info(f"Agent warm-up completed in {warm_up_result['warm_up_time']:.2f}s")
    
    @timer
    def policy_check_node(self, state: OptimizedWorkflowState) -> OptimizedWorkflowState:
        """
        Optimized Policy Agent node with minimal state copying.
        """
        workflow_id = state['workflow_id']
        logger.info(f"[{workflow_id}] Policy check node executing")
        
        try:
            # Update state efficiently (in-place where possible)
            state = update_state_status_optimized(
                state, 
                WorkflowStatus.POLICY_CHECK, 
                "policy_agent"
            )
            
            # Use singleton policy agent
            policy_result = self.agent_manager.policy_agent.get_policy_verdict(state["original_query"])
            
            if not policy_result:
                return set_error_optimized(state, "Policy agent failed to respond")
            
            # Efficient state update - modify in place where safe
            state["policy_verdict"] = policy_result.verdict
            state["policy_reasoning"] = policy_result.reasoning
            state["policy_confidence"] = policy_result.confidence_score
            state["violated_policies"] = policy_result.violated_policies
            state["compliance_requirements"] = policy_result.compliance_requirements
            state["risk_level"] = policy_result.risk_level
            state["applicable_regulations"] = policy_result.applicable_regulations
            
            # Update status to complete
            state = update_state_status_optimized(
                state,
                WorkflowStatus.POLICY_COMPLETE,
                "policy_agent"
            )
            
            logger.info(f"[{workflow_id}] Policy verdict: {state['policy_verdict']} (confidence: {state['policy_confidence']})")
            
            return state
            
        except Exception as e:
            logger.error(f"[{workflow_id}] Policy check node failed: {e}")
            return set_error_optimized(state, f"Policy check failed: {str(e)}")
    
    @timer
    def query_rewrite_node(self, state: OptimizedWorkflowState) -> OptimizedWorkflowState:
        """
        Optimized Query Rewriter node with efficient processing.
        """
        workflow_id = state['workflow_id']
        logger.info(f"[{workflow_id}] Query rewrite node executing")
        
        try:
            # Update state efficiently
            state = update_state_status_optimized(
                state,
                WorkflowStatus.REWRITING,
                "query_rewriter"
            )
            
            # Use singleton query rewriter
            rewrite_result = self.agent_manager.query_rewriter.rewrite_query(
                state["original_query"],
                state.get("violated_policies", []),
                state.get("compliance_requirements", []),
                state.get("policy_reasoning", "")
            )
            
            if not rewrite_result.get("success", False):
                return set_error_optimized(state, f"Query rewriting failed: {rewrite_result.get('error', 'Unknown error')}")
            
            # Efficient state updates
            state["rewritten_query"] = rewrite_result["rewritten_query"]
            state["rewrite_strategy"] = rewrite_result.get("rewrite_strategy", "")
            state["rewrite_reasoning"] = rewrite_result.get("compliance_rationale", "")
            state["rewrite_confidence"] = rewrite_result.get("confidence_score", 0.0)
            
            # Re-check policy compliance efficiently
            logger.info(f"[{workflow_id}] Re-checking policy compliance of rewritten query...")
            
            rewrite_policy_check = self.agent_manager.policy_agent.get_policy_verdict(state["rewritten_query"])
            
            if rewrite_policy_check and rewrite_policy_check.verdict == "BLOCK":
                return set_error_optimized(state, 
                    f"Rewritten query still violates policies: {rewrite_policy_check.reasoning}")
            
            # Update status to complete
            state = update_state_status_optimized(
                state,
                WorkflowStatus.REWRITE_COMPLETE,
                "query_rewriter"
            )
            
            logger.info(f"[{workflow_id}] Query rewritten and validated: '{state['rewritten_query'][:100]}...'")
            
            return state
            
        except Exception as e:
            logger.error(f"[{workflow_id}] Query rewrite node failed: {e}")
            return set_error_optimized(state, f"Query rewriting failed: {str(e)}")
    
    @timer
    def sql_generation_node(self, state: OptimizedWorkflowState) -> OptimizedWorkflowState:
        """
        Optimized SQL Agent node with connection pooling.
        """
        workflow_id = state['workflow_id']
        logger.info(f"[{workflow_id}] SQL generation node executing")
        
        try:
            # Check if SQL execution is enabled
            if not self.settings.enable_sql_execution or not self.agent_manager.sql_agent:
                # Efficient response creation
                state["final_response"] = {
                    "status": "policy_check_only",
                    "verdict": state["policy_verdict"],
                    "message": "SQL execution disabled - query passed policy check",
                    "original_query": state["original_query"]
                }
                if state.get("rewritten_query"):
                    state["final_response"]["rewritten_query"] = state["rewritten_query"]
                    state["final_response"]["rewrite_strategy"] = state.get("rewrite_strategy", "")
                
                return finalize_state_optimized(state, success=True)
            
            # Update state efficiently
            state = update_state_status_optimized(
                state,
                WorkflowStatus.SQL_GENERATION,
                "sql_agent"
            )
            
            # Determine which query to use
            query_to_process = state.get("rewritten_query") or state["original_query"]
            
            # Use singleton SQL agent with connection pooling
            sql_result = self.agent_manager.sql_agent.process_query(query_to_process)
            
            if not sql_result.get("success", False):
                return set_error_optimized(state, f"SQL processing failed: {sql_result.get('error', 'Unknown error')}")
            
            # Efficient state updates
            state["generated_sql"] = sql_result.get("generated_sql", "")
            state["sql_security_validation"] = sql_result.get("security_validation", {})
            state["execution_result"] = sql_result.get("execution_result", {})
            state["data_returned"] = sql_result.get("data", [])
            state["row_count"] = sql_result.get("row_count", 0)
            
            # Add SQL warnings efficiently
            if sql_result.get("warnings"):
                for warning in sql_result["warnings"]:
                    state = add_warning_optimized(state, warning)
            
            # Create final response efficiently
            state["final_response"] = {
                "status": "success",
                "verdict": state["policy_verdict"],
                "data": state["data_returned"],
                "row_count": state["row_count"],
                "sql_query": state["generated_sql"],
                "original_query": state["original_query"],
                "compliance_info": {
                    "policy_confidence": state.get("policy_confidence", 0),
                    "risk_level": state.get("risk_level", "UNKNOWN"),
                    "applicable_regulations": state.get("applicable_regulations", [])
                }
            }
            
            # Add rewrite information if applicable
            if state.get("rewritten_query"):
                state["final_response"]["rewritten_query"] = state["rewritten_query"]
                state["final_response"]["rewrite_strategy"] = state.get("rewrite_strategy", "")
            
            # Update status to complete
            state = update_state_status_optimized(
                state,
                WorkflowStatus.SQL_EXECUTION,
                "sql_agent"
            )
            
            logger.info(f"[{workflow_id}] SQL executed successfully: {state['row_count']} rows returned")
            
            return finalize_state_optimized(state, success=True)
            
        except Exception as e:
            logger.error(f"[{workflow_id}] SQL generation node failed: {e}")
            return set_error_optimized(state, f"SQL processing failed: {str(e)}")
    
    @timer
    def blocked_response_node(self, state: OptimizedWorkflowState) -> OptimizedWorkflowState:
        """
        Optimized blocked response node.
        """
        workflow_id = state['workflow_id']
        logger.info(f"[{workflow_id}] Blocked response node executing")
        
        try:
            # Create blocked response efficiently
            state["final_response"] = {
                "status": "blocked",
                "verdict": "BLOCK",
                "reasoning": state.get("policy_reasoning", "Query violates compliance policies"),
                "violated_policies": state.get("violated_policies", []),
                "risk_level": state.get("risk_level", "HIGH"),
                "confidence": state.get("policy_confidence", 1.0),
                "original_query": state["original_query"]
            }
            
            logger.info(f"[{workflow_id}] Query blocked - Risk level: {state.get('risk_level', 'HIGH')}")
            
            return finalize_state_optimized(state, success=True)  # Successful blocking is still success
            
        except Exception as e:
            logger.error(f"[{workflow_id}] Blocked response node failed: {e}")
            return set_error_optimized(state, f"Failed to create blocked response: {str(e)}")
    
    @timer
    def audit_logging_node(self, state: OptimizedWorkflowState) -> OptimizedWorkflowState:
        """
        Optimized audit logging node with efficient database operations.
        """
        workflow_id = state['workflow_id']
        logger.info(f"[{workflow_id}] Audit logging node executing")
        
        try:
            # Update state efficiently
            state = update_state_status_optimized(
                state,
                WorkflowStatus.AUDIT_LOGGING,
                "audit_logger"
            )
            
            # Create audit log entry efficiently
            audit_entry = {
                "workflow_id": workflow_id,
                "timestamp": state["start_time"].isoformat(),
                "user_query": state["original_query"],
                "policy_verdict": state.get("policy_verdict"),
                "rewritten_query": state.get("rewritten_query"),
                "executed_sql": state.get("generated_sql"),
                "response_status": state.get("final_response", {}).get("status"),
                "row_count": state.get("row_count", 0),
                "processing_time": state.get("processing_time"),
                "agent_trail": state["agent_trail"],
                "warnings": state["warnings"],
                "success": state["success"],
                "error": state.get("error_message")
            }
            
            # Efficient database logging with connection pooling
            if self.agent_manager.db_manager:
                try:
                    # Use prepared statement for better performance
                    insert_sql = """
                        INSERT INTO audit_logs (
                            timestamp, user_query, policy_verdict, rewritten_query,
                            executed_sql, response, trace_id
                        ) VALUES (
                            CURRENT_TIMESTAMP, %s, %s, %s, %s, %s, %s
                        ) RETURNING id
                    """
                    
                    # Efficient parameter binding
                    params = [
                        state["original_query"],
                        state.get("policy_verdict"),
                        state.get("rewritten_query"),
                        state.get("generated_sql"),
                        str(state.get("final_response", {})),
                        workflow_id
                    ]
                    
                    audit_result = self.agent_manager.db_manager.execute_safe_query(insert_sql, params)
                    
                    if audit_result.get("success") and audit_result.get("data"):
                        audit_log_id = audit_result["data"][0]["id"]
                        logger.info(f"[{workflow_id}] Audit log created with ID: {audit_log_id}")
                        state["audit_log_id"] = str(audit_log_id)
                    else:
                        logger.warning(f"[{workflow_id}] Failed to create database audit log")
                        
                except Exception as db_error:
                    logger.warning(f"[{workflow_id}] Database audit logging failed: {db_error}")
            
            # Always log to application logs (efficient)
            logger.info(f"[{workflow_id}] AUDIT: {audit_entry}")
            
            logger.info(f"[{workflow_id}] Audit logging completed")
            
            return state
            
        except Exception as e:
            logger.error(f"[{workflow_id}] Audit logging node failed: {e}")
            # Don't fail the entire workflow for audit logging issues
            return add_warning_optimized(state, f"Audit logging failed: {str(e)}")
    
    def check_readiness(self) -> Dict[str, bool]:
        """Check readiness using the agent manager."""
        return self.agent_manager.check_readiness()

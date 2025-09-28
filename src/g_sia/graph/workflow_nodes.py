"""
Workflow nodes for G-SIA LangGraph orchestration.

Implements clean, focused nodes that handle specific steps in the
query processing workflow using the simplified agents.
"""

import json
import sys
import logging
from pathlib import Path
from typing import Dict, Any, Optional

# Add src directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from g_sia.graph.workflow_state import WorkflowState, WorkflowStatus, PolicyVerdict
from g_sia.agents.policy_agent_simple import PolicyAgent
from g_sia.agents.query_rewriter_simple import QueryRewriter
from g_sia.agents.sql_agent_simple import SQLAgent
from g_sia.agents.response_formatter import ResponseFormatter

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WorkflowNodes:
    """
    Clean workflow nodes for G-SIA query processing.
    
    Each node handles one specific step with minimal complexity
    and clear error handling.
    """
    
    def __init__(
        self,
        qdrant_url: str = "http://localhost:6333",
        collection_name: str = "policy_documents",
        enable_sql: bool = True
    ):
        """
        Initialize workflow nodes with agents.
        
        Args:
            qdrant_url: Qdrant server URL
            collection_name: Policy documents collection name
            enable_sql: Whether to enable SQL execution
        """
        self.enable_sql = enable_sql
        
        try:
            # Initialize agents
            self.policy_agent = PolicyAgent(
                qdrant_url=qdrant_url,
                collection_name=collection_name
            )
            self.query_rewriter = QueryRewriter()
            
            if enable_sql:
                self.sql_agent = SQLAgent()
            else:
                self.sql_agent = None

            self.response_formatter = ResponseFormatter()
            
            logger.info("Workflow nodes initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize workflow nodes: {e}")
            raise
    
    def policy_check_node(self, state_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Policy compliance check node.
        
        Args:
            state_dict: Current workflow state as dictionary
            
        Returns:
            Updated workflow state dictionary
        """
        state = WorkflowState.from_dict(state_dict)
        logger.info(f"[{state.workflow_id}] Running policy check for: '{state.query}'")
        
        try:
            state.update_status(WorkflowStatus.POLICY_CHECK)
            
            # Get policy verdict
            result = self.policy_agent.get_policy_verdict(state.query)
            
            # Update state with results
            state.verdict = result.get("verdict", "BLOCK")
            state.reasoning = result.get("reasoning", "")
            state.risk_level = result.get("risk_level", "HIGH")
            state.violated_policies = result.get("violated_policies")
            state.applicable_regulations = result.get("applicable_regulations")
            state.compliance_requirements = result.get("compliance_requirements")
            
            logger.info(f"[{state.workflow_id}] Policy verdict: {state.verdict}")
            
            return state.to_dict()
            
        except Exception as e:
            logger.error(f"[{state.workflow_id}] Policy check failed: {e}")
            state.update_status(WorkflowStatus.FAILED, str(e))
            return state.to_dict()
    
    def query_rewrite_node(self, state_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Query rewriting node.
        
        Args:
            state_dict: Current workflow state as dictionary
            
        Returns:
            Updated workflow state dictionary
        """
        state = WorkflowState.from_dict(state_dict)
        logger.info(f"[{state.workflow_id}] Rewriting query: '{state.query}'")
        
        try:
            state.update_status(WorkflowStatus.REWRITING)
            
            # Rewrite the query
            result = self.query_rewriter.rewrite_query(
                state.query,
                violations=[state.reasoning] if state.reasoning else [],
                requirements=["HIPAA", "GDPR", "CCPA"]
            )
            
            if not result.get("success"):
                raise Exception(result.get("error", "Query rewriting failed"))
            
            # Update state with rewrite results
            state.rewritten_query = result["rewritten_query"]
            state.rewrite_strategy = result.get("rewrite_strategy", "")
            
            # Re-check policy compliance of rewritten query
            policy_result = self.policy_agent.get_policy_verdict(state.rewritten_query)
            
            if policy_result.get("verdict") == "BLOCK":
                raise Exception(f"Rewritten query still blocked: {policy_result.get('reasoning')}")
            
            # Update verdict to ALLOW since rewrite passed
            state.verdict = "ALLOW"
            
            logger.info(f"[{state.workflow_id}] Query rewritten successfully")
            
            return state.to_dict()
            
        except Exception as e:
            logger.error(f"[{state.workflow_id}] Query rewrite failed: {e}")
            state.update_status(WorkflowStatus.FAILED, str(e))
            return state.to_dict()
    
    def sql_execution_node(self, state_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        SQL generation and execution node.
        
        Args:
            state_dict: Current workflow state as dictionary
            
        Returns:
            Updated workflow state dictionary
        """
        state = WorkflowState.from_dict(state_dict)
        query_to_use = state.rewritten_query or state.query
        
        logger.info(f"[{state.workflow_id}] Executing SQL for: '{query_to_use}'")
        
        try:
            state.update_status(WorkflowStatus.SQL_EXECUTION)
            
            # Check if SQL execution is enabled
            if not self.enable_sql or not self.sql_agent:
                state.finalize(success=True)
                logger.info(f"[{state.workflow_id}] SQL execution disabled - returning policy check result")
                return state.to_dict()
            
            # Process query through SQL agent
            result = self.sql_agent.process_query(query_to_use)
            
            if not result.get("success"):
                raise Exception(result.get("error", "SQL execution failed"))
            
            # Update state with SQL results
            state.sql_query = result.get("generated_sql", "")
            state.data = result.get("data", [])
            state.row_count = result.get("row_count", 0)

            state.finalize(success=True)
            
            logger.info(f"[{state.workflow_id}] SQL executed successfully: {state.row_count} rows")
            
            return state.to_dict()
            
        except Exception as e:
            logger.error(f"[{state.workflow_id}] SQL execution failed: {e}")
            state.update_status(WorkflowStatus.FAILED, str(e))
            return state.to_dict()
    
    def response_format_node(self, state_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Generate analyst-style summary with visualization support for the workflow outcome."""
        state = WorkflowState.from_dict(state_dict)
        logger.info(f"[{state.workflow_id}] Formatting analytic summary with visualization detection")

        def attempt_summary_generation() -> Dict[str, Any]:
            summary_context = state.to_summary_context()
            return self.response_formatter.format_response(summary_context)

        try:
            result = attempt_summary_generation()
            summary_json = self._parse_summary(result.get("summary"))

            if summary_json is None:
                logger.warning(f"[{state.workflow_id}] Summary parse failed, retrying once")
                result = attempt_summary_generation()
                summary_json = self._parse_summary(result.get("summary"))

            if summary_json is None:
                raise ValueError("Response formatter did not return valid JSON summary")

            # Update summary fields
            state.summary = summary_json
            state.summary_success = result.get("success", False)
            state.summary_error = result.get("error")
            state.summary_model = result.get("model_used")

            # Update visualization fields if present
            if result.get("should_visualize"):
                state.should_visualize = result.get("should_visualize", False)
                state.visualization_type = result.get("visualization_type")
                state.visualization_reason = result.get("visualization_reason")
                state.visualization_data = result.get("visualization_data")
                state.visualization_error = result.get("visualization_error")

                logger.info(f"[{state.workflow_id}] Visualization recommended: {state.visualization_type}")

            return state.to_dict()

        except Exception as e:
            logger.error(f"[{state.workflow_id}] Failed to format summary: {e}")
            state.summary = None
            state.summary_success = False
            state.summary_error = str(e)
            return state.to_dict()

    @staticmethod
    def _parse_summary(summary: Any) -> Optional[Dict[str, Any]]:
        if isinstance(summary, dict):
            return summary
        if isinstance(summary, str) and summary.strip():
            try:
                return json.loads(summary)
            except Exception:
                return None
        return None
    
    def blocked_response_node(self, state_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle blocked queries.
        
        Args:
            state_dict: Current workflow state as dictionary
            
        Returns:
            Updated workflow state dictionary with blocked response
        """
        state = WorkflowState.from_dict(state_dict)
        logger.info(f"[{state.workflow_id}] Query blocked: {state.reasoning}")
        
        state.update_status(WorkflowStatus.BLOCKED)
        state.finalize(success=True)  # Successful blocking is still success
        
        return state.to_dict()
    
    def check_readiness(self) -> Dict[str, bool]:
        """
        Check if all components are ready.
        
        Returns:
            Readiness status for each component
        """
        readiness = {}
        
        try:
            # Check policy agent
            readiness["policy_agent"] = self.policy_agent.is_ready()
        except:
            readiness["policy_agent"] = False
        
        # Query rewriter is always ready (no external dependencies)
        readiness["query_rewriter"] = True
        
        try:
            # Check SQL agent if enabled
            if self.sql_agent:
                readiness["sql_agent"] = self.sql_agent.test_connection()
            else:
                readiness["sql_agent"] = False
        except:
            readiness["sql_agent"] = False
        
        readiness["system_ready"] = all(readiness.values())
        
        return readiness
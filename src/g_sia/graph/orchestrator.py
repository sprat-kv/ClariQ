"""
LangGraph orchestrator for G-SIA multi-agent workflow.

Provides clean, production-ready orchestration of policy checking,
query rewriting, and SQL execution using LangGraph.
"""

import sys
import logging
from typing import Dict, Any, Optional
from pathlib import Path

from langgraph.graph import StateGraph, END

# Add src directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from g_sia.graph.workflow_state import (
    WorkflowState, 
    WorkflowStatus,
    PolicyVerdict,
    create_workflow_state,
    format_result
)
from g_sia.graph.workflow_nodes import WorkflowNodes

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GSIAOrchestrator:
    """
    Clean LangGraph orchestrator for G-SIA query processing.
    
    Handles the complete workflow from policy check through SQL execution
    with minimal complexity and clear error handling.
    """
    
    def __init__(
        self,
        qdrant_url: str = "http://localhost:6333",
        collection_name: str = "policy_documents",
        enable_sql: bool = True
    ):
        """
        Initialize the orchestrator.
        
        Args:
            qdrant_url: Qdrant server URL for policy documents
            collection_name: Policy documents collection name
            enable_sql: Whether to enable SQL execution
        """
        self.enable_sql = enable_sql
        
        # Initialize workflow nodes
        self.nodes = WorkflowNodes(
            qdrant_url=qdrant_url,
            collection_name=collection_name,
            enable_sql=enable_sql
        )
        
        # Build the workflow
        self.workflow = self._build_workflow()
        
        logger.info("G-SIA orchestrator initialized successfully")
    
    def _build_workflow(self) -> StateGraph:
        """
        Build the LangGraph workflow.
        
        Returns:
            Compiled workflow graph
        """
        logger.info("Building LangGraph workflow...")
        
        # Create workflow graph
        workflow = StateGraph(dict)  # Use dict instead of complex TypedDict
        
        # Add nodes
        workflow.add_node("policy_check", self.nodes.policy_check_node)
        workflow.add_node("query_rewrite", self.nodes.query_rewrite_node)
        workflow.add_node("sql_execution", self.nodes.sql_execution_node)
        workflow.add_node("blocked_response", self.nodes.blocked_response_node)
        workflow.add_node("response_format", self.nodes.response_format_node)
        
        # Set entry point
        workflow.set_entry_point("policy_check")
        
        # Add conditional routing after policy check
        workflow.add_conditional_edges(
            "policy_check",
            self._route_after_policy,
            {
                "allow": "sql_execution",
                "rewrite": "query_rewrite",
                "block": "blocked_response"
            }
        )
        
        # Route from query rewrite to SQL execution
        workflow.add_edge("query_rewrite", "sql_execution")

        workflow.add_edge("sql_execution", "response_format")
        workflow.add_edge("blocked_response", "response_format")

        workflow.add_edge("response_format", END)
        
        compiled_workflow = workflow.compile()
        
        logger.info("LangGraph workflow built successfully")
        return compiled_workflow
    
    def _route_after_policy(self, state: Dict[str, Any]) -> str:
        """
        Route after policy check based on verdict.
        
        Args:
            state: Current workflow state
            
        Returns:
            Next node to route to
        """
        verdict = state.get("verdict", "BLOCK")
        
        if verdict == PolicyVerdict.ALLOW.value:
            return "allow"
        elif verdict == PolicyVerdict.REWRITE.value:
            return "rewrite"
        else:
            return "block"
    
    def process_query(
        self, 
        query: str, 
        workflow_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process a user query through the complete workflow.
        
        Args:
            query: User's natural language query
            workflow_id: Optional workflow ID for tracking
            
        Returns:
            Complete processing result
        """
        try:
            logger.info(f"Processing query: '{query}'")
            
            # Create initial state
            initial_state = create_workflow_state(query, workflow_id)
            
            # Execute workflow
            final_state_dict = None
            for state in self.workflow.stream(initial_state.to_dict()):
                final_state_dict = state
            
            if not final_state_dict:
                return {
                    "success": False,
                    "error": "Workflow execution failed - no final state",
                    "workflow_id": initial_state.workflow_id
                }
            
            # Extract the final state from the last node
            # LangGraph returns {node_name: state} format
            final_node_state = None
            for node_name, node_state in final_state_dict.items():
                final_node_state = node_state
                break
            
            if not final_node_state:
                return {
                    "success": False,
                    "error": "Could not extract final state",
                    "workflow_id": initial_state.workflow_id
                }
            
            # Convert back to WorkflowState and format result
            final_state = WorkflowState.from_dict(final_node_state)
            result = format_result(final_state)
            
            logger.info(f"[{final_state.workflow_id}] Workflow completed: {result['status']}")
            
            return result
            
        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            return {
                "success": False,
                "error": f"Workflow execution error: {str(e)}",
                "workflow_id": workflow_id or "unknown"
            }
    
    def check_system_readiness(self) -> Dict[str, bool]:
        """
        Check if the orchestrator is ready for processing.
        
        Returns:
            System readiness status
        """
        return self.nodes.check_readiness()
    
    def get_workflow_info(self) -> Dict[str, Any]:
        """
        Get information about the workflow configuration.
        
        Returns:
            Workflow configuration information
        """
        return {
            "sql_enabled": self.enable_sql,
            "nodes": [
                "policy_check",
                "query_rewrite",
                "sql_execution",
                "blocked_response",
                "response_format",
            ],
            "routing": {
                "ALLOW": "sql_execution -> response_format",
                "REWRITE": "query_rewrite -> sql_execution -> response_format",
                "BLOCK": "blocked_response -> response_format",
            }
        }


def main():
    """Test the orchestrator."""
    try:
        # Initialize orchestrator
        orchestrator = GSIAOrchestrator(enable_sql=True)
        
        # Check system readiness
        readiness = orchestrator.check_system_readiness()
        print("🚀 G-SIA Orchestrator Test")
        print("=" * 40)
        print(f"System Ready: {'✅' if readiness['system_ready'] else '❌'}")
        
        for component, ready in readiness.items():
            if component != "system_ready":
                print(f"  {component}: {'✅' if ready else '❌'}")
        
        # Show workflow info
        info = orchestrator.get_workflow_info()
        print(f"\n📊 Workflow Configuration:")
        print(f"  SQL Enabled: {info['sql_enabled']}")
        print(f"  Nodes: {len(info['nodes'])}")
        
        # Test queries
        test_queries = [
            "How many patients have diabetes?",
            "Show me John Doe's personal information",
            "What are the most common conditions?"
        ]
        
        print(f"\n🧪 Testing Workflow:")
        print("=" * 40)
        
        for i, query in enumerate(test_queries, 1):
            print(f"\nTest {i}: {query}")
            print("-" * 30)
            
            result = orchestrator.process_query(query)
            
            print(f"Success: {result.get('success')}")
            print(f"Status: {result.get('status')}")
            print(f"Verdict: {result.get('verdict')}")
            
            if result.get('rewritten_query'):
                print(f"Rewritten: {result['rewritten_query'][:50]}...")
            
            if result.get('row_count') is not None:
                print(f"Rows: {result['row_count']}")
            
            if result.get('error'):
                print(f"Error: {result['error']}")
            
            processing_time = result.get('processing_time')
            if processing_time is not None:
                print(f"Time: {processing_time:.2f}s")
            else:
                print("Time: N/A")
    
    except Exception as e:
        print(f"❌ Test failed: {e}")


if __name__ == "__main__":
    main()

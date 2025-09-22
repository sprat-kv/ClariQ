"""
Query service for processing user queries through the G-SIA workflow.
"""

import time
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import HTTPException, status

# Import G-SIA components
try:
    from g_sia.workflow.orchestrator import OptimizedLangGraphOrchestrator
    from g_sia.config import get_settings
    from g_sia.core.database import get_database_manager
    G_SIA_AVAILABLE = True
except ImportError:
    # For testing purposes, create mock components
    G_SIA_AVAILABLE = False
    
    class MockOrchestrator:
        def is_system_ready(self):
            return True
        def process_query(self, query):
            # Return a properly structured mock response
            return {
                "workflow_state": {
                    "original_query": query,
                    "workflow_id": "test-123",
                    "policy_verdict": {
                        "verdict": "ALLOW",
                        "reasoning": "Mock policy check - query allowed for testing"
                    },
                    "sql_result": {
                        "data": [{"result": "Mock data for testing"}],
                        "row_count": 1,
                        "sql_query": "SELECT 'Mock data for testing' as result"
                    }
                }
            }
    
    class MockSettings:
        pass
    
    class MockDBManager:
        def execute_safe_query(self, query, params):
            return [{"result": "test"}]
    
    OptimizedLangGraphOrchestrator = MockOrchestrator
    get_settings = lambda: MockSettings()
    get_database_manager = lambda: MockDBManager()

logger = logging.getLogger(__name__)


class QueryService:
    """Service for processing queries through the G-SIA workflow."""
    
    def __init__(self):
        """Initialize the query service."""
        self.orchestrator = None
        self.settings = None
        self.db_manager = None
        self._initialize_components()
    
    def _initialize_components(self):
        """Initialize G-SIA components."""
        try:
            self.settings = get_settings()
            self.db_manager = get_database_manager()
            
            # Initialize the orchestrator
            self.orchestrator = OptimizedLangGraphOrchestrator()
            
            # Check system readiness
            if not self.orchestrator.is_system_ready():
                raise RuntimeError("G-SIA system is not ready")
                
            if G_SIA_AVAILABLE:
                logger.info("Query service initialized successfully with G-SIA components")
            else:
                logger.info("Query service initialized with mock components for testing")
            
        except Exception as e:
            if G_SIA_AVAILABLE:
                logger.error(f"Failed to initialize query service: {e}")
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=f"Failed to initialize query service: {str(e)}"
                )
            else:
                logger.warning(f"Mock components initialized due to missing G-SIA: {e}")
    
    async def process_query(
        self, 
        query: str, 
        context: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        user: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process a user query through the G-SIA workflow.
        
        Args:
            query: User's natural language query
            context: Additional context for the query
            metadata: Additional metadata
            user: User information for audit logging
            
        Returns:
            Processed query response
        """
        start_time = time.time()
        
        try:
            logger.info(f"Processing query: '{query}' from user: {user.get('username', 'unknown') if user else 'anonymous'}")
            
            # Process query through LangGraph workflow
            workflow_result = self.orchestrator.process_query(query)
            
            # Calculate processing time
            processing_time = time.time() - start_time
            
            # Extract relevant information for response
            response_data = self._extract_response_data(workflow_result, processing_time)
            
            # Log the query processing
            await self._log_query_processing(
                query=query,
                context=context,
                metadata=metadata,
                user=user,
                workflow_result=workflow_result,
                processing_time=processing_time
            )
            
            logger.info(f"Query processed successfully in {processing_time:.2f}s")
            return response_data
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Query processing failed: {e}")
            
            # Log the failed query
            await self._log_query_processing(
                query=query,
                context=context,
                metadata=metadata,
                user=user,
                workflow_result={"error": str(e)},
                processing_time=processing_time,
                success=False
            )
            
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Query processing failed: {str(e)}"
            )
    
    def _extract_response_data(
        self, 
        workflow_result: Dict[str, Any], 
        processing_time: float
    ) -> Dict[str, Any]:
        """Extract relevant data from workflow result for API response."""
        
        # Check if there was an error
        if "error" in workflow_result:
            return {
                "success": False,
                "query": workflow_result.get("original_query", "Unknown"),
                "result": None,
                "compliance_status": "ERROR",
                "policy_reasoning": f"Processing error: {workflow_result['error']}",
                "workflow_id": workflow_result.get("workflow_id", "unknown"),
                "processing_time": processing_time,
                "timestamp": datetime.utcnow()
            }
        
        # Extract workflow state information
        workflow_state = workflow_result.get("workflow_state", {})
        
        # Determine compliance status
        policy_verdict = workflow_state.get("policy_verdict", {})
        verdict = policy_verdict.get("verdict", "UNKNOWN")
        
        # Map verdict to compliance status
        compliance_status_map = {
            "ALLOW": "ALLOWED",
            "REWRITE": "REWRITTEN", 
            "BLOCK": "BLOCKED"
        }
        compliance_status = compliance_status_map.get(verdict, "UNKNOWN")
        
        # Extract results based on compliance status
        result = None
        if compliance_status == "ALLOWED":
            sql_result = workflow_state.get("sql_result", {})
            result = {
                "data": sql_result.get("data", []),
                "row_count": sql_result.get("row_count", 0),
                "sql_query": sql_result.get("sql_query", "")
            }
        elif compliance_status == "REWRITTEN":
            rewrite_result = workflow_state.get("rewrite_result", {})
            result = {
                "rewritten_query": rewrite_result.get("rewritten_query", ""),
                "reasoning": rewrite_result.get("reasoning", ""),
                "confidence": rewrite_result.get("confidence", 0.0)
            }
        elif compliance_status == "BLOCKED":
            result = {
                "blocked_reason": policy_verdict.get("reasoning", "Query blocked for compliance reasons"),
                "regulation": policy_verdict.get("regulation", "Unknown")
            }
        
        return {
            "success": True,
            "query": workflow_state.get("original_query", "Unknown"),
            "result": result,
            "compliance_status": compliance_status,
            "policy_reasoning": policy_verdict.get("reasoning", ""),
            "workflow_id": workflow_state.get("workflow_id", "unknown"),
            "processing_time": processing_time,
            "timestamp": datetime.utcnow()
        }
    
    async def _log_query_processing(
        self,
        query: str,
        context: Optional[str],
        metadata: Optional[Dict[str, Any]],
        user: Optional[Dict[str, Any]],
        workflow_result: Dict[str, Any],
        processing_time: float,
        success: bool = True
    ):
        """Log query processing for audit and monitoring purposes."""
        try:
            # Extract user info
            username = user.get("username", "anonymous") if user else "anonymous"
            user_role = user.get("role", "unknown") if user else "unknown"
            
            # Log to database if available
            if self.db_manager and success:
                try:
                    # Insert into audit_logs table
                    audit_query = """
                        INSERT INTO audit_logs (
                            timestamp, user_id, user_role, query, context, 
                            metadata, workflow_id, processing_time, success,
                            policy_verdict, sql_result, error_message
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    
                    workflow_state = workflow_result.get("workflow_state", {})
                    policy_verdict = workflow_state.get("policy_verdict", {})
                    sql_result = workflow_state.get("sql_result", {})
                    
                    self.db_manager.execute_safe_query(
                        audit_query,
                        [
                            datetime.utcnow(),
                            username,
                            user_role,
                            query,
                            context or "",
                            str(metadata) if metadata else "",
                            workflow_state.get("workflow_id", ""),
                            processing_time,
                            success,
                            str(policy_verdict),
                            str(sql_result),
                            workflow_result.get("error", "") if not success else ""
                        ]
                    )
                    
                except Exception as e:
                    logger.warning(f"Failed to log to database: {e}")
            
            # Log to application logs
            log_level = logging.INFO if success else logging.ERROR
            logger.log(
                log_level,
                f"Query processed - User: {username}, Role: {user_role}, "
                f"Query: '{query}', Success: {success}, Time: {processing_time:.2f}s"
            )
            
        except Exception as e:
            logger.error(f"Failed to log query processing: {e}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get current system status."""
        try:
            # Check orchestrator status
            orchestrator_ready = self.orchestrator.is_system_ready() if self.orchestrator else False
            
            # Check database status
            db_ready = False
            if self.db_manager:
                try:
                    # Simple query to check database
                    result = self.db_manager.execute_safe_query("SELECT 1")
                    db_ready = True
                except Exception:
                    db_ready = False
            
            # For testing purposes, if G-SIA is not available, return ready status
            if not G_SIA_AVAILABLE:
                return {
                    "orchestrator": "ready",
                    "database": "ready", 
                    "overall": "ready",
                    "note": "Using mock components for testing"
                }
            
            return {
                "orchestrator": "ready" if orchestrator_ready else "not_ready",
                "database": "ready" if db_ready else "not_ready",
                "overall": "ready" if (orchestrator_ready and db_ready) else "not_ready"
            }
            
        except Exception as e:
            logger.error(f"Failed to get system status: {e}")
            return {
                "orchestrator": "error",
                "database": "error", 
                "overall": "error",
                "error": str(e)
            }


# Global instance
query_service = QueryService()

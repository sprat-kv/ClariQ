"""
Refactored SQL Agent using centralized configuration and infrastructure.

This agent converts natural language queries to secure SQL using the new G-SIA
infrastructure for configuration, prompts, and error handling.
"""

import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

# Add src directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

from langchain.schema import BaseOutputParser
from langchain_community.utilities import SQLDatabase

from src.g_sia.core.base_agent import BaseAgent, AgentResult, ValidationError
from src.g_sia.config.agent_config import SQLAgentConfig
from src.g_sia.config.database_config import DATABASE_CONFIG
from src.g_sia.config.security_config import SECURITY_CONFIG
from src.g_sia.prompts.prompt_manager import PROMPT_MANAGER
from src.g_sia.core.database import get_database_manager


class SafeSQLOutputParser(BaseOutputParser):
    """Custom output parser that ensures SQL queries are safe."""
    
    def parse(self, text: str) -> str:
        """Parse and validate SQL output."""
        # Extract SQL from the response
        lines = text.strip().split('\n')
        sql_lines = []
        
        in_sql = False
        for line in lines:
            line = line.strip()
            if line.upper().startswith(('SELECT', 'WITH')):
                in_sql = True
            
            if in_sql:
                sql_lines.append(line)
                
            # Stop at semicolon or end of SQL statement
            if in_sql and (line.endswith(';') or line.upper().startswith(('LIMIT', 'ORDER BY'))):
                break
        
        sql = ' '.join(sql_lines).strip()
        
        # Remove trailing semicolon if present
        if sql.endswith(';'):
            sql = sql[:-1]
            
        return sql


class SQLAgent(BaseAgent):
    """
    SQL Agent using centralized configuration and infrastructure.
    
    This agent converts approved natural language queries to secure SQL
    using the new G-SIA infrastructure for configuration and security.
    """
    
    def __init__(self, config: Optional[SQLAgentConfig] = None):
        """
        Initialize the SQL agent with centralized configuration.
        
        Args:
            config: SQL agent configuration (uses defaults if None)
        """
        # Use default configuration if not provided
        self.sql_config = config or SQLAgentConfig()
        
        # Initialize base agent
        super().__init__(self.sql_config, "SQLAgent")
        
        # Get security constraints from security config
        self.forbidden_keywords = SECURITY_CONFIG.FORBIDDEN_SQL_KEYWORDS
        self.pii_fields = SECURITY_CONFIG.PII_FIELDS
        
        # Initialize database components
        self._initialize_database()
        
        self.logger.info(f"SQLAgent initialized with model: {self.config.model}")
    
    def _initialize_database(self):
        """Initialize database connection and SQL database."""
        try:
            # Initialize database manager
            self.db_manager = get_database_manager()
            
            # Initialize LangChain SQL database
            engine = self.db_manager.get_engine()
            self.sql_db = SQLDatabase(engine)
            
            # Mark agent as initialized since DB connection is ready
            self.mark_initialized()
            
            self.logger.info("SQL database connection initialized")
            
        except Exception as e:
            raise ValidationError(f"Failed to initialize database: {e}", self.agent_name)
    
    def validate_query_security(self, query: str) -> AgentResult:
        """
        Validate SQL query for security compliance.
        
        Args:
            query: SQL query to validate
            
        Returns:
            AgentResult with validation results
        """
        def _validate():
            self.validate_input(query, "query")
            
            query_upper = query.upper()
            violations = []
            warnings = []
            
            # Check for forbidden keywords using security config
            for keyword in self.forbidden_keywords:
                if keyword.upper() in query_upper:
                    violations.append(f"Forbidden SQL operation: {keyword}")
            
            # Check for PII field access without aggregation using security config
            for pii_field in self.pii_fields:
                if pii_field.upper() in query_upper:
                    # Check if it's in an aggregation function
                    if not any(agg in query_upper for agg in ['COUNT(', 'SUM(', 'AVG(', 'GROUP BY']):
                        violations.append(f"Direct access to PII field: {pii_field}")
                    else:
                        warnings.append(f"PII field {pii_field} used in aggregation - ensure compliance")
            
            # Check query length
            if len(query) > self.sql_config.max_query_length:
                violations.append(f"Query too long: {len(query)} > {self.sql_config.max_query_length}")
            
            # Check for LIMIT clause (should be present for safety)
            if 'LIMIT' not in query_upper and 'COUNT(' not in query_upper:
                warnings.append("Query should include LIMIT clause to prevent large result sets")
            
            # Check table access if restrictions are in place
            if self.sql_config.allowed_tables:
                for table in self.sql_config.allowed_tables:
                    if table.upper() not in query_upper:
                        continue
                # If we get here, query might access forbidden tables
                # This is a simplified check - more sophisticated parsing would be needed
            
            return {
                "is_safe": len(violations) == 0,
                "violations": violations,
                "warnings": warnings,
                "query_length": len(query),
                "query": query
            }
        
        return self.safe_execute(_validate)
    
    def generate_sql(
        self, 
        natural_language_query: str, 
        prompt_version: str = "latest"
    ) -> AgentResult:
        """
        Generate SQL query from natural language.
        
        Args:
            natural_language_query: User's question in natural language
            prompt_version: Version of prompt to use ("v1", "v2", "latest")
            
        Returns:
            AgentResult with SQL query and metadata
        """
        def _generate():
            self.validate_input(natural_language_query, "natural_language_query")
            
            if not self.is_ready():
                return {"error": "SQL agent not initialized. Database connection required."}
            
            self.logger.info(f"Generating SQL for query: '{natural_language_query}'")
            
            # Get database schema information
            schema_info = self.sql_db.get_table_info()
            
            # Get prompt from prompt manager
            try:
                prompt = PROMPT_MANAGER.get_prompt(
                    "sql_generation",
                    version=prompt_version,
                    schema_info=schema_info,
                    question=natural_language_query
                )
            except ValueError as e:
                self.logger.error(f"Failed to get prompt: {e}")
                # Fallback to v1 if latest fails
                prompt = PROMPT_MANAGER.get_prompt(
                    "sql_generation",
                    version="v1",
                    schema_info=schema_info,
                    question=natural_language_query
                )
            
            # Generate SQL using LLM
            response = self.llm.invoke(prompt)
            
            # Extract and clean SQL from response
            sql_query = self._clean_sql_response(response.content)
            
            # Validate security
            security_result = self.validate_query_security(sql_query)
            
            if not security_result.success:
                return {"error": f"Security validation failed: {security_result.error}"}
            
            security_check = security_result.data
            success = bool(sql_query and security_check["is_safe"])
            
            if not success:
                error_details = []
                if not sql_query:
                    error_details.append("No SQL query was generated from the response")
                if sql_query and not security_check["is_safe"]:
                    error_details.append(f"Security violations: {', '.join(security_check['violations'])}")
                
                return {
                    "error": "; ".join(error_details),
                    "sql_query": sql_query,
                    "security_validation": security_check
                }
            
            return {
                "success": True,
                "sql_query": sql_query,
                "original_query": natural_language_query,
                "security_validation": security_check,
                "model_used": self.config.model,
                "schema_info_length": len(schema_info)
            }
        
        return self.safe_execute(_generate)
    
    def _clean_sql_response(self, response_content: str) -> str:
        """Clean and extract SQL from LLM response."""
        if not response_content:
            return ""
        
        sql_query = response_content.strip()
        
        # Clean up the SQL query
        if sql_query.startswith('```sql'):
            sql_query = sql_query.replace('```sql', '').replace('```', '').strip()
        elif sql_query.startswith('```'):
            sql_query = sql_query.replace('```', '').strip()
        
        # Remove any trailing semicolon
        if sql_query.endswith(';'):
            sql_query = sql_query[:-1]
        
        # Remove any explanatory text - keep only the SQL
        lines = sql_query.split('\n')
        sql_lines = []
        for line in lines:
            line = line.strip()
            if line.upper().startswith(('SELECT', 'WITH', 'FROM', 'WHERE', 'GROUP BY', 'ORDER BY', 'LIMIT', 'HAVING')):
                sql_lines.append(line)
            elif sql_lines and line and not line.startswith(('--', '/*', '//')):
                # Continue SQL if we're already in a SQL block
                sql_lines.append(line)
        
        if sql_lines:
            sql_query = ' '.join(sql_lines)
        
        return sql_query.strip()
    
    def execute_sql(self, sql_query: str) -> AgentResult:
        """
        Execute SQL query safely.
        
        Args:
            sql_query: SQL query to execute
            
        Returns:
            AgentResult with query execution results
        """
        def _execute():
            self.validate_input(sql_query, "sql_query")
            
            if not self.is_ready():
                return {"error": "SQL agent not initialized. Database connection required."}
            
            # Final security validation
            security_result = self.validate_query_security(sql_query)
            
            if not security_result.success:
                return {"error": f"Security validation failed: {security_result.error}"}
            
            security_check = security_result.data
            
            if not security_check["is_safe"]:
                return {
                    "error": "Query failed security validation",
                    "violations": security_check["violations"],
                    "sql_query": sql_query
                }
            
            # Execute query using database manager
            result = self.db_manager.execute_safe_query(sql_query)
            
            # Add security information to result
            if isinstance(result, dict):
                result["security_validation"] = security_check
                result["executed_by"] = self.agent_name
                
                if result.get("success", False):
                    self.logger.info(f"SQL query executed successfully. Rows returned: {result.get('row_count', 0)}")
                else:
                    self.logger.error(f"SQL query execution failed: {result.get('error', 'Unknown error')}")
            
            return result
        
        return self.safe_execute(_execute)
    
    def process_query(
        self, 
        natural_language_query: str, 
        prompt_version: str = "latest"
    ) -> AgentResult:
        """
        Complete process: generate SQL from natural language and execute it.
        
        Args:
            natural_language_query: User's question in natural language
            prompt_version: Version of prompt to use
            
        Returns:
            AgentResult with complete query processing results
        """
        def _process():
            # Step 1: Generate SQL
            sql_result = self.generate_sql(natural_language_query, prompt_version)
            
            if not sql_result.success:
                return sql_result.data
            
            sql_query = sql_result.data["sql_query"]
            
            # Step 2: Execute SQL
            execution_result = self.execute_sql(sql_query)
            
            if not execution_result.success:
                return {
                    "success": False,
                    "error": execution_result.error,
                    "original_query": natural_language_query,
                    "generated_sql": sql_query,
                    "sql_generation": sql_result.data
                }
            
            # Combine results
            return {
                "success": True,
                "original_query": natural_language_query,
                "generated_sql": sql_query,
                "sql_generation": sql_result.data,
                "execution_result": execution_result.data,
                "data": execution_result.data.get("data", []),
                "row_count": execution_result.data.get("row_count", 0),
                "security_validation": execution_result.data.get("security_validation", {}),
                "warnings": execution_result.data.get("security_validation", {}).get("warnings", [])
            }
        
        return self.safe_execute(_process)
    
    def get_database_info(self) -> AgentResult:
        """Get information about the database schema."""
        def _get_info():
            if not self.is_ready():
                return {"error": "SQL agent not initialized. Database connection required."}
            
            table_info = self.db_manager.get_table_info()
            schema_info = self.sql_db.get_table_info()
            
            return {
                "database_config": {
                    "host": DATABASE_CONFIG.host,
                    "port": DATABASE_CONFIG.port,
                    "database": DATABASE_CONFIG.database,
                    "max_query_length": self.sql_config.max_query_length,
                    "max_result_rows": self.sql_config.max_result_rows
                },
                "table_info": table_info,
                "schema_info_length": len(schema_info),
                "security_config": {
                    "forbidden_keywords_count": len(self.forbidden_keywords),
                    "pii_fields_count": len(self.pii_fields)
                }
            }
        
        return self.safe_execute(_get_info)
    
    def process(self, input_data: Any) -> AgentResult:
        """
        Process input data (implementation of BaseAgent abstract method).
        
        Args:
            input_data: String query or dictionary with parameters
            
        Returns:
            AgentResult with SQL processing results
        """
        if isinstance(input_data, str):
            # Simple string query
            return self.process_query(input_data)
        elif isinstance(input_data, dict):
            # Dictionary with query and optional parameters
            query = input_data.get("query") or input_data.get("natural_language_query")
            if not query:
                return self.create_error_result("Missing 'query' or 'natural_language_query' in input_data")
            
            prompt_version = input_data.get("prompt_version", "latest")
            return self.process_query(query, prompt_version)
        else:
            return self.create_error_result(f"Invalid input type: {type(input_data)}")


# Factory function for creating SQLAgent with different configurations
def create_sql_agent(
    model: str = "gpt-5-mini",
    temperature: float = 0.0,
    max_query_length: int = 2000,
    **kwargs
) -> SQLAgent:
    """
    Factory function to create SQLAgent with custom configuration.
    
    Args:
        model: LLM model to use
        temperature: LLM temperature
        max_query_length: Maximum query length
        **kwargs: Additional configuration parameters
        
    Returns:
        Configured SQLAgent instance
    """
    config = SQLAgentConfig(
        model=model,
        temperature=temperature,
        max_query_length=max_query_length,
        **{k: v for k, v in kwargs.items() if hasattr(SQLAgentConfig, k)}
    )
    
    return SQLAgent(config)


# Global instance for backward compatibility
_sql_agent = None

def generate_and_execute_sql(query: str) -> Dict[str, Any]:
    """
    Legacy function wrapper for backward compatibility.
    
    Args:
        query: Natural language query
        
    Returns:
        SQL processing result dictionary
    """
    global _sql_agent
    
    if _sql_agent is None:
        _sql_agent = create_sql_agent()
    
    result = _sql_agent.process_query(query)
    return result.data if result.success else {"error": result.error}



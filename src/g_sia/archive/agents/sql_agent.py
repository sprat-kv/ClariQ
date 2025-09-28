"""
Simple SQL Agent for G-SIA secure query generation.

This agent converts natural language to secure SQL queries with
built-in security validation and PII protection.
"""

import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

# Add src directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from langchain_openai import ChatOpenAI
from langchain_community.utilities import SQLDatabase
from src.g_sia.core.database import get_database_manager


class SQLAgent:
    """Simple SQL agent for secure query generation."""
    
    def __init__(self, model: str = "gpt-3.5-turbo"):
        """Initialize SQL agent."""
        self.model = model
        self.llm = ChatOpenAI(model=model, temperature=0.0)  # Deterministic for SQL
        
        # Security constraints
        self.forbidden_keywords = [
            'DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', 
            'TRUNCATE', 'GRANT', 'REVOKE', 'EXEC', 'EXECUTE'
        ]
        
        self.pii_fields = [
            'SSN', 'FIRST', 'LAST', 'ADDRESS', 'EMAIL', 'PHONE', 'BIRTHDATE'
        ]
        
        # Initialize database connection
        try:
            self.db_manager = get_database_manager()
            engine = self.db_manager.get_engine()
            self.sql_db = SQLDatabase(engine)
            self.is_ready = True
        except Exception as e:
            print(f"Warning: Database connection failed: {e}")
            self.is_ready = False
    
    def generate_sql(self, question: str) -> Dict[str, Any]:
        """
        Generate secure SQL from natural language question.
        
        Args:
            question: Natural language question
            
        Returns:
            Dict with SQL query and metadata
        """
        if not question or not question.strip():
            raise ValueError("Question cannot be empty")
        
        if not self.is_ready:
            return {"error": "Database connection not available"}
        
        # Get database schema
        schema_info = self.sql_db.get_table_info()
        
        # Create SQL generation prompt
        prompt = f"""You are a PostgreSQL expert. Convert this question to a secure SQL query.

CRITICAL RULES:
1. Use PostgreSQL syntax with double quotes for column names
2. ONLY SELECT queries - no INSERT/UPDATE/DELETE
3. Always use LIMIT to prevent large results (max 1000)
4. Use aggregation (COUNT, AVG, SUM) instead of individual records
5. Never return PII fields directly (names, SSN, addresses)

DATABASE SCHEMA:
{schema_info}

QUESTION: {question}

Return only the SQL query, no explanations or formatting."""
        
        # Generate SQL
        response = self.llm.invoke(prompt)
        sql_query = self._clean_sql(response.content)
        
        # Validate security
        security_check = self._validate_security(sql_query)
        
        if not security_check["is_safe"]:
            return {
                "error": "Query failed security validation",
                "violations": security_check["violations"],
                "sql_query": sql_query
            }
        
        return {
            "sql_query": sql_query,
            "original_question": question,
            "security_check": security_check,
            "model_used": self.model
        }
    
    def execute_sql(self, sql_query: str) -> Dict[str, Any]:
        """
        Execute SQL query safely.
        
        Args:
            sql_query: SQL query to execute
            
        Returns:
            Dict with query results or error
        """
        if not sql_query or not sql_query.strip():
            raise ValueError("SQL query cannot be empty")
        
        if not self.is_ready:
            return {"error": "Database connection not available"}
        
        # Final security check
        security_check = self._validate_security(sql_query)
        if not security_check["is_safe"]:
            return {
                "error": "Query failed final security check",
                "violations": security_check["violations"]
            }
        
        # Execute query
        try:
            result = self.db_manager.execute_safe_query(sql_query)
            return result
        except Exception as e:
            return {"error": f"Query execution failed: {str(e)}"}
    
    def process_question(self, question: str) -> Dict[str, Any]:
        """
        Complete process: generate SQL and execute it.
        
        Args:
            question: Natural language question
            
        Returns:
            Dict with complete results
        """
        # Step 1: Generate SQL
        sql_result = self.generate_sql(question)
        
        if "error" in sql_result:
            return sql_result
        
        # Step 2: Execute SQL
        sql_query = sql_result["sql_query"]
        execution_result = self.execute_sql(sql_query)
        
        # Combine results
        return {
            "question": question,
            "sql_query": sql_query,
            "execution_result": execution_result,
            "data": execution_result.get("data", []),
            "row_count": execution_result.get("row_count", 0),
            "success": execution_result.get("success", False)
        }
    
    def _clean_sql(self, raw_sql: str) -> str:
        """Clean SQL response from LLM."""
        if not raw_sql:
            return ""
        
        # Remove markdown formatting
        sql = raw_sql.strip()
        if sql.startswith('```'):
            lines = sql.split('\n')
            sql = '\n'.join(lines[1:-1]) if len(lines) > 2 else sql
            sql = sql.replace('```sql', '').replace('```', '')
        
        # Remove trailing semicolon
        sql = sql.strip()
        if sql.endswith(';'):
            sql = sql[:-1]
        
        return sql.strip()
    
    def _validate_security(self, sql_query: str) -> Dict[str, Any]:
        """Validate SQL query for security compliance."""
        violations = []
        warnings = []
        
        query_upper = sql_query.upper()
        
        # Check forbidden keywords
        for keyword in self.forbidden_keywords:
            if keyword in query_upper:
                violations.append(f"Forbidden operation: {keyword}")
        
        # Check for direct PII access
        for pii_field in self.pii_fields:
            if pii_field in query_upper:
                # Allow if in aggregation
                if not any(agg in query_upper for agg in ['COUNT(', 'AVG(', 'SUM(', 'GROUP BY']):
                    violations.append(f"Direct PII access: {pii_field}")
                else:
                    warnings.append(f"PII field {pii_field} used in aggregation")
        
        # Check for LIMIT clause
        if 'LIMIT' not in query_upper and 'COUNT(' not in query_upper:
            warnings.append("Query should include LIMIT clause")
        
        return {
            "is_safe": len(violations) == 0,
            "violations": violations,
            "warnings": warnings,
            "query": sql_query
        }


# Simple factory function
def create_sql_agent(model: str = "gpt-3.5-turbo") -> SQLAgent:
    """Create SQL agent with custom model."""
    return SQLAgent(model=model)

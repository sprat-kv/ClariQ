"""
Simple SQL Agent for G-SIA.

This agent generates and executes SQL queries against healthcare data
with security constraints. Simplified for clarity and maintainability.
"""

import json
import re
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

# Add src directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from langchain_openai import ChatOpenAI
from g_sia.core.simple_database import SimpleDatabase


class SQLAgent:
    """Simple SQL agent for secure query generation."""
    
    def __init__(self, model: str = "gpt-3.5-turbo"):
        """Initialize SQL agent."""
        self.model = model
        self.llm = ChatOpenAI(model=model, temperature=0.0)
        self.database = SimpleDatabase()
        
        # Security constraints
        self.forbidden_keywords = [
            'DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', 'TRUNCATE',
            'GRANT', 'REVOKE', 'EXEC', 'EXECUTE', 'CALL', 'MERGE', 'UPSERT'
        ]
        
        self.pii_fields = [
            'SSN', 'DRIVERS', 'PASSPORT', 'FIRST', 'LAST', 'MAIDEN',
            'ADDRESS', 'EMAIL', 'PHONE', 'BIRTHDATE', 'ZIP', 'CITY'
        ]
        
        # Database schema information
        self.schema_info = None
        self._load_schema()
    
    def _load_schema(self):
        """Load database schema information."""
        try:
            tables = self.database.get_tables()
            self.schema_info = {}
            
            for table in tables:
                columns = self.database.get_table_schema(table)
                self.schema_info[table] = columns
            
            print(f"Loaded schema for {len(tables)} tables")
            
        except Exception as e:
            print(f"Error loading schema: {e}")
            self.schema_info = {}
    
    def _validate_sql_security(self, sql_query: str) -> Dict[str, Any]:
        """Validate SQL query for security compliance."""
        violations = []
        
        # Check for forbidden keywords
        sql_upper = sql_query.upper()
        for keyword in self.forbidden_keywords:
            if keyword in sql_upper:
                violations.append(f"Forbidden keyword: {keyword}")
        
        # Check for direct PII field selection (not in aggregate functions)
        for pii_field in self.pii_fields:
            if pii_field in sql_upper:
                # Allow PII fields in aggregate functions like COUNT, AVG, etc.
                if not any(agg in sql_upper for agg in ["COUNT(", "AVG(", "SUM(", "MIN(", "MAX(", "GROUP BY"]):
                    # Check if it's a direct SELECT of PII field
                    if f"SELECT {pii_field}" in sql_upper or f"SELECT * " in sql_upper:
                        violations.append(f"Direct PII field access: {pii_field}")
        
        # Require LIMIT clause
        if "LIMIT" not in sql_upper:
            violations.append("Missing LIMIT clause - all queries must be limited")
        
        # Check for SELECT only
        if not sql_upper.strip().startswith("SELECT"):
            violations.append("Only SELECT queries are allowed")
        
        return {
            "is_valid": len(violations) == 0,
            "violations": violations
        }
    
    def _extract_sql_from_response(self, response: str) -> Optional[str]:
        """Extract SQL query from LLM response."""
        # Look for SQL code blocks
        sql_match = re.search(r'```sql\s*(.*?)\s*```', response, re.DOTALL | re.IGNORECASE)
        if sql_match:
            return sql_match.group(1).strip()
        
        # Look for SQL after "SQL:" or similar
        sql_match = re.search(r'(?:SQL|Query):\s*(SELECT.*?)(?:\n|$)', response, re.DOTALL | re.IGNORECASE)
        if sql_match:
            return sql_match.group(1).strip()
        
        # If response looks like pure SQL
        if response.strip().upper().startswith('SELECT'):
            return response.strip()
        
        return None
    
    def process_query(self, natural_language_query: str) -> Dict[str, Any]:
        """
        Process natural language query and return SQL results.
        
        Args:
            natural_language_query: User's natural language query
            
        Returns:
            Dictionary with results or error information
        """
        try:
            # Create schema context
            schema_context = self._build_schema_context()
            
            # Build SQL generation prompt
            prompt = f"""You are a SQL expert for a healthcare database. Convert the natural language query to SQL.

DATABASE SCHEMA:
{schema_context}

CRITICAL COLUMN NAMING (PostgreSQL requires double quotes for case-sensitive names):
- patients."Id" (capital I with quotes)
- patients."BIRTHDATE" (all caps with quotes)
- patients."GENDER" (all caps with quotes)  
- patients."STATE" (all caps with quotes)
- conditions."PATIENT" (all caps with quotes, links to patients."Id")
- conditions."DESCRIPTION" (all caps with quotes, contains condition names)
- conditions."CODE" (all caps with quotes, contains condition codes)

SECURITY REQUIREMENTS:
- Use ONLY SELECT statements
- ALWAYS include LIMIT clause (max 100 rows)
- Use aggregate functions (COUNT, AVG, SUM) when possible for privacy
- Avoid direct selection of PII fields in result set

EXAMPLE PATTERNS (note the double quotes around column names):
- Count patients with condition: SELECT COUNT(DISTINCT c."PATIENT") FROM conditions c WHERE c."DESCRIPTION" LIKE '%diabetes%' LIMIT 100;
- Age calculation: SELECT AVG(EXTRACT(YEAR FROM CURRENT_DATE) - EXTRACT(YEAR FROM "BIRTHDATE")) FROM patients LIMIT 100;
- Join tables: SELECT COUNT(*) FROM patients p JOIN conditions c ON p."Id" = c."PATIENT" LIMIT 100;

USER QUERY: "{natural_language_query}"

Generate a secure SQL query that answers the question while respecting privacy constraints.
Use exact column names from the schema. Respond with ONLY the SQL query, no explanations."""

            # Get SQL from LLM
            response = self.llm.invoke(prompt)
            sql_query = self._extract_sql_from_response(response.content)
            
            if not sql_query:
                return {
                    "success": False,
                    "error": "Could not extract valid SQL from response",
                    "raw_response": response.content
                }
            
            # Validate security
            security_check = self._validate_sql_security(sql_query)
            if not security_check["is_valid"]:
                return {
                    "success": False,
                    "error": "SQL security validation failed",
                    "violations": security_check["violations"],
                    "generated_sql": sql_query
                }
            
            # Execute query
            result = self.database.execute_query(sql_query)
            
            if result["success"]:
                return {
                    "success": True,
                    "data": result.get("data", []),
                    "row_count": result.get("row_count", 0),
                    "generated_sql": sql_query,
                    "query": natural_language_query
                }
            else:
                return {
                    "success": False,
                    "error": f"Query execution failed: {result.get('error')}",
                    "generated_sql": sql_query
                }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"SQL agent error: {str(e)}",
                "query": natural_language_query
            }
    
    def _build_schema_context(self) -> str:
        """Build schema context for SQL generation."""
        if not self.schema_info:
            return "Schema information not available"
        
        schema_lines = []
        for table, columns in self.schema_info.items():
            col_info = []
            for col in columns:
                col_name = col['column_name']
                data_type = col['data_type']
                col_info.append(f"{col_name} ({data_type})")
            
            schema_lines.append(f"Table: {table}")
            schema_lines.append(f"  Columns: {', '.join(col_info)}")
            
            # Add important notes for key tables
            if table == "patients":
                schema_lines.append("  Note: Primary key is 'Id' (capital I)")
                schema_lines.append("  Note: PII fields include SSN, DRIVERS, FIRST, LAST, BIRTHDATE")
            elif table == "conditions":
                schema_lines.append("  Note: PATIENT column links to patients.Id")
                schema_lines.append("  Note: CODE contains condition codes, DESCRIPTION contains readable names")
        
        return "\n".join(schema_lines)
    
    def get_database_info(self) -> Dict[str, Any]:
        """Get database information."""
        try:
            tables = self.database.get_tables()
            return {
                "tables": tables,
                "table_count": len(tables),
                "schema_loaded": self.schema_info is not None
            }
        except Exception as e:
            return {
                "error": str(e),
                "tables": [],
                "table_count": 0,
                "schema_loaded": False
            }
    
    def test_connection(self) -> bool:
        """Test database connection."""
        return self.database.test_connection()


if __name__ == "__main__":
    # Test the SQL agent
    try:
        print("🚀 Testing Simple SQL Agent...")
        
        # Initialize agent
        agent = SQLAgent()
        
        # Test connection
        if agent.test_connection():
            print("✅ Database connection successful!")
            
            # Show database info
            db_info = agent.get_database_info()
            print(f"📊 Found {db_info['table_count']} tables: {db_info['tables'][:5]}...")
            
            # Test queries
            test_queries = [
                "How many patients are in the database?",
                "What are the most common medical conditions?",
                "Show me patient demographics by age group",
                "List the top 5 medications prescribed"
            ]
            
            print(f"\n🧪 Testing {len(test_queries)} queries:")
            print("=" * 50)
            
            for i, query in enumerate(test_queries, 1):
                print(f"\nTest {i}: {query}")
                print("-" * 30)
                
                result = agent.process_query(query)
                
                if result["success"]:
                    print(f"✅ Success: {result['row_count']} rows returned")
                    print(f"SQL: {result['generated_sql']}")
                    
                    # Show sample data
                    if result.get("data") and len(result["data"]) > 0:
                        print(f"Sample: {result['data'][0]}")
                else:
                    print(f"❌ Failed: {result['error']}")
                    if result.get("violations"):
                        print(f"Violations: {', '.join(result['violations'])}")
        else:
            print("❌ Database connection failed!")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
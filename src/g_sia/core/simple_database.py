"""
Simple database connection for G-SIA SQL Agent.

Provides basic PostgreSQL connection without over-engineering.
"""

import os
import logging
from typing import Dict, Any, List, Optional
from urllib.parse import quote_plus
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SimpleDatabase:
    """Simple database connection manager."""
    
    def __init__(self):
        """Initialize database connection."""
        self.engine: Optional[Engine] = None
        self._connect()
    
    def _validate_connection_params(self, user: str, password: str, host: str, port: str, database: str) -> None:
        """Validate connection parameters."""
        # Check for common issues
        if '@' in user:
            logger.warning("Username contains '@' character - this may cause connection issues")
        
        if len(password) == 0:
            raise ValueError("Password cannot be empty")
            
        # Validate port
        try:
            port_int = int(port)
            if port_int <= 0 or port_int > 65535:
                raise ValueError(f"Invalid port number: {port}")
        except ValueError as e:
            if "invalid literal" in str(e):
                raise ValueError(f"Port must be a number: {port}")
            raise
        
        # Basic host validation
        if not host or host.strip() == "":
            raise ValueError("Host cannot be empty")
            
        logger.debug(f"Connection parameters validated: {user}@{host}:{port}/{database}")
    
    def _connect(self):
        """Create database connection."""
        try:
            # Get connection parameters from environment
            user = os.getenv("DB_USER")
            password = os.getenv("DB_PASSWORD") 
            host = os.getenv("DB_HOST", "localhost")
            port = os.getenv("DB_PORT", "5432")
            database = os.getenv("DB_NAME")
            
            if not all([user, password, database]):
                missing = []
                if not user: missing.append("DB_USER")
                if not password: missing.append("DB_PASSWORD") 
                if not database: missing.append("DB_NAME")
                raise ValueError(f"Missing database credentials: {', '.join(missing)}. Check your .env file.")
            
            # Validate connection parameters
            self._validate_connection_params(user, password, host, port, database)
            
            # Create connection string with URL encoding for special characters
            # This handles passwords with @, !, #, /, and other special characters
            encoded_user = quote_plus(str(user))
            encoded_password = quote_plus(str(password))
            encoded_database = quote_plus(str(database))
            connection_string = f"postgresql://{encoded_user}:{encoded_password}@{host}:{port}/{encoded_database}"
            
            logger.debug(f"Connecting to database: {user}@{host}:{port}/{database}")
            logger.debug(f"Password contains special chars: {'@' in password or '!' in password or '#' in password}")
            
            # Create engine with basic settings
            self.engine = create_engine(
                connection_string,
                pool_size=5,
                pool_pre_ping=True,
                echo=False
            )
            
            # Test connection
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            
            logger.info("Database connected successfully")
            
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise
    
    def execute_query(self, query: str) -> Dict[str, Any]:
        """
        Execute SQL query and return results.
        
        Args:
            query: SQL query to execute
            
        Returns:
            Dictionary with results or error
        """
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(query))
                
                if result.returns_rows:
                    rows = result.fetchall()
                    columns = list(result.keys())
                    
                    return {
                        "success": True,
                        "data": [dict(zip(columns, row)) for row in rows],
                        "row_count": len(rows)
                    }
                else:
                    return {
                        "success": True,
                        "message": f"Query executed. Rows affected: {result.rowcount}",
                        "rows_affected": result.rowcount
                    }
                    
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_tables(self) -> List[str]:
        """Get list of available tables."""
        try:
            query = """
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name
            """
            result = self.execute_query(query)
            
            if result["success"]:
                return [row["table_name"] for row in result["data"]]
            return []
            
        except Exception as e:
            logger.error(f"Failed to get tables: {e}")
            return []
    
    def get_table_schema(self, table_name: str) -> List[Dict[str, str]]:
        """Get schema for a specific table."""
        try:
            query = f"""
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns 
                WHERE table_name = '{table_name}' AND table_schema = 'public'
                ORDER BY ordinal_position
            """
            result = self.execute_query(query)
            
            if result["success"]:
                return result["data"]
            return []
            
        except Exception as e:
            logger.error(f"Failed to get schema for {table_name}: {e}")
            return []
    
    def test_connection(self) -> bool:
        """Test if database connection is working."""
        try:
            result = self.execute_query("SELECT 1 as test")
            return result["success"]
        except:
            return False
    
    def close(self):
        """Close database connection."""
        if self.engine:
            self.engine.dispose()
            self.engine = None
            logger.info("Database connection closed")


# Global database instance
_db_instance = None

def get_database() -> SimpleDatabase:
    """Get global database instance."""
    global _db_instance
    if _db_instance is None:
        _db_instance = SimpleDatabase()
    return _db_instance


if __name__ == "__main__":
    # Test database connection
    try:
        db = SimpleDatabase()
        
        print("Testing database connection...")
        if db.test_connection():
            print("✅ Database connection successful!")
            
            tables = db.get_tables()
            print(f"📊 Found {len(tables)} tables: {tables[:5]}...")  # Show first 5
            
        else:
            print("❌ Database connection failed!")
            
    except Exception as e:
        print(f"❌ Error: {e}")

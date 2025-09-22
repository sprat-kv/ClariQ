"""
Session service for G-SIA API.
"""

import uuid
import os
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from app.models.session import Session, SessionCreate

# Global mock session storage for testing
_MOCK_SESSIONS = {}

# Force mock mode for testing
_FORCE_MOCK_MODE = False

class SessionService:
    """Service for managing user sessions."""
    
    def __init__(self):
        self._db_manager = None
    
    @property
    def db_manager(self):
        """Lazy load database manager for app database."""
        if self._db_manager is None:
            # Force mock mode for testing
            if _FORCE_MOCK_MODE:
                print("DEBUG: Using mock database manager for testing")
                self._db_manager = self._create_mock_db_manager()
                return self._db_manager
            
            try:
                # Get database settings from environment variables
                db_user = os.getenv("DB_USER", "postgres")
                db_password = os.getenv("DB_PASSWORD", "Admin@123")
                db_host = os.getenv("DB_HOST", "localhost")
                db_port = os.getenv("DB_PORT", "5432")
                app_db_name = os.getenv("DB_APP_DB_NAME", "g_sia_app_db")
                
                # Create connection to app database
                app_db_url = f"postgresql+psycopg2://{db_user}:{db_password}@{db_host}:{db_port}/{app_db_name}"
                app_engine = create_engine(app_db_url)
                
                # Create a custom database manager for the app database
                class AppDatabaseManager:
                    def __init__(self, engine):
                        self.engine = engine
                    
                    def execute_safe_query(self, query, params=None):
                        try:
                            with self.engine.connect() as conn:
                                if params:
                                    result = conn.execute(text(query), params)
                                else:
                                    result = conn.execute(text(query))
                                
                                if result.returns_rows:
                                    rows = result.fetchall()
                                    columns = list(result.keys())
                                    return {
                                        "success": True,
                                        "data": [dict(zip(columns, row)) for row in rows],
                                        "columns": columns,
                                        "row_count": len(rows)
                                    }
                                else:
                                    return {
                                        "success": True,
                                        "message": f"Query executed successfully. Rows affected: {result.rowcount}",
                                        "rows_affected": result.rowcount
                                    }
                        except Exception as e:
                            return {
                                "success": False,
                                "error": str(e)
                            }
                
                self._db_manager = AppDatabaseManager(app_engine)
                
            except Exception as e:
                print(f"Warning: Could not initialize app database manager: {e}")
                self._db_manager = self._create_mock_db_manager()
        return self._db_manager
    
    def _create_mock_db_manager(self):
        """Create a mock database manager for testing."""
        class MockDBManager:
            def __init__(self):
                pass
            
            def execute_safe_query(self, query, params):
                # Handle session creation
                if "INSERT INTO sessions" in query:
                    # Extract session_id from the query parameters
                    session_id = None
                    if params and len(params) >= 1:
                        session_id = params[0]  # session_id is the first parameter
                    
                    if session_id:
                        _MOCK_SESSIONS[session_id] = {
                            "session_id": session_id,
                            "user_id": params[1] if len(params) > 1 else "anonymous",
                            "created_at": params[2] if len(params) > 2 else datetime.utcnow(),
                            "expires_at": params[3] if len(params) > 3 else datetime.utcnow() + timedelta(hours=8),
                            "query_count": params[4] if len(params) > 4 else 0,
                            "status": params[5] if len(params) > 5 else "active"
                        }
                        print(f"DEBUG: Stored session {session_id} in mock database. Total sessions: {len(_MOCK_SESSIONS)}")
                    return {"success": True, "message": "Session created"}
                
                # Handle session retrieval
                elif "SELECT * FROM sessions" in query and params:
                    session_id = params[0]
                    print(f"DEBUG: Looking for session {session_id} in mock database. Available sessions: {list(_MOCK_SESSIONS.keys())}")
                    if session_id in _MOCK_SESSIONS:
                        return {
                            "success": True, 
                            "data": [_MOCK_SESSIONS[session_id]]
                        }
                    else:
                        return {"success": True, "data": []}
                
                # Handle session updates
                elif "UPDATE sessions" in query:
                    return {"success": True, "message": "Session updated"}
                
                else:
                    return {"success": True, "data": []}
        return MockDBManager()
    
    async def create_session(self, user_id: str) -> Session:
        """Create a new session for user."""
        session_id = str(uuid.uuid4())
        expires_at = datetime.utcnow() + timedelta(hours=8)
        
        session = Session(
            session_id=session_id,
            user_id=user_id,
            created_at=datetime.utcnow(),
            expires_at=expires_at
        )
        
        try:
            # Store in database
            await self._store_session(session)
        except Exception as e:
            # Log error but continue for testing
            print(f"Warning: Could not store session in database: {e}")
        
        return session
    
    async def get_session(self, session_id: str) -> Optional[Session]:
        """Get session by ID."""
        try:
            query = "SELECT * FROM sessions WHERE session_id = %s AND status = 'active'"
            result = self.db_manager.execute_safe_query(query, [session_id])
            
            if result["success"] and result["data"]:
                row = result["data"][0]
                return Session(
                    session_id=row["session_id"],
                    user_id=row["user_id"],
                    created_at=row["created_at"],
                    expires_at=row["expires_at"],
                    query_count=row["query_count"],
                    status=row["status"]
                )
        except Exception as e:
            print(f"Warning: Could not get session from database: {e}")
        
        return None
    
    async def increment_query_count(self, session_id: str):
        """Increment query count for session."""
        try:
            query = "UPDATE sessions SET query_count = query_count + 1 WHERE session_id = %s"
            self.db_manager.execute_safe_query(query, [session_id])
        except Exception as e:
            print(f"Warning: Could not increment query count: {e}")
    
    async def close_session(self, session_id: str):
        """Close a session."""
        try:
            query = "UPDATE sessions SET status = 'closed' WHERE session_id = %s"
            self.db_manager.execute_safe_query(query, [session_id])
        except Exception as e:
            print(f"Warning: Could not close session: {e}")
    
    async def cleanup_expired_sessions(self):
        """Clean up expired sessions."""
        try:
            query = "UPDATE sessions SET status = 'expired' WHERE expires_at < NOW() AND status = 'active'"
            self.db_manager.execute_safe_query(query, [])
        except Exception as e:
            print(f"Warning: Could not cleanup expired sessions: {e}")
    
    async def _store_session(self, session: Session):
        """Store session in database."""
        try:
            query = """
            INSERT INTO sessions (session_id, user_id, created_at, expires_at, query_count, status)
            VALUES (%s, %s, %s, %s, %s, %s)
            """
            params = [
                session.session_id,
                session.user_id,
                session.created_at,
                session.expires_at,
                session.query_count,
                session.status
            ]
            self.db_manager.execute_safe_query(query, params)
        except Exception as e:
            print(f"Warning: Could not store session in database: {e}")
            raise

# Global session service instance
session_service = SessionService()

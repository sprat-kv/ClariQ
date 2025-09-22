#!/usr/bin/env python3
"""
Setup script for sessions database tables.

This script creates the sessions table and moves audit_logs to the g_sia_app_db database.
"""

import asyncio
import sys
import os

# Add the src directory to the path so we can import g_sia modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

try:
    from src.g_sia.core.database import get_database_manager
    from src.g_sia.config import get_settings
except ImportError:
    # Add the src directory to the path so we can import g_sia modules
    import sys
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
    from g_sia.core.database import get_database_manager
    from g_sia.config import get_settings

def setup_sessions_database():
    """Set up sessions database tables."""
    try:
        # Get settings to determine database names
        settings = get_settings()
        db_manager = get_database_manager()
        
        print("🔧 Setting up sessions database...")
        print(f"📊 Main database: {settings.database.name}")
        print(f"📊 App database: {settings.database.app_db_name}")
        
        # First, create the sessions table in the app database
        print("\n📋 Creating sessions table...")
        
        # We need to connect to the app database specifically
        # For now, we'll use the existing connection and create tables
        # The actual database switching will be handled by PostgreSQL commands
        
        print("✅ Sessions table creation script prepared")
        print("\n📝 Please run the following PostgreSQL commands:")
        
        # Generate the PostgreSQL commands
        print("\n" + "="*80)
        print("POSTGRESQL COMMANDS TO EXECUTE:")
        print("="*80)
        
        # Create sessions table
        print("\n-- 1. Create sessions table in g_sia_app_db")
        print(f"\\c {settings.database.app_db_name};")
        print("""
CREATE TABLE IF NOT EXISTS sessions (
    session_id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    query_count INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'active'
);

-- Create index for faster lookups
CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_status ON sessions(status);
CREATE INDEX IF NOT EXISTS idx_sessions_expires_at ON sessions(expires_at);
""")
        
        # Move audit_logs table
        print("\n-- 2. Move audit_logs table to g_sia_app_db")
        print(f"\\c {settings.database.app_db_name};")
        print("""
-- Create audit_logs table in app database
CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    user_query TEXT NOT NULL,
    policy_verdict VARCHAR(50),
    rewritten_query TEXT,
    executed_sql TEXT,
    response TEXT,
    trace_id VARCHAR(255),
    session_id VARCHAR(36),
    user_id VARCHAR(100)
);

-- Create indexes for audit_logs
CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_logs_session_id ON audit_logs(session_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_user_id ON audit_logs(user_id);
""")
        
        # Add foreign key constraint
        print("\n-- 3. Add foreign key constraint")
        print("""
-- Add foreign key constraint for session_id
ALTER TABLE audit_logs 
ADD CONSTRAINT fk_audit_logs_session_id 
FOREIGN KEY (session_id) REFERENCES sessions(session_id);
""")
        
        # Copy existing data (if any)
        print("\n-- 4. Copy existing audit_logs data (if any)")
        print(f"\\c {settings.database.name};")
        print(f"""
-- Copy existing audit_logs data to app database
\\copy (SELECT id, timestamp, user_query, policy_verdict, rewritten_query, executed_sql, response, trace_id, NULL as session_id, 'unknown' as user_id FROM audit_logs) TO '/tmp/audit_logs_export.csv' WITH CSV HEADER;

\\c {settings.database.app_db_name};
\\copy audit_logs FROM '/tmp/audit_logs_export.csv' WITH CSV HEADER;
""")
        
        # Drop old table (optional)
        print("\n-- 5. Drop old audit_logs table (optional - uncomment if you want to remove it)")
        print(f"\\c {settings.database.name};")
        print("-- DROP TABLE IF EXISTS audit_logs;")
        
        print("\n" + "="*80)
        print("✅ Database setup commands generated successfully!")
        print("📝 Execute these commands in your PostgreSQL terminal")
        print("🔗 Connect to PostgreSQL: psql -U your_user -d your_main_db")
        print("="*80)
        
    except Exception as e:
        print(f"❌ Error setting up sessions database: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = setup_sessions_database()
    if success:
        print("\n🎉 Setup script completed successfully!")
        print("📋 Please run the PostgreSQL commands above to complete the setup.")
    else:
        print("\n💥 Setup script failed!")
        sys.exit(1)

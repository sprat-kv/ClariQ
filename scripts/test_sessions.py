#!/usr/bin/env python3
"""
Test script for the session system.

This script tests the basic session functionality.
"""

import sys
import os
import asyncio

# Add the src directory to the path so we can import g_sia modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))

async def test_session_system():
    """Test the session system components."""
    try:
        print("🧪 Testing session system components...")
        
        # Test 1: Import session models
        print("\n📋 Test 1: Importing session models...")
        try:
            from app.models.session import SessionCreate, Session, SessionQuery
            print("✅ Session models imported successfully")
        except Exception as e:
            print(f"❌ Failed to import session models: {e}")
            return False
        
        # Test 2: Import session service
        print("\n🔧 Test 2: Importing session service...")
        try:
            from app.services.session_service import session_service
            print("✅ Session service imported successfully")
        except Exception as e:
            print(f"❌ Failed to import session service: {e}")
            return False
        
        # Test 3: Import session endpoints
        print("\n🌐 Test 3: Importing session endpoints...")
        try:
            from app.api.v1.endpoints.session import router as session_router
            print("✅ Session endpoints imported successfully")
        except Exception as e:
            print(f"❌ Failed to import session endpoints: {e}")
            return False
        
        # Test 4: Check database connection
        print("\n🗄️ Test 4: Checking database connection...")
        try:
            from src.g_sia.core.database import get_database_manager
            db_manager = get_database_manager()
            
            # Test connection
            result = db_manager.execute_safe_query("SELECT 1 as test")
            if result["success"]:
                print("✅ Database connection successful")
            else:
                print(f"❌ Database connection failed: {result.get('error', 'Unknown error')}")
                return False
                
        except Exception as e:
            print(f"❌ Failed to connect to database: {e}")
            return False
        
        # Test 5: Check settings
        print("\n⚙️ Test 5: Checking settings...")
        try:
            from src.g_sia.config import get_settings
            settings = get_settings()
            print(f"✅ Settings loaded successfully")
            print(f"   Main DB: {settings.database.name}")
            print(f"   App DB: {settings.database.app_db_name}")
        except Exception as e:
            print(f"❌ Failed to load settings: {e}")
            return False
        
        print("\n🎉 All session system tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed with unexpected error: {e}")
        return False

def main():
    """Main test function."""
    print("🚀 Starting session system tests...")
    
    # Run async tests
    success = asyncio.run(test_session_system())
    
    if success:
        print("\n✅ Session system is ready!")
        print("\n📋 Next steps:")
        print("1. Run the database setup script: python scripts/setup_sessions_db.py")
        print("2. Execute the PostgreSQL commands to create tables")
        print("3. Start the FastAPI server: uv run app.main:app")
        print("4. Test the session endpoints at /docs")
    else:
        print("\n💥 Session system tests failed!")
        print("Please check the errors above and fix them before proceeding.")
        sys.exit(1)

if __name__ == "__main__":
    main()








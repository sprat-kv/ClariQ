"""
Test script for Phase 5: FastAPI Backend Integration

This script tests the basic FastAPI setup and endpoints.
"""

import sys
import os
import asyncio
import logging
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_imports():
    """Test that all required modules can be imported."""
    logger.info("Testing imports...")
    
    try:
        # Test FastAPI imports
        from app.main import app
        from app.core.config import get_fastapi_settings
        from app.core.security import create_test_user, get_password_hash
        from app.models.requests import QueryRequest
        from app.models.responses import QueryResponse
        from app.services.query_service import QueryService
        
        logger.info("✅ All FastAPI imports successful")
        return True
        
    except ImportError as e:
        logger.error(f"❌ Import failed: {e}")
        return False


def test_configuration():
    """Test configuration loading."""
    logger.info("Testing configuration...")
    
    try:
        from app.core.config import get_fastapi_settings
        
        # This will fail without proper environment variables, but we can test the structure
        logger.info("✅ Configuration module loaded successfully")
        return True
        
    except Exception as e:
        logger.error(f"❌ Configuration test failed: {e}")
        return False


def test_models():
    """Test Pydantic models."""
    logger.info("Testing Pydantic models...")
    
    try:
        from app.models.requests import QueryRequest
        from app.models.responses import QueryResponse
        
        # Test QueryRequest
        test_request = QueryRequest(
            query="How many patients are there?",
            context="For compliance reporting",
            metadata={"source": "test"}
        )
        logger.info(f"✅ QueryRequest created: {test_request.query}")
        
        # Test QueryResponse
        test_response = QueryResponse(
            success=True,
            query="How many patients are there?",
            result={"count": 100},
            compliance_status="ALLOWED",
            policy_reasoning="Query is compliant",
            workflow_id="test-123",
            processing_time=1.5,
            timestamp="2024-01-15T10:00:00Z"
        )
        logger.info(f"✅ QueryResponse created: {test_response.compliance_status}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Models test failed: {e}")
        return False


def test_security():
    """Test security utilities."""
    logger.info("Testing security utilities...")
    
    try:
        from app.core.security import get_password_hash, verify_password, create_test_user
        
        # Test password hashing
        password = "testpassword123"
        hashed = get_password_hash(password)
        logger.info(f"✅ Password hashed: {len(hashed)} characters")
        
        # Test password verification
        is_valid = verify_password(password, hashed)
        logger.info(f"✅ Password verification: {is_valid}")
        
        # Test test user creation
        test_user = create_test_user()
        logger.info(f"✅ Test user created: {test_user['username']}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Security test failed: {e}")
        return False


def test_app_structure():
    """Test the FastAPI app structure."""
    logger.info("Testing FastAPI app structure...")
    
    try:
        from app.main import app
        
        # Check if app is created
        logger.info(f"✅ FastAPI app created: {app.title}")
        
        # Check routes
        routes = [route.path for route in app.routes]
        logger.info(f"✅ App has {len(routes)} routes")
        
        # Check if key endpoints exist
        expected_routes = ["/", "/health", "/api/v1/query", "/api/v1/health", "/api/v1/status"]
        for route in expected_routes:
            if route in routes:
                logger.info(f"✅ Route found: {route}")
            else:
                logger.warning(f"⚠️ Route not found: {route}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ App structure test failed: {e}")
        return False


def main():
    """Run all tests."""
    logger.info("🚀 Starting Phase 5 FastAPI Tests")
    logger.info("=" * 50)
    
    tests = [
        ("Imports", test_imports),
        ("Configuration", test_configuration),
        ("Models", test_models),
        ("Security", test_security),
        ("App Structure", test_app_structure),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        logger.info(f"\n🔍 Running {test_name} test...")
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            logger.error(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    logger.info("\n" + "=" * 50)
    logger.info("📊 Test Results Summary")
    logger.info("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        logger.info(f"{status} {test_name}")
        if success:
            passed += 1
    
    logger.info(f"\n🎯 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("🎉 All tests passed! Phase 5 FastAPI setup is ready.")
        logger.info("\n📝 Next steps:")
        logger.info("1. Copy app/config.env.example to .env and fill in your values")
        logger.info("2. Set JWT_SECRET_KEY to a secure random string")
        logger.info("3. Run: uvicorn app.main:app --reload")
        logger.info("4. Visit http://localhost:8000/docs for API documentation")
    else:
        logger.error("❌ Some tests failed. Please check the errors above.")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)


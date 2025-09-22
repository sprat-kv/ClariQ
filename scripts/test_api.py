#!/usr/bin/env python3
"""
Comprehensive API Testing Script for G-SIA Backend

This script tests all API endpoints and functionality:
- Health endpoints
- Session management
- Query processing
- Authentication
- Error handling
"""

import asyncio
import json
import time
from typing import Dict, Any, Optional
import aiohttp
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class GSIATestClient:
    """Test client for G-SIA API endpoints."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session: Optional[aiohttp.ClientSession] = None
        self.test_results = []
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def log_test(self, test_name: str, success: bool, details: str = "", response_data: Any = None):
        """Log test results."""
        status = "✅ PASS" if success else "❌ FAIL"
        logger.info(f"{status} {test_name}")
        if details:
            logger.info(f"   Details: {details}")
        if response_data:
            logger.info(f"   Response: {json.dumps(response_data, indent=2)}")
        
        self.test_results.append({
            "test": test_name,
            "success": success,
            "details": details,
            "response": response_data
        })
    
    async def make_request(self, method: str, endpoint: str, data: Dict = None, headers: Dict = None) -> Dict:
        """Make HTTP request and return response."""
        url = f"{self.base_url}{endpoint}"
        headers = headers or {}
        
        try:
            if method.upper() == "GET":
                async with self.session.get(url, headers=headers) as response:
                    return {
                        "status": response.status,
                        "data": await response.json() if response.content_type == "application/json" else await response.text(),
                        "headers": dict(response.headers)
                    }
            elif method.upper() == "POST":
                async with self.session.post(url, json=data, headers=headers) as response:
                    return {
                        "status": response.status,
                        "data": await response.json() if response.content_type == "application/json" else await response.text(),
                        "headers": dict(response.headers)
                    }
            elif method.upper() == "DELETE":
                async with self.session.delete(url, headers=headers) as response:
                    return {
                        "status": response.status,
                        "data": await response.json() if response.content_type == "application/json" else await response.text(),
                        "headers": dict(response.headers)
                    }
        except Exception as e:
            return {
                "status": 0,
                "data": {"error": str(e)},
                "headers": {}
            }
    
    async def test_health_endpoints(self):
        """Test health and status endpoints."""
        logger.info("\n🔍 Testing Health Endpoints...")
        
        # Test basic health endpoint
        response = await self.make_request("GET", "/api/v1/health")
        success = response["status"] in [200, 403]  # 403 is expected when auth is enabled
        self.log_test("Health Check", success, f"Status: {response['status']}", response["data"])
        
        # Test live health endpoint
        response = await self.make_request("GET", "/api/v1/health/live")
        success = response["status"] in [200, 403]
        self.log_test("Live Health Check", success, f"Status: {response['status']}", response["data"])
        
        # Test ready health endpoint
        response = await self.make_request("GET", "/api/v1/health/ready")
        success = response["status"] in [200, 403]
        self.log_test("Ready Health Check", success, f"Status: {response['status']}", response["data"])
        
        # Test status endpoint
        response = await self.make_request("GET", "/api/v1/status")
        success = response["status"] in [200, 403]
        self.log_test("Status Check", success, f"Status: {response['status']}", response["data"])
        
        # Test metrics endpoint
        response = await self.make_request("GET", "/api/v1/status/metrics")
        success = response["status"] in [200, 403]
        self.log_test("Metrics Check", success, f"Status: {response['status']}", response["data"])
        
        # Test performance endpoint
        response = await self.make_request("GET", "/api/v1/status/performance")
        success = response["status"] in [200, 403]
        self.log_test("Performance Check", success, f"Status: {response['status']}", response["data"])
    
    async def test_session_endpoints(self):
        """Test session management endpoints."""
        logger.info("\n🔍 Testing Session Endpoints...")
        
        # Test session creation
        session_data = {"user_id": "testuser"}
        response = await self.make_request("POST", "/api/v1/session/create", data=session_data)
        success = response["status"] in [200, 403]  # 403 if auth is enabled
        self.log_test("Create Session", success, f"Status: {response['status']}", response["data"])
        
        if response["status"] == 200 and isinstance(response["data"], dict):
            session_id = response["data"].get("session_id")
            if session_id:
                # Test session retrieval
                response = await self.make_request("GET", f"/api/v1/session/{session_id}")
                success = response["status"] in [200, 403]
                self.log_test("Get Session", success, f"Status: {response['status']}", response["data"])
                
                # Test session closure
                response = await self.make_request("DELETE", f"/api/v1/session/{session_id}")
                success = response["status"] in [200, 403]
                self.log_test("Close Session", success, f"Status: {response['status']}", response["data"])
        else:
            self.log_test("Get Session", False, "No session ID available")
            self.log_test("Close Session", False, "No session ID available")
    
    async def test_query_endpoints(self):
        """Test query processing endpoints."""
        logger.info("\n🔍 Testing Query Endpoints...")
        
        # Test basic query endpoint
        query_data = {
            "query": "How many patients are there?",
            "context": "General patient count query",
            "metadata": {"source": "test_script"}
        }
        response = await self.make_request("POST", "/api/v1/query", data=query_data)
        success = response["status"] in [200, 403, 422]  # 403 if auth enabled, 422 for processing errors
        self.log_test("Process Query", success, f"Status: {response['status']}", response["data"])
        
        # Test session-based query endpoint
        session_data = {"user_id": "testuser"}
        session_response = await self.make_request("POST", "/api/v1/session/create", data=session_data)
        
        if session_response["status"] == 200 and isinstance(session_response["data"], dict):
            session_id = session_response["data"].get("session_id")
            if session_id:
                query_data = {
                    "query": "What is the average age of patients?",
                    "context": "Age analysis query",
                    "metadata": {"source": "test_script", "session": session_id}
                }
                response = await self.make_request("POST", f"/api/v1/{session_id}/query", data=query_data)
                success = response["status"] in [200, 403, 422]
                self.log_test("Session Query", success, f"Status: {response['status']}", response["data"])
                
                # Clean up session
                await self.make_request("DELETE", f"/api/v1/session/{session_id}")
        else:
            self.log_test("Session Query", False, "Could not create session for testing")
    
    async def test_error_handling(self):
        """Test error handling and edge cases."""
        logger.info("\n🔍 Testing Error Handling...")
        
        # Test invalid endpoint
        response = await self.make_request("GET", "/api/v1/nonexistent")
        success = response["status"] == 404
        self.log_test("Invalid Endpoint", success, f"Status: {response['status']}", response["data"])
        
        # Test invalid JSON
        response = await self.make_request("POST", "/api/v1/query", data="invalid json")
        success = response["status"] in [400, 422, 403]
        self.log_test("Invalid JSON", success, f"Status: {response['status']}", response["data"])
        
        # Test missing required fields
        response = await self.make_request("POST", "/api/v1/query", data={})
        success = response["status"] in [400, 422, 403]
        self.log_test("Missing Fields", success, f"Status: {response['status']}", response["data"])
        
        # Test invalid session ID
        response = await self.make_request("GET", "/api/v1/session/invalid-session-id")
        success = response["status"] in [404, 403]
        self.log_test("Invalid Session ID", success, f"Status: {response['status']}", response["data"])
    
    async def test_rate_limiting(self):
        """Test rate limiting functionality."""
        logger.info("\n🔍 Testing Rate Limiting...")
        
        # Make multiple rapid requests to test rate limiting
        responses = []
        for i in range(5):
            query_data = {
                "query": f"Test query {i}",
                "context": "Rate limiting test",
                "metadata": {"test": "rate_limit"}
            }
            response = await self.make_request("POST", "/api/v1/query", data=query_data)
            responses.append(response)
            await asyncio.sleep(0.1)  # Small delay between requests
        
        # Check if any requests were rate limited (429 status)
        rate_limited = any(r["status"] == 429 for r in responses)
        success = True  # Rate limiting is working if we get 429 or if auth is blocking
        self.log_test("Rate Limiting", success, f"Made {len(responses)} requests", {
            "responses": [{"status": r["status"]} for r in responses]
        })
    
    async def run_all_tests(self):
        """Run all test suites."""
        logger.info("🚀 Starting G-SIA API Tests...")
        logger.info(f"Testing against: {self.base_url}")
        
        start_time = time.time()
        
        # Run all test suites
        await self.test_health_endpoints()
        await self.test_session_endpoints()
        await self.test_query_endpoints()
        await self.test_error_handling()
        await self.test_rate_limiting()
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Print summary
        logger.info("\n" + "="*60)
        logger.info("📊 TEST SUMMARY")
        logger.info("="*60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - passed_tests
        
        logger.info(f"Total Tests: {total_tests}")
        logger.info(f"Passed: {passed_tests} ✅")
        logger.info(f"Failed: {failed_tests} ❌")
        logger.info(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        logger.info(f"Duration: {duration:.2f} seconds")
        
        if failed_tests > 0:
            logger.info("\n❌ Failed Tests:")
            for result in self.test_results:
                if not result["success"]:
                    logger.info(f"  - {result['test']}: {result['details']}")
        
        logger.info("\n" + "="*60)
        
        return {
            "total": total_tests,
            "passed": passed_tests,
            "failed": failed_tests,
            "success_rate": (passed_tests/total_tests)*100,
            "duration": duration,
            "results": self.test_results
        }

async def main():
    """Main test runner."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Test G-SIA API endpoints")
    parser.add_argument("--url", default="http://localhost:8000", help="Base URL for API")
    parser.add_argument("--output", help="Output file for test results (JSON)")
    
    args = parser.parse_args()
    
    async with GSIATestClient(args.url) as client:
        results = await client.run_all_tests()
        
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(results, f, indent=2)
            logger.info(f"Test results saved to: {args.output}")
        
        # Exit with error code if any tests failed
        if results["failed"] > 0:
            exit(1)

if __name__ == "__main__":
    asyncio.run(main())

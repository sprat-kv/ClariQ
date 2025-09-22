#!/usr/bin/env python3
"""
Comprehensive API Testing Script for G-SIA Backend

This script performs exhaustive testing of all API endpoints including:
- All possible HTTP methods and status codes
- Edge cases and error scenarios
- Authentication scenarios
- Rate limiting
- Data validation
- Session management
- Performance testing
"""

import asyncio
import json
import time
import uuid
from typing import Dict, Any, Optional, List
import aiohttp
import logging
from datetime import datetime, timedelta
import random
import string

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ComprehensiveAPITester:
    """Comprehensive API testing class for G-SIA backend."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session: Optional[aiohttp.ClientSession] = None
        self.test_results = []
        self.created_sessions = []
        self.test_start_time = time.time()
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def log_test(self, test_name: str, success: bool, details: str = "", response_data: Any = None, expected_status: int = None, actual_status: int = None):
        """Log test results with detailed information."""
        status = "✅ PASS" if success else "❌ FAIL"
        logger.info(f"{status} {test_name}")
        if details:
            logger.info(f"   Details: {details}")
        if expected_status and actual_status:
            logger.info(f"   Expected: {expected_status}, Actual: {actual_status}")
        if response_data:
            logger.info(f"   Response: {json.dumps(response_data, indent=2, default=str)}")
        
        self.test_results.append({
            "test": test_name,
            "success": success,
            "details": details,
            "expected_status": expected_status,
            "actual_status": actual_status,
            "response": response_data,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    async def make_request(self, method: str, endpoint: str, data: Dict = None, headers: Dict = None, params: Dict = None) -> Dict:
        """Make HTTP request and return detailed response."""
        url = f"{self.base_url}{endpoint}"
        headers = headers or {}
        
        try:
            if method.upper() == "GET":
                async with self.session.get(url, headers=headers, params=params) as response:
                    return await self._process_response(response)
            elif method.upper() == "POST":
                async with self.session.post(url, json=data, headers=headers, params=params) as response:
                    return await self._process_response(response)
            elif method.upper() == "PUT":
                async with self.session.put(url, json=data, headers=headers, params=params) as response:
                    return await self._process_response(response)
            elif method.upper() == "DELETE":
                async with self.session.delete(url, headers=headers, params=params) as response:
                    return await self._process_response(response)
            elif method.upper() == "PATCH":
                async with self.session.patch(url, json=data, headers=headers, params=params) as response:
                    return await self._process_response(response)
            elif method.upper() == "HEAD":
                async with self.session.head(url, headers=headers, params=params) as response:
                    return await self._process_response(response)
            elif method.upper() == "OPTIONS":
                async with self.session.options(url, headers=headers, params=params) as response:
                    return await self._process_response(response)
        except Exception as e:
            return {
                "status": 0,
                "data": {"error": str(e)},
                "headers": {},
                "error": str(e)
            }
    
    async def _process_response(self, response):
        """Process HTTP response and extract data."""
        try:
            content_type = response.headers.get('content-type', '')
            if 'application/json' in content_type:
                data = await response.json()
            else:
                data = await response.text()
        except Exception as e:
            data = {"error": f"Failed to parse response: {str(e)}"}
        
        return {
            "status": response.status,
            "data": data,
            "headers": dict(response.headers),
            "url": str(response.url)
        }
    
    # ==================== ROOT ENDPOINTS TESTING ====================
    
    async def test_root_endpoints(self):
        """Test root level endpoints."""
        logger.info("\n🔍 Testing Root Endpoints...")
        
        # Test root endpoint
        response = await self.make_request("GET", "/")
        success = response["status"] == 200 and "message" in response["data"]
        self.log_test("Root Endpoint", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test root health endpoint
        response = await self.make_request("GET", "/health")
        success = response["status"] == 200 and response["data"].get("status") == "healthy"
        self.log_test("Root Health Endpoint", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test API info endpoint
        response = await self.make_request("GET", "/api/info")
        success = response["status"] == 200 and "name" in response["data"]
        self.log_test("API Info Endpoint", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test unsupported methods on root endpoints
        for method in ["POST", "PUT", "DELETE", "PATCH"]:
            response = await self.make_request(method, "/")
            success = response["status"] == 405  # Method Not Allowed
            self.log_test(f"Root Endpoint {method} Method", success, f"Status: {response['status']}", response["data"], 405, response["status"])
    
    # ==================== HEALTH ENDPOINTS TESTING ====================
    
    async def test_health_endpoints(self):
        """Test all health-related endpoints."""
        logger.info("\n🔍 Testing Health Endpoints...")
        
        # Test basic health endpoint
        response = await self.make_request("GET", "/api/v1/health")
        success = response["status"] == 200
        self.log_test("Health Check", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test health endpoint with detailed parameter
        response = await self.make_request("GET", "/api/v1/health", params={"detailed": True})
        success = response["status"] == 200
        self.log_test("Health Check (Detailed)", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test health endpoint with invalid parameter
        response = await self.make_request("GET", "/api/v1/health", params={"detailed": "invalid"})
        success = response["status"] == 200  # Should still work, just ignore invalid param
        self.log_test("Health Check (Invalid Param)", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test live health endpoint
        response = await self.make_request("GET", "/api/v1/health/live")
        success = response["status"] == 200 and response["data"].get("status") == "alive"
        self.log_test("Live Health Check", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test ready health endpoint
        response = await self.make_request("GET", "/api/v1/health/ready")
        success = response["status"] == 200 and response["data"].get("status") == "ready"
        self.log_test("Ready Health Check", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test unsupported methods on health endpoints
        for endpoint in ["/api/v1/health", "/api/v1/health/live", "/api/v1/health/ready"]:
            for method in ["POST", "PUT", "DELETE", "PATCH"]:
                response = await self.make_request(method, endpoint)
                success = response["status"] == 405
                self.log_test(f"Health {endpoint} {method} Method", success, f"Status: {response['status']}", response["data"], 405, response["status"])
    
    # ==================== STATUS ENDPOINTS TESTING ====================
    
    async def test_status_endpoints(self):
        """Test all status-related endpoints."""
        logger.info("\n🔍 Testing Status Endpoints...")
        
        # Test system status endpoint
        response = await self.make_request("GET", "/api/v1/status")
        success = response["status"] == 200 and "system_status" in response["data"]
        self.log_test("System Status", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test metrics endpoint
        response = await self.make_request("GET", "/api/v1/status/metrics")
        success = response["status"] == 200 and "data" in response["data"]
        self.log_test("System Metrics", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test performance endpoint
        response = await self.make_request("GET", "/api/v1/status/performance")
        success = response["status"] == 200 and "data" in response["data"]
        self.log_test("Performance Metrics", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test query status endpoint
        response = await self.make_request("GET", "/api/v1/query/status")
        success = response["status"] == 200 and "status" in response["data"]
        self.log_test("Query Status", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test unsupported methods on status endpoints
        for endpoint in ["/api/v1/status", "/api/v1/status/metrics", "/api/v1/status/performance", "/api/v1/query/status"]:
            for method in ["POST", "PUT", "DELETE", "PATCH"]:
                response = await self.make_request(method, endpoint)
                success = response["status"] == 405
                self.log_test(f"Status {endpoint} {method} Method", success, f"Status: {response['status']}", response["data"], 405, response["status"])
    
    # ==================== SESSION ENDPOINTS TESTING ====================
    
    async def test_session_endpoints(self):
        """Test all session-related endpoints."""
        logger.info("\n🔍 Testing Session Endpoints...")
        
        # Test session creation
        session_data = {"user_id": "testuser"}
        response = await self.make_request("POST", "/api/v1/session/create", data=session_data)
        success = response["status"] == 200 and "session_id" in response["data"]
        self.log_test("Create Session", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        if success and "session_id" in response["data"]:
            session_id = response["data"]["session_id"]
            self.created_sessions.append(session_id)
            
            # Test session retrieval
            response = await self.make_request("GET", f"/api/v1/session/{session_id}")
            success = response["status"] == 200 and response["data"]["session_id"] == session_id
            self.log_test("Get Session", success, f"Status: {response['status']}", response["data"], 200, response["status"])
            
            # Test session closure
            response = await self.make_request("DELETE", f"/api/v1/session/{session_id}")
            success = response["status"] == 200 and "message" in response["data"]
            self.log_test("Close Session", success, f"Status: {response['status']}", response["data"], 200, response["status"])
            
            # Test getting closed session
            response = await self.make_request("GET", f"/api/v1/session/{session_id}")
            success = response["status"] == 404  # Should not find closed session
            self.log_test("Get Closed Session", success, f"Status: {response['status']}", response["data"], 404, response["status"])
        
        # Test session creation with invalid data
        invalid_data_cases = [
            {},  # Empty data
            {"invalid_field": "value"},  # Invalid field
            {"user_id": ""},  # Empty user_id
            {"user_id": None},  # None user_id
            {"user_id": 123},  # Non-string user_id
        ]
        
        for i, invalid_data in enumerate(invalid_data_cases):
            response = await self.make_request("POST", "/api/v1/session/create", data=invalid_data)
            success = response["status"] in [400, 422]  # Should fail validation
            self.log_test(f"Create Session (Invalid Data {i+1})", success, f"Status: {response['status']}", response["data"], [400, 422], response["status"])
        
        # Test session retrieval with invalid session ID
        invalid_session_ids = [
            "invalid-session-id",
            "123",
            "",
            "nonexistent-session-id-12345",
            "session-with-special-chars!@#$%",
        ]
        
        for session_id in invalid_session_ids:
            response = await self.make_request("GET", f"/api/v1/session/{session_id}")
            success = response["status"] == 404
            self.log_test(f"Get Invalid Session ({session_id[:20]})", success, f"Status: {response['status']}", response["data"], 404, response["status"])
        
        # Test unsupported methods on session endpoints
        for method in ["GET", "PUT", "PATCH"]:
            response = await self.make_request(method, "/api/v1/session/create")
            success = response["status"] == 405
            self.log_test(f"Session Create {method} Method", success, f"Status: {response['status']}", response["data"], 405, response["status"])
    
    # ==================== QUERY ENDPOINTS TESTING ====================
    
    async def test_query_endpoints(self):
        """Test all query-related endpoints."""
        logger.info("\n🔍 Testing Query Endpoints...")
        
        # Test basic query endpoint
        query_data = {
            "query": "How many patients are there?",
            "context": "General patient count query",
            "metadata": {"source": "test_script"}
        }
        response = await self.make_request("POST", "/api/v1/query", data=query_data)
        success = response["status"] == 200 and "success" in response["data"]
        self.log_test("Process Query", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test query with minimal data
        minimal_query = {"query": "Test query"}
        response = await self.make_request("POST", "/api/v1/query", data=minimal_query)
        success = response["status"] == 200
        self.log_test("Process Query (Minimal)", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test query with maximum data
        max_query = {
            "query": "Complex query with all fields",
            "context": "Detailed context information",
            "metadata": {
                "source": "test_script",
                "timestamp": datetime.utcnow().isoformat(),
                "user_agent": "test-agent",
                "session_id": str(uuid.uuid4()),
                "additional_info": "extra metadata"
            }
        }
        response = await self.make_request("POST", "/api/v1/query", data=max_query)
        success = response["status"] == 200
        self.log_test("Process Query (Maximum Data)", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test query validation errors
        invalid_query_cases = [
            {},  # Empty data
            {"context": "Missing query"},  # Missing required query
            {"query": ""},  # Empty query
            {"query": None},  # None query
            {"query": 123},  # Non-string query
            {"query": "Valid query", "context": 123},  # Invalid context type
            {"query": "Valid query", "metadata": "invalid"},  # Invalid metadata type
        ]
        
        for i, invalid_query in enumerate(invalid_query_cases):
            response = await self.make_request("POST", "/api/v1/query", data=invalid_query)
            success = response["status"] in [400, 422]  # Should fail validation
            self.log_test(f"Process Query (Invalid {i+1})", success, f"Status: {response['status']}", response["data"], [400, 422], response["status"])
        
        # Test session-based query
        session_data = {"user_id": "testuser"}
        session_response = await self.make_request("POST", "/api/v1/session/create", data=session_data)
        
        if session_response["status"] == 200 and "session_id" in session_response["data"]:
            session_id = session_response["data"]["session_id"]
            self.created_sessions.append(session_id)
            
            # Test session query
            session_query = {
                "query": "What is the average age of patients?",
                "context": "Age analysis query",
                "metadata": {"source": "test_script", "session": session_id}
            }
            response = await self.make_request("POST", f"/api/v1/{session_id}/query", data=session_query)
            success = response["status"] == 200
            self.log_test("Session Query", success, f"Status: {response['status']}", response["data"], 200, response["status"])
            
            # Test session query with invalid session
            response = await self.make_request("POST", "/api/v1/invalid-session-id/query", data=session_query)
            success = response["status"] == 404
            self.log_test("Session Query (Invalid Session)", success, f"Status: {response['status']}", response["data"], 404, response["status"])
            
            # Clean up session
            await self.make_request("DELETE", f"/api/v1/session/{session_id}")
        
        # Test unsupported methods on query endpoints
        for method in ["GET", "PUT", "DELETE", "PATCH"]:
            response = await self.make_request(method, "/api/v1/query")
            success = response["status"] == 405
            self.log_test(f"Query Endpoint {method} Method", success, f"Status: {response['status']}", response["data"], 405, response["status"])
    
    # ==================== EDGE CASES AND ERROR SCENARIOS ====================
    
    async def test_edge_cases(self):
        """Test edge cases and error scenarios."""
        logger.info("\n🔍 Testing Edge Cases and Error Scenarios...")
        
        # Test very long query
        long_query = {
            "query": "A" * 10000,  # 10KB query
            "context": "Very long query test"
        }
        response = await self.make_request("POST", "/api/v1/query", data=long_query)
        success = response["status"] in [200, 413, 422]  # Should handle gracefully
        self.log_test("Very Long Query", success, f"Status: {response['status']}", response["data"], [200, 413, 422], response["status"])
        
        # Test special characters in query
        special_query = {
            "query": "SELECT * FROM patients WHERE name = 'O'Connor' AND age > 25; DROP TABLE patients; --",
            "context": "SQL injection test"
        }
        response = await self.make_request("POST", "/api/v1/query", data=special_query)
        success = response["status"] == 200  # Should be handled safely
        self.log_test("Special Characters Query", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test Unicode characters
        unicode_query = {
            "query": "查询患者数据 🏥 中文测试",
            "context": "Unicode test"
        }
        response = await self.make_request("POST", "/api/v1/query", data=unicode_query)
        success = response["status"] == 200
        self.log_test("Unicode Query", success, f"Status: {response['status']}", response["data"], 200, response["status"])
        
        # Test malformed JSON
        response = await self.make_request("POST", "/api/v1/query", data="invalid json")
        success = response["status"] in [400, 422]
        self.log_test("Malformed JSON", success, f"Status: {response['status']}", response["data"], [400, 422], response["status"])
        
        # Test missing Content-Type header
        headers = {"Content-Type": "text/plain"}
        response = await self.make_request("POST", "/api/v1/query", data="plain text", headers=headers)
        success = response["status"] in [400, 415, 422]
        self.log_test("Wrong Content-Type", success, f"Status: {response['status']}", response["data"], [400, 415, 422], response["status"])
        
        # Test very large payload
        large_payload = {
            "query": "Test query",
            "metadata": {"large_data": "x" * 100000}  # 100KB metadata
        }
        response = await self.make_request("POST", "/api/v1/query", data=large_payload)
        success = response["status"] in [200, 413, 422]  # Should handle gracefully
        self.log_test("Large Payload", success, f"Status: {response['status']}", response["data"], [200, 413, 422], response["status"])
    
    # ==================== RATE LIMITING TESTING ====================
    
    async def test_rate_limiting(self):
        """Test rate limiting functionality."""
        logger.info("\n🔍 Testing Rate Limiting...")
        
        # Make multiple rapid requests
        responses = []
        for i in range(20):  # Make 20 rapid requests
            query_data = {
                "query": f"Rate limit test query {i}",
                "context": "Rate limiting test",
                "metadata": {"test": "rate_limit", "request_number": i}
            }
            response = await self.make_request("POST", "/api/v1/query", data=query_data)
            responses.append(response)
            await asyncio.sleep(0.01)  # Very small delay
        
        # Analyze responses
        success_count = sum(1 for r in responses if r["status"] == 200)
        rate_limited_count = sum(1 for r in responses if r["status"] == 429)
        error_count = sum(1 for r in responses if r["status"] >= 500)
        
        # Rate limiting is working if we get some 200s and potentially some 429s
        success = success_count > 0 and error_count == 0
        self.log_test("Rate Limiting", success, f"Success: {success_count}, Rate Limited: {rate_limited_count}, Errors: {error_count}", {
            "total_requests": len(responses),
            "successful": success_count,
            "rate_limited": rate_limited_count,
            "errors": error_count
        })
    
    # ==================== CONCURRENT TESTING ====================
    
    async def test_concurrent_requests(self):
        """Test concurrent request handling."""
        logger.info("\n🔍 Testing Concurrent Requests...")
        
        # Create multiple concurrent requests
        tasks = []
        for i in range(10):
            query_data = {
                "query": f"Concurrent test query {i}",
                "context": "Concurrent test",
                "metadata": {"test": "concurrent", "request_number": i}
            }
            task = self.make_request("POST", "/api/v1/query", data=query_data)
            tasks.append(task)
        
        # Execute all requests concurrently
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Analyze results
        successful = 0
        errors = 0
        for response in responses:
            if isinstance(response, Exception):
                errors += 1
            elif response["status"] == 200:
                successful += 1
            else:
                errors += 1
        
        success = successful > 0 and errors < len(responses) * 0.5  # Less than 50% errors
        self.log_test("Concurrent Requests", success, f"Successful: {successful}, Errors: {errors}", {
            "total_requests": len(responses),
            "successful": successful,
            "errors": errors
        })
    
    # ==================== PERFORMANCE TESTING ====================
    
    async def test_performance(self):
        """Test API performance."""
        logger.info("\n🔍 Testing Performance...")
        
        # Test response times for different endpoints
        endpoints_to_test = [
            ("GET", "/api/v1/health"),
            ("GET", "/api/v1/status"),
            ("POST", "/api/v1/query", {"query": "Performance test query"}),
        ]
        
        performance_results = {}
        
        for endpoint_info in endpoints_to_test:
            method = endpoint_info[0]
            endpoint = endpoint_info[1]
            data = endpoint_info[2] if len(endpoint_info) > 2 else None
            
            # Measure response time
            start_time = time.time()
            response = await self.make_request(method, endpoint, data=data)
            end_time = time.time()
            
            response_time = end_time - start_time
            performance_results[endpoint] = {
                "response_time": response_time,
                "status": response["status"],
                "success": response["status"] == 200
            }
            
            success = response_time < 5.0  # Should respond within 5 seconds
            self.log_test(f"Performance {endpoint}", success, f"Response time: {response_time:.3f}s", {
                "response_time": response_time,
                "status": response["status"]
            })
        
        # Test throughput (requests per second)
        start_time = time.time()
        tasks = []
        for i in range(50):
            query_data = {"query": f"Throughput test {i}"}
            task = self.make_request("POST", "/api/v1/query", data=query_data)
            tasks.append(task)
        
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = time.time()
        
        total_time = end_time - start_time
        successful_requests = sum(1 for r in responses if not isinstance(r, Exception) and r["status"] == 200)
        throughput = successful_requests / total_time if total_time > 0 else 0
        
        success = throughput > 1.0  # Should handle at least 1 request per second
        self.log_test("Throughput Test", success, f"Throughput: {throughput:.2f} req/s", {
            "total_requests": len(responses),
            "successful_requests": successful_requests,
            "total_time": total_time,
            "throughput": throughput
        })
    
    # ==================== SECURITY TESTING ====================
    
    async def test_security(self):
        """Test security-related scenarios."""
        logger.info("\n🔍 Testing Security...")
        
        # Test SQL injection attempts
        sql_injection_queries = [
            "'; DROP TABLE users; --",
            "1' OR '1'='1",
            "admin'--",
            "'; INSERT INTO users VALUES ('hacker', 'password'); --",
        ]
        
        for i, malicious_query in enumerate(sql_injection_queries):
            query_data = {
                "query": malicious_query,
                "context": "Security test"
            }
            response = await self.make_request("POST", "/api/v1/query", data=query_data)
            # Should handle safely (either process as normal query or return 400/422)
            success = response["status"] in [200, 400, 422]
            self.log_test(f"SQL Injection Test {i+1}", success, f"Status: {response['status']}", response["data"], [200, 400, 422], response["status"])
        
        # Test XSS attempts
        xss_queries = [
            "<script>alert('xss')</script>",
            "javascript:alert('xss')",
            "<img src=x onerror=alert('xss')>",
        ]
        
        for i, xss_query in enumerate(xss_queries):
            query_data = {
                "query": xss_query,
                "context": "XSS test"
            }
            response = await self.make_request("POST", "/api/v1/query", data=query_data)
            success = response["status"] in [200, 400, 422]  # Should handle safely
            self.log_test(f"XSS Test {i+1}", success, f"Status: {response['status']}", response["data"], [200, 400, 422], response["status"])
        
        # Test path traversal attempts
        path_traversal_paths = [
            "../../../etc/passwd",
            "..\\..\\..\\windows\\system32\\drivers\\etc\\hosts",
            "/etc/passwd",
            "C:\\Windows\\System32\\drivers\\etc\\hosts",
        ]
        
        for path in path_traversal_paths:
            response = await self.make_request("GET", f"/api/v1/session/{path}")
            success = response["status"] == 404  # Should not find these paths
            self.log_test(f"Path Traversal Test ({path[:20]})", success, f"Status: {response['status']}", response["data"], 404, response["status"])
    
    # ==================== CLEANUP ====================
    
    async def cleanup_sessions(self):
        """Clean up any remaining test sessions."""
        logger.info("\n🧹 Cleaning up test sessions...")
        
        for session_id in self.created_sessions:
            try:
                await self.make_request("DELETE", f"/api/v1/session/{session_id}")
            except Exception as e:
                logger.warning(f"Failed to cleanup session {session_id}: {e}")
    
    # ==================== MAIN TEST RUNNER ====================
    
    async def run_all_tests(self):
        """Run all comprehensive tests."""
        logger.info("🚀 Starting Comprehensive G-SIA API Tests...")
        logger.info(f"Testing against: {self.base_url}")
        logger.info(f"Test started at: {datetime.utcnow().isoformat()}")
        
        try:
            # Run all test suites
            await self.test_root_endpoints()
            await self.test_health_endpoints()
            await self.test_status_endpoints()
            await self.test_session_endpoints()
            await self.test_query_endpoints()
            await self.test_edge_cases()
            await self.test_rate_limiting()
            await self.test_concurrent_requests()
            await self.test_performance()
            await self.test_security()
            
        finally:
            # Always cleanup
            await self.cleanup_sessions()
        
        # Calculate final results
        end_time = time.time()
        duration = end_time - self.test_start_time
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - passed_tests
        
        # Print comprehensive summary
        logger.info("\n" + "="*80)
        logger.info("📊 COMPREHENSIVE TEST SUMMARY")
        logger.info("="*80)
        
        logger.info(f"Total Tests: {total_tests}")
        logger.info(f"Passed: {passed_tests} ✅")
        logger.info(f"Failed: {failed_tests} ❌")
        logger.info(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        logger.info(f"Duration: {duration:.2f} seconds")
        logger.info(f"Tests per second: {total_tests/duration:.2f}")
        
        if failed_tests > 0:
            logger.info("\n❌ Failed Tests:")
            for result in self.test_results:
                if not result["success"]:
                    logger.info(f"  - {result['test']}: {result['details']}")
        
        # Group results by category
        categories = {}
        for result in self.test_results:
            category = result['test'].split()[0] if ' ' in result['test'] else 'Other'
            if category not in categories:
                categories[category] = {'passed': 0, 'failed': 0}
            if result['success']:
                categories[category]['passed'] += 1
            else:
                categories[category]['failed'] += 1
        
        logger.info("\n📈 Results by Category:")
        for category, stats in categories.items():
            total = stats['passed'] + stats['failed']
            success_rate = (stats['passed'] / total * 100) if total > 0 else 0
            logger.info(f"  {category}: {stats['passed']}/{total} ({success_rate:.1f}%)")
        
        logger.info("\n" + "="*80)
        
        return {
            "total": total_tests,
            "passed": passed_tests,
            "failed": failed_tests,
            "success_rate": (passed_tests/total_tests)*100,
            "duration": duration,
            "categories": categories,
            "results": self.test_results
        }

async def main():
    """Main test runner."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Comprehensive G-SIA API testing")
    parser.add_argument("--url", default="http://localhost:8000", help="Base URL for API")
    parser.add_argument("--output", help="Output file for test results (JSON)")
    parser.add_argument("--verbose", action="store_true", help="Verbose logging")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    async with ComprehensiveAPITester(args.url) as tester:
        results = await tester.run_all_tests()
        
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            logger.info(f"Test results saved to: {args.output}")
        
        # Exit with error code if any tests failed
        if results["failed"] > 0:
            exit(1)

if __name__ == "__main__":
    asyncio.run(main())








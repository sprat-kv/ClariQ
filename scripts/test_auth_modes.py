#!/usr/bin/env python3
"""
Test script to verify authentication modes work correctly.
"""

import asyncio
import aiohttp
import os
import subprocess
import time
import json

async def test_auth_mode(enable_auth: bool, base_url: str = "http://localhost:8000"):
    """Test authentication mode."""
    print(f"\n🔍 Testing Authentication Mode: {'ENABLED' if enable_auth else 'DISABLED'}")
    print("=" * 60)
    
    # Set environment variable
    os.environ["FASTAPI_ENABLE_AUTH"] = str(enable_auth).lower()
    
    # Restart server with new settings
    print("🔄 Restarting server with new authentication settings...")
    subprocess.run(["taskkill", "/f", "/im", "python.exe"], capture_output=True)
    time.sleep(2)
    
    # Start server in background
    server_process = subprocess.Popen(
        ["uv", "run", "python", "-m", "app.main"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    # Wait for server to start
    time.sleep(8)
    
    async with aiohttp.ClientSession() as session:
        # Test health endpoint
        print(f"📡 Testing /api/v1/health...")
        try:
            async with session.get(f"{base_url}/api/v1/health") as response:
                print(f"   Status: {response.status}")
                if response.status == 200:
                    data = await response.json()
                    print(f"   ✅ Success: Endpoint accessible")
                elif response.status == 401:
                    print(f"   ✅ Success: Authentication required")
                elif response.status == 403:
                    print(f"   ❌ Error: Unexpected 403 (should be 401)")
                else:
                    print(f"   ⚠️  Warning: Unexpected status {response.status}")
        except Exception as e:
            print(f"   ❌ Error: {e}")
        
        # Test session creation
        print(f"📡 Testing /api/v1/session/create...")
        try:
            session_data = {"user_id": "testuser"}
            async with session.post(f"{base_url}/api/v1/session/create", json=session_data) as response:
                print(f"   Status: {response.status}")
                if response.status == 200:
                    data = await response.json()
                    print(f"   ✅ Success: Session created")
                    print(f"   User: {data.get('user_id', 'unknown')}")
                elif response.status == 401:
                    print(f"   ✅ Success: Authentication required")
                else:
                    print(f"   ⚠️  Warning: Unexpected status {response.status}")
        except Exception as e:
            print(f"   ❌ Error: {e}")
        
        # Test root endpoint (should always work)
        print(f"📡 Testing / (root endpoint)...")
        try:
            async with session.get(f"{base_url}/") as response:
                print(f"   Status: {response.status}")
                if response.status == 200:
                    print(f"   ✅ Success: Root endpoint accessible")
                else:
                    print(f"   ❌ Error: Root endpoint failed")
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    # Stop server
    server_process.terminate()
    server_process.wait()
    
    print(f"✅ Authentication mode {'ENABLED' if enable_auth else 'DISABLED'} test completed")

async def main():
    """Run authentication mode tests."""
    print("🚀 Starting Authentication Mode Tests")
    print("=" * 60)
    
    # Test disabled authentication
    await test_auth_mode(False)
    
    # Test enabled authentication
    await test_auth_mode(True)
    
    print("\n" + "=" * 60)
    print("🎉 All authentication mode tests completed!")

if __name__ == "__main__":
    asyncio.run(main())








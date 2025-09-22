#!/usr/bin/env python3
"""
Debug script to test authentication settings.
"""

import os
import asyncio
import aiohttp
from app.core.config import get_fastapi_settings

async def test_auth_settings():
    """Test authentication settings."""
    print("=== Environment Variables ===")
    print(f"FASTAPI_ENABLE_AUTH: {os.getenv('FASTAPI_ENABLE_AUTH')}")
    print(f"ENABLE_AUTH: {os.getenv('ENABLE_AUTH')}")
    
    print("\n=== FastAPI Settings ===")
    try:
        settings = get_fastapi_settings()
        print(f"enable_auth: {settings.enable_auth}")
        print(f"jwt_secret_key: {settings.jwt_secret_key[:10]}..." if settings.jwt_secret_key else "None")
    except Exception as e:
        print(f"Error loading settings: {e}")
    
    print("\n=== Testing API Endpoint ===")
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get("http://localhost:8000/api/v1/health") as response:
                print(f"Status: {response.status}")
                data = await response.json()
                print(f"Response: {data}")
        except Exception as e:
            print(f"Error testing API: {e}")

if __name__ == "__main__":
    asyncio.run(test_auth_settings())








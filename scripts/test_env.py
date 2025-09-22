#!/usr/bin/env python3
"""
Test environment variable loading for G-SIA API.
"""

import os
from app.core.config import get_fastapi_settings

def test_env_loading():
    """Test environment variable loading."""
    print("Environment Variables:")
    print(f"ENABLE_AUTH: {os.getenv('ENABLE_AUTH')}")
    print(f"FASTAPI_ENABLE_AUTH: {os.getenv('FASTAPI_ENABLE_AUTH')}")
    
    print("\nFastAPI Settings:")
    try:
        settings = get_fastapi_settings()
        print(f"enable_auth: {settings.enable_auth}")
        print(f"title: {settings.title}")
        print(f"debug: {settings.debug}")
    except Exception as e:
        print(f"Error loading settings: {e}")

if __name__ == "__main__":
    test_env_loading()








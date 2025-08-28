"""Caching utilities for G-SIA."""

import hashlib
import pickle
import time
from functools import wraps
from typing import Any, Dict, Optional, Callable
from threading import Lock

from ..config import get_settings, get_logger

logger = get_logger(__name__)


class CacheManager:
    """Thread-safe in-memory cache manager."""
    
    def __init__(self, ttl: int = 3600):
        """
        Initialize cache manager.
        
        Args:
            ttl: Time to live in seconds
        """
        self.ttl = ttl
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = Lock()
    
    def _generate_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """Generate cache key from function signature."""
        key_data = f"{func_name}:{args}:{sorted(kwargs.items())}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                if time.time() - entry['timestamp'] < self.ttl:
                    logger.debug(f"Cache hit for key: {key}")
                    return entry['value']
                else:
                    # Expired
                    del self._cache[key]
                    logger.debug(f"Cache expired for key: {key}")
            
            logger.debug(f"Cache miss for key: {key}")
            return None
    
    def set(self, key: str, value: Any) -> None:
        """Set value in cache."""
        with self._lock:
            self._cache[key] = {
                'value': value,
                'timestamp': time.time()
            }
            logger.debug(f"Cache set for key: {key}")
    
    def clear(self) -> None:
        """Clear all cache entries."""
        with self._lock:
            self._cache.clear()
            logger.info("Cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            return {
                'entries': len(self._cache),
                'ttl': self.ttl
            }


# Global cache instance
_cache_manager = None


def get_cache_manager() -> CacheManager:
    """Get global cache manager instance."""
    global _cache_manager
    if _cache_manager is None:
        settings = get_settings()
        _cache_manager = CacheManager(ttl=settings.cache_ttl)
    return _cache_manager


def cached_method(ttl: Optional[int] = None, enabled: Optional[bool] = None):
    """
    Decorator for caching method results.
    
    Args:
        ttl: Override default TTL
        enabled: Override cache enabled setting
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            settings = get_settings()
            
            # Check if caching is enabled
            cache_enabled = enabled if enabled is not None else settings.enable_caching
            if not cache_enabled:
                return func(*args, **kwargs)
            
            # Generate cache key
            cache_manager = get_cache_manager()
            cache_key = cache_manager._generate_key(func.__name__, args, kwargs)
            
            # Try to get from cache
            cached_result = cache_manager.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache_manager.set(cache_key, result)
            
            return result
        
        return wrapper
    return decorator




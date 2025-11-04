"""
Cache management for HTTP responses and data.
"""

import json
import hashlib
import time
from pathlib import Path
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class CacheManager:
    """Manages caching of HTTP responses and data."""
    
    def __init__(self, cache_path: str = "data/cache", ttl_seconds: int = 3600):
        self.cache_path = Path(cache_path)
        self.cache_path.mkdir(parents=True, exist_ok=True)
        self.ttl_seconds = ttl_seconds
    
    def _get_cache_key(self, url: str, params: Optional[Dict[str, Any]] = None) -> str:
        """Generate a cache key for a URL and parameters."""
        key_data = {'url': url, 'params': params or {}}
        key_string = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _get_cache_file(self, cache_key: str) -> Path:
        """Get the cache file path for a cache key."""
        return self.cache_path / f"{cache_key}.json"
    
    def get(self, url: str, params: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """Get cached data for a URL and parameters."""
        cache_key = self._get_cache_key(url, params)
        cache_file = self._get_cache_file(cache_key)
        
        if not cache_file.exists():
            return None
        
        try:
            with open(cache_file, 'r') as f:
                cached_data = json.load(f)
            
            # Check if cache is expired
            if time.time() - cached_data.get('timestamp', 0) > self.ttl_seconds:
                cache_file.unlink()  # Remove expired cache
                return None
            
            logger.debug(f"Cache hit for {url}")
            return cached_data.get('data')
        
        except Exception as e:
            logger.warning(f"Error reading cache for {url}: {e}")
            return None
    
    def set(self, url: str, data: Dict[str, Any], params: Optional[Dict[str, Any]] = None):
        """Cache data for a URL and parameters."""
        cache_key = self._get_cache_key(url, params)
        cache_file = self._get_cache_file(cache_key)
        
        try:
            cache_data = {
                'url': url,
                'params': params or {},
                'timestamp': time.time(),
                'data': data
            }
            
            with open(cache_file, 'w') as f:
                json.dump(cache_data, f, indent=2)
            
            logger.debug(f"Cached data for {url}")
        
        except Exception as e:
            logger.warning(f"Error caching data for {url}: {e}")
    
    def clear(self, url_pattern: Optional[str] = None):
        """Clear cache, optionally filtering by URL pattern."""
        if url_pattern:
            # Clear specific pattern
            for cache_file in self.cache_path.glob("*.json"):
                try:
                    with open(cache_file, 'r') as f:
                        cached_data = json.load(f)
                    if url_pattern in cached_data.get('url', ''):
                        cache_file.unlink()
                        logger.debug(f"Cleared cache for {cached_data.get('url')}")
                except Exception as e:
                    logger.warning(f"Error clearing cache file {cache_file}: {e}")
        else:
            # Clear all cache
            for cache_file in self.cache_path.glob("*.json"):
                cache_file.unlink()
            logger.info("Cleared all cache")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        cache_files = list(self.cache_path.glob("*.json"))
        total_size = sum(f.stat().st_size for f in cache_files)
        
        # Count expired entries
        expired_count = 0
        for cache_file in cache_files:
            try:
                with open(cache_file, 'r') as f:
                    cached_data = json.load(f)
                if time.time() - cached_data.get('timestamp', 0) > self.ttl_seconds:
                    expired_count += 1
            except:
                pass
        
        return {
            'total_files': len(cache_files),
            'total_size_bytes': total_size,
            'expired_entries': expired_count,
            'cache_path': str(self.cache_path)
        }

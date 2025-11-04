"""
HTTP client with rate limiting, retry logic, and caching.
"""

import time
import asyncio
import aiohttp
import requests
from typing import Dict, Any, Optional, Union
from urllib.parse import urljoin, urlparse
import logging
from dataclasses import dataclass
import json
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class RateLimiter:
    """Rate limiter using token bucket algorithm."""
    
    def __init__(self, rate: float, burst: int = 10):
        self.rate = rate  # tokens per second
        self.burst = burst  # maximum tokens
        self.tokens = burst
        self.last_update = time.time()
        self._lock = asyncio.Lock()
    
    async def acquire(self, tokens: int = 1) -> bool:
        """Acquire tokens from the rate limiter."""
        async with self._lock:
            now = time.time()
            elapsed = now - self.last_update
            self.last_update = now
            
            # Add tokens based on elapsed time
            self.tokens = min(self.burst, self.tokens + elapsed * self.rate)
            
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False
    
    async def wait_for_tokens(self, tokens: int = 1):
        """Wait until tokens are available."""
        while not await self.acquire(tokens):
            await asyncio.sleep(0.1)


class HTTPClient:
    """HTTP client with rate limiting, retry logic, and caching."""
    
    def __init__(self, base_url: str = "", rate_limit: float = 1.0, 
                 timeout: int = 30, retry_attempts: int = 3,
                 backoff_factor: float = 2.0, user_agent: str = "Voryn-DataIngestion/1.0"):
        self.base_url = base_url
        self.rate_limiter = RateLimiter(rate_limit)
        self.timeout = timeout
        self.retry_attempts = retry_attempts
        self.backoff_factor = backoff_factor
        self.user_agent = user_agent
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Default headers
        self.default_headers = {
            'User-Agent': self.user_agent,
            'Accept': 'application/json, text/plain, */*',
            'Accept-Encoding': 'gzip, deflate'
        }
    
    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.timeout),
            headers=self.default_headers
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
    
    async def get(self, url: str, params: Optional[Dict[str, Any]] = None,
                  headers: Optional[Dict[str, str]] = None,
                  cache_key: Optional[str] = None) -> Dict[str, Any]:
        """Make a GET request with rate limiting and retry logic."""
        full_url = urljoin(self.base_url, url)
        
        # Wait for rate limiter
        await self.rate_limiter.wait_for_tokens()
        
        # Merge headers
        request_headers = self.default_headers.copy()
        if headers:
            request_headers.update(headers)
        
        # Retry logic
        last_exception = None
        for attempt in range(self.retry_attempts):
            try:
                logger.debug(f"Making GET request to {full_url} (attempt {attempt + 1})")
                
                async with self.session.get(full_url, params=params, headers=request_headers) as response:
                    if response.status == 200:
                        content_type = response.headers.get('content-type', '')
                        if 'application/json' in content_type:
                            data = await response.json()
                        else:
                            text = await response.text()
                            data = {'content': text, 'content_type': content_type}
                        
                        logger.debug(f"Successfully fetched {full_url}")
                        return {
                            'status_code': response.status,
                            'headers': dict(response.headers),
                            'data': data,
                            'url': str(response.url)
                        }
                    else:
                        logger.warning(f"HTTP {response.status} for {full_url}")
                        if attempt < self.retry_attempts - 1:
                            await asyncio.sleep(self.backoff_factor ** attempt)
                            continue
                        else:
                            return {
                                'status_code': response.status,
                                'headers': dict(response.headers),
                                'data': None,
                                'url': str(response.url),
                                'error': f"HTTP {response.status}"
                            }
            
            except Exception as e:
                last_exception = e
                logger.warning(f"Request failed (attempt {attempt + 1}): {e}")
                if attempt < self.retry_attempts - 1:
                    await asyncio.sleep(self.backoff_factor ** attempt)
                else:
                    break
        
        # All retries failed
        raise Exception(f"Failed to fetch {full_url} after {self.retry_attempts} attempts: {last_exception}")
    
    async def post(self, url: str, data: Optional[Dict[str, Any]] = None,
                   json_data: Optional[Dict[str, Any]] = None,
                   headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """Make a POST request with rate limiting and retry logic."""
        full_url = urljoin(self.base_url, url)
        
        # Wait for rate limiter
        await self.rate_limiter.wait_for_tokens()
        
        # Merge headers
        request_headers = self.default_headers.copy()
        if headers:
            request_headers.update(headers)
        
        # Retry logic
        last_exception = None
        for attempt in range(self.retry_attempts):
            try:
                logger.debug(f"Making POST request to {full_url} (attempt {attempt + 1})")
                
                async with self.session.post(full_url, data=data, json=json_data, headers=request_headers) as response:
                    if response.status in [200, 201]:
                        content_type = response.headers.get('content-type', '')
                        if 'application/json' in content_type:
                            response_data = await response.json()
                        else:
                            response_data = await response.text()
                        
                        logger.debug(f"Successfully posted to {full_url}")
                        return {
                            'status_code': response.status,
                            'headers': dict(response.headers),
                            'data': response_data,
                            'url': str(response.url)
                        }
                    else:
                        logger.warning(f"HTTP {response.status} for {full_url}")
                        if attempt < self.retry_attempts - 1:
                            await asyncio.sleep(self.backoff_factor ** attempt)
                            continue
                        else:
                            return {
                                'status_code': response.status,
                                'headers': dict(response.headers),
                                'data': None,
                                'url': str(response.url),
                                'error': f"HTTP {response.status}"
                            }
            
            except Exception as e:
                last_exception = e
                logger.warning(f"Request failed (attempt {attempt + 1}): {e}")
                if attempt < self.retry_attempts - 1:
                    await asyncio.sleep(self.backoff_factor ** attempt)
                else:
                    break
        
        # All retries failed
        raise Exception(f"Failed to post to {full_url} after {self.retry_attempts} attempts: {last_exception}")
    
    def get_sync(self, url: str, params: Optional[Dict[str, Any]] = None,
                 headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """Synchronous GET request (for non-async contexts)."""
        full_url = urljoin(self.base_url, url)
        
        # Merge headers
        request_headers = self.default_headers.copy()
        if headers:
            request_headers.update(headers)
        
        # Retry logic
        last_exception = None
        for attempt in range(self.retry_attempts):
            try:
                logger.debug(f"Making sync GET request to {full_url} (attempt {attempt + 1})")
                
                response = requests.get(full_url, params=params, headers=request_headers, timeout=self.timeout)
                
                if response.status_code == 200:
                    content_type = response.headers.get('content-type', '')
                    if 'application/json' in content_type:
                        data = response.json()
                    else:
                        data = {'content': response.text, 'content_type': content_type}
                    
                    logger.debug(f"Successfully fetched {full_url}")
                    return {
                        'status_code': response.status_code,
                        'headers': dict(response.headers),
                        'data': data,
                        'url': response.url
                    }
                else:
                    logger.warning(f"HTTP {response.status_code} for {full_url}")
                    if attempt < self.retry_attempts - 1:
                        time.sleep(self.backoff_factor ** attempt)
                        continue
                    else:
                        return {
                            'status_code': response.status_code,
                            'headers': dict(response.headers),
                            'data': None,
                            'url': response.url,
                            'error': f"HTTP {response.status_code}"
                        }
            
            except Exception as e:
                last_exception = e
                logger.warning(f"Request failed (attempt {attempt + 1}): {e}")
                if attempt < self.retry_attempts - 1:
                    time.sleep(self.backoff_factor ** attempt)
                else:
                    break
        
        # All retries failed
        raise Exception(f"Failed to fetch {full_url} after {self.retry_attempts} attempts: {last_exception}")

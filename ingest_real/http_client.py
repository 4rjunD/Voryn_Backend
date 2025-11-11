"""
HTTP Client with Rate Limiting and Retry Logic

Provides robust HTTP client with token bucket rate limiting,
exponential backoff retry logic, and comprehensive error handling.
"""

import asyncio
import time
import random
from typing import Dict, Any, Optional, Union, List
from dataclasses import dataclass
import aiohttp
import logging
from urllib.parse import urljoin, urlparse

logger = logging.getLogger(__name__)

@dataclass
class RateLimitConfig:
    """Configuration for rate limiting."""
    requests_per_second: float
    burst_size: int = 10
    refill_rate: float = 1.0  # tokens per second

class TokenBucket:
    """Token bucket rate limiter implementation."""
    
    def __init__(self, config: RateLimitConfig):
        self.config = config
        self.tokens = config.burst_size
        self.last_refill = time.time()
        self._lock = asyncio.Lock()
    
    async def acquire(self, tokens: int = 1) -> bool:
        """
        Acquire tokens from the bucket.
        
        Args:
            tokens: Number of tokens to acquire
            
        Returns:
            True if tokens were acquired, False if bucket is empty
        """
        async with self._lock:
            now = time.time()
            time_passed = now - self.last_refill
            
            # Refill tokens based on time passed
            self.tokens = min(
                self.config.burst_size,
                self.tokens + time_passed * self.config.refill_rate
            )
            self.last_refill = now
            
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            
            return False
    
    async def wait_for_tokens(self, tokens: int = 1) -> None:
        """Wait until tokens are available."""
        while not await self.acquire(tokens):
            await asyncio.sleep(0.1)

@dataclass
class RetryConfig:
    """Configuration for retry logic."""
    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True
    retryable_status_codes: List[int] = None
    
    def __post_init__(self):
        if self.retryable_status_codes is None:
            self.retryable_status_codes = [429, 500, 502, 503, 504]

class HTTPClient:
    """HTTP client with rate limiting and retry logic."""
    
    def __init__(self, 
                 rate_limit_config: Optional[RateLimitConfig] = None,
                 retry_config: Optional[RetryConfig] = None,
                 timeout: int = 30,
                 headers: Optional[Dict[str, str]] = None):
        self.rate_limiter = TokenBucket(rate_limit_config or RateLimitConfig(1.0))
        self.retry_config = retry_config or RetryConfig()
        self.timeout = timeout
        self.default_headers = headers or {}
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self):
        """Async context manager entry."""
        await self._ensure_session()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
    
    async def _ensure_session(self):
        """Ensure HTTP session is created with optimized connection pooling."""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.timeout, connect=10)
            # Optimize connection pool for better performance
            connector = aiohttp.TCPConnector(
                limit=100,  # Max connections
                limit_per_host=30,  # Max connections per host
                ttl_dns_cache=300,  # DNS cache TTL
                use_dns_cache=True,
                keepalive_timeout=30,
                enable_cleanup_closed=True
            )
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                headers=self.default_headers,
                connector=connector
            )
    
    async def close(self):
        """Close the HTTP session."""
        if self._session and not self._session.closed:
            await self._session.close()
    
    def _calculate_delay(self, attempt: int) -> float:
        """Calculate delay for retry attempt."""
        delay = min(
            self.retry_config.base_delay * (self.retry_config.exponential_base ** attempt),
            self.retry_config.max_delay
        )
        
        if self.retry_config.jitter:
            # Add jitter to prevent thundering herd
            delay *= (0.5 + random.random() * 0.5)
        
        return delay
    
    def _should_retry(self, status_code: int, exception: Optional[Exception] = None) -> bool:
        """Determine if request should be retried."""
        if exception:
            # Retry on network errors
            return isinstance(exception, (aiohttp.ClientError, asyncio.TimeoutError))
        
        return status_code in self.retry_config.retryable_status_codes
    
    async def request(self,
                     method: str,
                     url: str,
                     params: Optional[Dict[str, Any]] = None,
                     headers: Optional[Dict[str, str]] = None,
                     json_data: Optional[Dict[str, Any]] = None,
                     data: Optional[Union[str, bytes]] = None,
                     **kwargs) -> aiohttp.ClientResponse:
        """
        Make HTTP request with rate limiting and retry logic.
        
        Args:
            method: HTTP method
            url: Request URL
            params: Query parameters
            headers: Request headers
            json_data: JSON data to send
            data: Raw data to send
            **kwargs: Additional arguments for aiohttp
            
        Returns:
            aiohttp.ClientResponse
            
        Raises:
            aiohttp.ClientError: If all retry attempts fail
        """
        await self._ensure_session()
        
        # Wait for rate limiter
        await self.rate_limiter.wait_for_tokens()
        
        # Merge headers
        request_headers = {**self.default_headers}
        if headers:
            request_headers.update(headers)
        
        last_exception = None
        
        for attempt in range(self.retry_config.max_attempts):
            try:
                logger.debug(f"Making {method} request to {url} (attempt {attempt + 1})")
                
                # Don't use context manager - we need to return the response
                # The caller (base connector) will read and close it
                response = await self._session.request(
                    method=method,
                    url=url,
                    params=params,
                    headers=request_headers,
                    json=json_data,
                    data=data,
                    **kwargs
                )
                
                # Check if we should retry
                if self._should_retry(response.status, None):
                    if attempt < self.retry_config.max_attempts - 1:
                        delay = self._calculate_delay(attempt)
                        logger.warning(f"Request failed with status {response.status}, retrying in {delay:.2f}s")
                        # Close this response before retrying
                        response.close()
                        await asyncio.sleep(delay)
                        continue
                
                # Success or non-retryable error - return response
                # Caller is responsible for reading content and closing
                return response
                    
            except Exception as e:
                last_exception = e
                
                if self._should_retry(0, e) and attempt < self.retry_config.max_attempts - 1:
                    delay = self._calculate_delay(attempt)
                    logger.warning(f"Request failed with exception {type(e).__name__}, retrying in {delay:.2f}s")
                    await asyncio.sleep(delay)
                    continue
                else:
                    # Non-retryable error or max attempts reached
                    break
        
        # All retry attempts failed
        if last_exception:
            raise last_exception
        else:
            raise aiohttp.ClientError(f"Request failed after {self.retry_config.max_attempts} attempts")
    
    async def get(self, url: str, **kwargs) -> aiohttp.ClientResponse:
        """Make GET request."""
        return await self.request("GET", url, **kwargs)
    
    async def post(self, url: str, **kwargs) -> aiohttp.ClientResponse:
        """Make POST request."""
        return await self.request("POST", url, **kwargs)
    
    async def put(self, url: str, **kwargs) -> aiohttp.ClientResponse:
        """Make PUT request."""
        return await self.request("PUT", url, **kwargs)
    
    async def delete(self, url: str, **kwargs) -> aiohttp.ClientResponse:
        """Make DELETE request."""
        return await self.request("DELETE", url, **kwargs)

class RateLimiter:
    """Simple rate limiter for managing multiple clients."""
    
    def __init__(self):
        self._clients: Dict[str, HTTPClient] = {}
    
    def get_client(self, 
                   source_name: str,
                   rate_limit: float = 1.0,
                   retry_config: Optional[RetryConfig] = None,
                   **kwargs) -> HTTPClient:
        """
        Get or create HTTP client for a source.
        
        Args:
            source_name: Name of the data source
            rate_limit: Requests per second
            retry_config: Retry configuration
            **kwargs: Additional client arguments
            
        Returns:
            HTTPClient instance
        """
        if source_name not in self._clients:
            rate_limit_config = RateLimitConfig(rate_limit)
            self._clients[source_name] = HTTPClient(
                rate_limit_config=rate_limit_config,
                retry_config=retry_config,
                **kwargs
            )
        
        return self._clients[source_name]
    
    async def close_all(self):
        """Close all HTTP clients."""
        for client in self._clients.values():
            try:
                await client.close()
            except Exception:
                pass  # Ignore errors during cleanup
        self._clients.clear()
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close_all()

# Global rate limiter
RATE_LIMITER = RateLimiter()

def get_http_client(source_name: str, **kwargs) -> HTTPClient:
    """Get HTTP client for a source."""
    return RATE_LIMITER.get_client(source_name, **kwargs)
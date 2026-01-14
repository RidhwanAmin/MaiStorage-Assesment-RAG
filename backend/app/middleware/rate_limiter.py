"""
Simple rate limiting middleware for FastAPI.
Limits the number of requests per IP address within a time window.
"""

import time
from collections import defaultdict
from typing import Dict, Tuple
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    In-memory rate limiter that tracks requests per IP address.

    For production with multiple instances, consider using Redis or similar.
    """

    def __init__(self, requests_per_minute: int = 10):
        """
        Initialize rate limiter.

        Args:
            requests_per_minute: Maximum number of requests allowed per IP per minute
        """
        self.requests_per_minute = requests_per_minute
        self.window_seconds = 60
        # Store: {ip: [(timestamp1, timestamp2, ...)]}
        self.request_history: Dict[str, list] = defaultdict(list)

    def is_rate_limited(self, ip: str) -> Tuple[bool, int]:
        """
        Check if an IP address has exceeded the rate limit.

        Args:
            ip: IP address to check

        Returns:
            Tuple of (is_limited: bool, remaining_requests: int)
        """
        current_time = time.time()

        # Get request history for this IP
        request_times = self.request_history[ip]

        # Remove requests outside the current window
        cutoff_time = current_time - self.window_seconds
        request_times = [t for t in request_times if t > cutoff_time]

        # Update the history
        self.request_history[ip] = request_times

        # Check if limit exceeded
        if len(request_times) >= self.requests_per_minute:
            return True, 0

        # Add current request
        request_times.append(current_time)
        remaining = self.requests_per_minute - len(request_times)

        return False, remaining

    def get_retry_after(self, ip: str) -> int:
        """
        Get the number of seconds until the rate limit resets.

        Args:
            ip: IP address

        Returns:
            Seconds until reset
        """
        request_times = self.request_history.get(ip, [])
        if not request_times:
            return 0

        oldest_request = min(request_times)
        reset_time = oldest_request + self.window_seconds
        retry_after = max(0, int(reset_time - time.time()))

        return retry_after


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware to apply rate limiting to FastAPI endpoints.
    """

    def __init__(self, app, requests_per_minute: int = 10):
        """
        Initialize rate limit middleware.

        Args:
            app: FastAPI application
            requests_per_minute: Maximum requests per IP per minute
        """
        super().__init__(app)
        self.rate_limiter = RateLimiter(requests_per_minute)
        logger.info(f"Rate limiter initialized: {requests_per_minute} requests/minute")

    async def dispatch(self, request: Request, call_next):
        """
        Process the request and apply rate limiting.

        Args:
            request: Incoming request
            call_next: Next middleware/endpoint

        Returns:
            Response or rate limit error
        """
        # Skip rate limiting for health check endpoints
        if request.url.path in ["/", "/health", "/api/config"]:
            return await call_next(request)

        # Get client IP (handle proxy headers)
        client_ip = self._get_client_ip(request)

        # Check rate limit
        is_limited, remaining = self.rate_limiter.is_rate_limited(client_ip)

        if is_limited:
            retry_after = self.rate_limiter.get_retry_after(client_ip)
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")

            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "Rate limit exceeded",
                    "message": f"Too many requests. Please try again in {retry_after} seconds.",
                    "retry_after": retry_after
                },
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(self.rate_limiter.requests_per_minute),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time()) + retry_after)
                }
            )

        # Add rate limit headers to response
        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.rate_limiter.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(remaining)

        return response

    def _get_client_ip(self, request: Request) -> str:
        """
        Extract client IP from request, handling proxy headers.

        Args:
            request: Incoming request

        Returns:
            Client IP address
        """
        # Check common proxy headers (Vercel uses x-forwarded-for)
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            # Take the first IP if multiple are present
            return forwarded_for.split(",")[0].strip()

        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()

        # Fallback to direct client
        if request.client:
            return request.client.host

        return "unknown"

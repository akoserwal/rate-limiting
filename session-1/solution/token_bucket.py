"""
Token Bucket Rate Limiter Implementation

This module implements a token bucket algorithm for rate limiting.
Tokens are added to a bucket at a fixed rate (refill_rate).
Each request consumes one token. If no tokens are available, the request is rejected.
"""

import time
from typing import Dict


class TokenBucket:
    """
    Token bucket rate limiter implementation.
    
    Attributes:
        capacity: Maximum number of tokens the bucket can hold
        refill_rate: Number of tokens added per second
        tokens: Current number of available tokens
        last_refill_time: Timestamp of last refill calculation
    """
    
    def __init__(self, capacity: int, refill_rate: float):
        """
        Initialize a token bucket.
        
        Args:
            capacity: Maximum number of tokens (bucket size)
            refill_rate: Tokens added per second
        
        Example:
            >>> bucket = TokenBucket(capacity=10, refill_rate=2)
            >>> # Allows burst of 10, then 2 requests per second sustained
        """
        if capacity <= 0:
            raise ValueError("Capacity must be positive")
        if refill_rate <= 0:
            raise ValueError("Refill rate must be positive")
        
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = float(capacity)  # Start with full bucket
        self.last_refill_time = time.time()
    
    def _refill(self) -> None:
        """
        Refill tokens based on elapsed time since last refill.
        
        Tokens are added continuously based on the refill rate.
        The token count is capped at the bucket capacity.
        """
        current_time = time.time()
        
        # Calculate elapsed time (handle clock adjustments)
        elapsed = max(0, current_time - self.last_refill_time)
        
        # Calculate tokens to add
        tokens_to_add = elapsed * self.refill_rate
        
        # Add tokens and cap at capacity
        self.tokens = min(self.capacity, self.tokens + tokens_to_add)
        
        # Update last refill time
        self.last_refill_time = current_time
    
    def allow_request(self) -> bool:
        """
        Check if a request should be allowed and consume a token if so.
        
        Returns:
            True if request is allowed (token was consumed)
            False if request is rejected (no tokens available)
        
        Example:
            >>> bucket = TokenBucket(capacity=5, refill_rate=1)
            >>> bucket.allow_request()  # 1st request
            True
            >>> bucket.allow_request()  # 2nd request
            True
        """
        # Refill tokens first
        self._refill()
        
        # Check if at least one token is available
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        
        return False
    
    def get_available_tokens(self) -> float:
        """
        Get the current number of available tokens.
        
        Returns:
            Current token count (after refill)
        
        Example:
            >>> bucket = TokenBucket(capacity=10, refill_rate=5)
            >>> bucket.get_available_tokens()
            10.0
        """
        self._refill()
        return self.tokens
    
    def get_rate_limit_headers(self) -> Dict[str, int]:
        """
        Get rate limit information in HTTP header format (RFC 6585).
        
        Returns:
            Dictionary with rate limit headers:
            - X-RateLimit-Limit: Request limit
            - X-RateLimit-Remaining: Remaining requests
            - X-RateLimit-Reset: Unix timestamp when limit resets
        
        Example:
            >>> bucket = TokenBucket(capacity=100, refill_rate=10)
            >>> headers = bucket.get_rate_limit_headers()
            >>> print(headers)
            {'X-RateLimit-Limit': 100, 'X-RateLimit-Remaining': 99, ...}
        """
        self._refill()
        
        # Calculate when bucket will be full again
        tokens_needed = self.capacity - self.tokens
        seconds_until_full = tokens_needed / self.refill_rate if self.refill_rate > 0 else 0
        reset_time = int(self.last_refill_time + seconds_until_full)
        
        return {
            'X-RateLimit-Limit': self.capacity,
            'X-RateLimit-Remaining': int(self.tokens),
            'X-RateLimit-Reset': reset_time
        }
    
    def __repr__(self) -> str:
        """String representation of the token bucket."""
        return (f"TokenBucket(capacity={self.capacity}, "
                f"refill_rate={self.refill_rate}, "
                f"tokens={self.tokens:.2f})")


class RateLimiterManager:
    """
    Manages rate limiters for multiple users/clients.
    
    Each user gets their own token bucket with the specified parameters.
    """
    
    def __init__(self, capacity: int, refill_rate: float):
        """
        Initialize the rate limiter manager.
        
        Args:
            capacity: Token bucket capacity for each user
            refill_rate: Refill rate for each user's bucket
        """
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.buckets: Dict[str, TokenBucket] = {}
    
    def allow_request(self, user_id: str) -> bool:
        """
        Check if a request from the specified user should be allowed.
        
        Args:
            user_id: Unique identifier for the user/client
        
        Returns:
            True if request is allowed, False otherwise
        
        Example:
            >>> manager = RateLimiterManager(capacity=10, refill_rate=1)
            >>> manager.allow_request("user123")
            True
            >>> manager.allow_request("user456")
            True
        """
        # Create bucket for new users
        if user_id not in self.buckets:
            self.buckets[user_id] = TokenBucket(self.capacity, self.refill_rate)
        
        return self.buckets[user_id].allow_request()
    
    def get_user_tokens(self, user_id: str) -> float:
        """
        Get available tokens for a specific user.
        
        Args:
            user_id: Unique identifier for the user/client
        
        Returns:
            Number of available tokens (or capacity if user not seen before)
        """
        if user_id not in self.buckets:
            return float(self.capacity)
        
        return self.buckets[user_id].get_available_tokens()
    
    def get_stats(self) -> Dict[str, int]:
        """
        Get statistics about the rate limiter.
        
        Returns:
            Dictionary with stats:
            - total_users: Number of unique users tracked
            - active_buckets: Number of active rate limit buckets
        """
        return {
            'total_users': len(self.buckets),
            'active_buckets': len(self.buckets)
        }
    
    def cleanup_idle_users(self, idle_threshold_seconds: float = 3600) -> int:
        """
        Remove buckets for users who haven't made requests recently.
        
        Args:
            idle_threshold_seconds: Remove users idle longer than this
        
        Returns:
            Number of users removed
        """
        current_time = time.time()
        users_to_remove = []
        
        for user_id, bucket in self.buckets.items():
            if current_time - bucket.last_refill_time > idle_threshold_seconds:
                users_to_remove.append(user_id)
        
        for user_id in users_to_remove:
            del self.buckets[user_id]
        
        return len(users_to_remove)


class TokenBucketWithMetrics(TokenBucket):
    """
    Token bucket with built-in metrics tracking.
    
    Tracks total requests, rejections, and provides statistics.
    """
    
    def __init__(self, capacity: int, refill_rate: float):
        """Initialize token bucket with metrics tracking."""
        super().__init__(capacity, refill_rate)
        self.total_requests = 0
        self.rejected_requests = 0
        self.allowed_requests = 0
    
    def allow_request(self) -> bool:
        """
        Check if request is allowed and track metrics.
        
        Returns:
            True if allowed, False if rejected
        """
        self.total_requests += 1
        allowed = super().allow_request()
        
        if allowed:
            self.allowed_requests += 1
        else:
            self.rejected_requests += 1
        
        return allowed
    
    def get_metrics(self) -> Dict[str, any]:
        """
        Get rate limiter metrics.
        
        Returns:
            Dictionary with metrics:
            - total_requests: Total number of requests
            - allowed_requests: Number of allowed requests
            - rejected_requests: Number of rejected requests
            - rejection_rate: Percentage of rejected requests
            - current_tokens: Current token count
        """
        rejection_rate = (
            (self.rejected_requests / self.total_requests * 100)
            if self.total_requests > 0
            else 0
        )
        
        return {
            'total_requests': self.total_requests,
            'allowed_requests': self.allowed_requests,
            'rejected_requests': self.rejected_requests,
            'rejection_rate': f"{rejection_rate:.2f}%",
            'current_tokens': self.get_available_tokens(),
            'capacity': self.capacity,
            'refill_rate': self.refill_rate
        }
    
    def reset_metrics(self) -> None:
        """Reset all metrics counters."""
        self.total_requests = 0
        self.allowed_requests = 0
        self.rejected_requests = 0


# Example usage
if __name__ == "__main__":
    print("=== Token Bucket Rate Limiter Demo ===\n")
    
    # Example 1: Basic usage
    print("Example 1: Basic Usage")
    bucket = TokenBucket(capacity=5, refill_rate=1)
    print(f"Created: {bucket}")
    
    for i in range(7):
        allowed = bucket.allow_request()
        status = "✓ ALLOWED" if allowed else "✗ REJECTED"
        print(f"Request {i+1}: {status} (tokens: {bucket.get_available_tokens():.2f})")
    
    # Example 2: Refill demonstration
    print("\n\nExample 2: Token Refill")
    bucket = TokenBucket(capacity=10, refill_rate=2)
    
    # Consume all tokens
    for _ in range(10):
        bucket.allow_request()
    
    print(f"After consuming all tokens: {bucket.get_available_tokens():.2f}")
    
    print("Waiting 2 seconds...")
    time.sleep(2)
    
    print(f"After 2 seconds (should refill ~4 tokens): {bucket.get_available_tokens():.2f}")
    
    # Example 3: Rate limit headers
    print("\n\nExample 3: Rate Limit Headers")
    bucket = TokenBucket(capacity=100, refill_rate=10)
    bucket.allow_request()
    headers = bucket.get_rate_limit_headers()
    
    for key, value in headers.items():
        print(f"{key}: {value}")
    
    # Example 4: Multi-user rate limiting
    print("\n\nExample 4: Multi-User Rate Limiting")
    manager = RateLimiterManager(capacity=3, refill_rate=1)
    
    users = ["alice", "bob", "alice", "bob", "alice"]
    for user in users:
        allowed = manager.allow_request(user)
        tokens = manager.get_user_tokens(user)
        status = "✓" if allowed else "✗"
        print(f"{status} User {user}: {tokens:.2f} tokens remaining")
    
    print(f"\nManager stats: {manager.get_stats()}")
    
    # Example 5: Metrics tracking
    print("\n\nExample 5: Metrics Tracking")
    metrics_bucket = TokenBucketWithMetrics(capacity=5, refill_rate=1)
    
    for i in range(10):
        metrics_bucket.allow_request()
    
    metrics = metrics_bucket.get_metrics()
    print("Metrics:")
    for key, value in metrics.items():
        print(f"  {key}: {value}")


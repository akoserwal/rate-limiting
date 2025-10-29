"""
Production-Ready Rate Limiter

Complete implementation with multi-tier limiting, monitoring, error handling,
and proper HTTP headers.
"""

import redis
import time
import logging
from datetime import datetime
from typing import Dict, Optional, Tuple
from dataclasses import dataclass

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class RateLimitResult:
    """Result of rate limit check."""
    allowed: bool
    reason: str
    tier_violated: Optional[str]
    headers: Dict[str, str]
    retry_after: int


class ProductionRateLimiter:
    """
    Production-ready multi-tier rate limiter.
    
    Implements:
    - Global limits (infrastructure protection)
    - User tier limits (fair allocation)
    - Endpoint limits (resource protection)
    """
    
    # Sliding Window Counter Lua script
    SLIDING_WINDOW_SCRIPT = """
    local key = KEYS[1]
    local limit = tonumber(ARGV[1])
    local window_size = tonumber(ARGV[2])
    local current_time = tonumber(ARGV[3])

    local state = redis.call('HMGET', key, 'prev_count', 'curr_count', 'window_start')
    local prev_count = tonumber(state[1]) or 0
    local curr_count = tonumber(state[2]) or 0
    local window_start = tonumber(state[3]) or current_time

    local elapsed = current_time - window_start

    if elapsed >= window_size then
        prev_count = curr_count
        curr_count = 0
        window_start = current_time
        elapsed = 0
    end

    local overlap_ratio = (window_size - elapsed) / window_size
    local weighted_count = (prev_count * overlap_ratio) + curr_count

    if weighted_count < limit then
        curr_count = curr_count + 1
        
        redis.call('HMSET', key, 'prev_count', prev_count, 
                   'curr_count', curr_count, 'window_start', window_start)
        redis.call('EXPIRE', key, window_size * 2)
        
        return {1, math.floor(limit - weighted_count)}  -- allowed, remaining
    else
        return {0, 0}  -- rejected, remaining
    end
    """
    
    def __init__(self, redis_client: redis.Redis):
        """Initialize production rate limiter."""
        self.redis = redis_client
        self.script_sha = self.redis.script_load(self.SLIDING_WINDOW_SCRIPT)
        
        # Define tier configurations
        self.config = {
            'global': {'limit': 100000, 'window': 1},
            'user_tiers': {
                'free': {'limit': 100, 'window': 3600},
                'pro': {'limit': 1000, 'window': 3600},
                'enterprise': {'limit': 10000, 'window': 3600}
            },
            'endpoints': {
                'GET': {'limit': 1000, 'window': 60},
                'POST': {'limit': 100, 'window': 60},
                'PUT': {'limit': 100, 'window': 60},
                'DELETE': {'limit': 10, 'window': 60}
            }
        }
    
    def _check_limit(self, key: str, limit: int, window: int) -> Tuple[bool, int]:
        """
        Check a single rate limit using Lua script.
        
        Returns:
            (allowed, remaining)
        """
        try:
            result = self.redis.evalsha(
                self.script_sha,
                1,
                key,
                limit,
                window,
                time.time()
            )
            return bool(result[0]), int(result[1])
        
        except redis.ConnectionError:
            logger.error("Redis connection error")
            raise
    
    def check_request(self, user_id: str, user_tier: str, 
                     endpoint: str, method: str) -> RateLimitResult:
        """
        Check request against all rate limit tiers.
        
        Args:
            user_id: Unique user identifier
            user_tier: User tier (free, pro, enterprise)
            endpoint: API endpoint
            method: HTTP method
        
        Returns:
            RateLimitResult with decision and metadata
        """
        try:
            # Check 1: Global limit
            global_config = self.config['global']
            allowed, remaining = self._check_limit(
                "global",
                global_config['limit'],
                global_config['window']
            )
            
            if not allowed:
                return self._build_result(
                    False, "Global rate limit exceeded", "global",
                    global_config['limit'], 0, global_config['window']
                )
            
            # Check 2: User tier limit
            tier_config = self.config['user_tiers'].get(user_tier, self.config['user_tiers']['free'])
            allowed, remaining = self._check_limit(
                f"user:{user_id}",
                tier_config['limit'],
                tier_config['window']
            )
            
            if not allowed:
                return self._build_result(
                    False, f"User {user_tier} tier limit exceeded", "user",
                    tier_config['limit'], 0, tier_config['window']
                )
            
            # Check 3: Endpoint limit
            endpoint_config = self.config['endpoints'].get(method, self.config['endpoints']['GET'])
            allowed, remaining = self._check_limit(
                f"endpoint:{user_id}:{endpoint}:{method}",
                endpoint_config['limit'],
                endpoint_config['window']
            )
            
            if not allowed:
                return self._build_result(
                    False, f"Endpoint {method} limit exceeded", "endpoint",
                    endpoint_config['limit'], 0, endpoint_config['window']
                )
            
            # All checks passed
            return self._build_result(
                True, "OK", None,
                tier_config['limit'], remaining, tier_config['window']
            )
        
        except redis.ConnectionError:
            # Fail open on Redis error
            logger.warning("Redis unavailable, allowing request (fail open)")
            return RateLimitResult(
                allowed=True,
                reason="redis_unavailable",
                tier_violated=None,
                headers={},
                retry_after=0
            )
    
    def _build_result(self, allowed: bool, reason: str, tier: Optional[str],
                     limit: int, remaining: int, window: int) -> RateLimitResult:
        """Build rate limit result with headers."""
        
        reset_time = int(time.time() + window)
        retry_after = window if not allowed else 0
        
        headers = {
            'X-RateLimit-Limit': str(limit),
            'X-RateLimit-Remaining': str(remaining),
            'X-RateLimit-Reset': str(reset_time),
        }
        
        if not allowed:
            headers['Retry-After'] = str(retry_after)
        
        return RateLimitResult(
            allowed=allowed,
            reason=reason,
            tier_violated=tier,
            headers=headers,
            retry_after=retry_after
        )


class RateLimiterWithMetrics(ProductionRateLimiter):
    """
    Rate limiter with comprehensive metrics tracking.
    """
    
    def __init__(self, redis_client: redis.Redis):
        """Initialize with metrics."""
        super().__init__(redis_client)
        
        self.metrics = {
            'total_requests': 0,
            'allowed_requests': 0,
            'rejected_requests': 0,
            'rejected_by_tier': {},
            'response_times': [],
        }
    
    def check_request(self, *args, **kwargs) -> RateLimitResult:
        """Check request and record metrics."""
        start_time = time.time()
        
        result = super().check_request(*args, **kwargs)
        
        latency_ms = (time.time() - start_time) * 1000
        
        # Update metrics
        self.metrics['total_requests'] += 1
        
        if result.allowed:
            self.metrics['allowed_requests'] += 1
        else:
            self.metrics['rejected_requests'] += 1
            tier = result.tier_violated or 'unknown'
            self.metrics['rejected_by_tier'][tier] = \
                self.metrics['rejected_by_tier'].get(tier, 0) + 1
        
        self.metrics['response_times'].append(latency_ms)
        
        return result
    
    def get_metrics(self) -> Dict:
        """Get current metrics."""
        response_times = sorted(self.metrics['response_times'])
        
        def percentile(data, p):
            if not data:
                return 0
            idx = int(len(data) * p)
            return data[min(idx, len(data) - 1)]
        
        rejection_rate = (
            self.metrics['rejected_requests'] / self.metrics['total_requests'] * 100
            if self.metrics['total_requests'] > 0 else 0
        )
        
        return {
            'total_requests': self.metrics['total_requests'],
            'allowed': self.metrics['allowed_requests'],
            'rejected': self.metrics['rejected_requests'],
            'rejection_rate': f"{rejection_rate:.2f}%",
            'rejected_by_tier': self.metrics['rejected_by_tier'],
            'latency_p50_ms': f"{percentile(response_times, 0.5):.2f}",
            'latency_p95_ms': f"{percentile(response_times, 0.95):.2f}",
            'latency_p99_ms': f"{percentile(response_times, 0.99):.2f}",
        }


class ResilientRateLimiter:
    """
    Rate limiter with local fallback for Redis failures.
    """
    
    def __init__(self, redis_client: redis.Redis):
        """Initialize with Redis and local fallback."""
        self.redis_limiter = ProductionRateLimiter(redis_client)
        
        # Local fallback using in-memory rate limiter
        self.local_fallback = {}  # user_id -> (tokens, last_refill)
        self.fallback_capacity = 100
        self.fallback_refill_rate = 1  # tokens per second
        
        self.redis_failures = 0
        self.max_failures = 3
    
    def check_request(self, user_id: str, user_tier: str, 
                     endpoint: str, method: str) -> RateLimitResult:
        """
        Check with automatic fallback on Redis failure.
        """
        try:
            result = self.redis_limiter.check_request(
                user_id, user_tier, endpoint, method
            )
            
            # Reset failure count on success
            self.redis_failures = 0
            return result
        
        except redis.ConnectionError:
            self.redis_failures += 1
            
            if self.redis_failures >= self.max_failures:
                logger.warning(f"Redis unavailable ({self.redis_failures} failures), using local fallback")
                return self._local_rate_limit(user_id)
            
            # For initial failures, fail open
            logger.warning("Redis error, failing open")
            return RateLimitResult(
                allowed=True,
                reason="redis_error_fail_open",
                tier_violated=None,
                headers={},
                retry_after=0
            )
    
    def _local_rate_limit(self, user_id: str) -> RateLimitResult:
        """Simple local token bucket fallback."""
        current_time = time.time()
        
        if user_id not in self.local_fallback:
            self.local_fallback[user_id] = (self.fallback_capacity, current_time)
        
        tokens, last_refill = self.local_fallback[user_id]
        
        # Refill tokens
        elapsed = current_time - last_refill
        tokens_to_add = elapsed * self.fallback_refill_rate
        tokens = min(self.fallback_capacity, tokens + tokens_to_add)
        
        # Check and consume
        if tokens >= 1:
            tokens -= 1
            self.local_fallback[user_id] = (tokens, current_time)
            
            return RateLimitResult(
                allowed=True,
                reason="local_fallback",
                tier_violated=None,
                headers={
                    'X-RateLimit-Limit': str(self.fallback_capacity),
                    'X-RateLimit-Remaining': str(int(tokens)),
                    'X-RateLimit-Reset': str(int(current_time + 60)),
                },
                retry_after=0
            )
        else:
            return RateLimitResult(
                allowed=False,
                reason="local_fallback_exceeded",
                tier_violated="local",
                headers={
                    'X-RateLimit-Limit': str(self.fallback_capacity),
                    'X-RateLimit-Remaining': '0',
                    'X-RateLimit-Reset': str(int(current_time + 60)),
                    'Retry-After': '60',
                },
                retry_after=60
            )


def build_429_response(result: RateLimitResult) -> Dict:
    """
    Build 429 Too Many Requests response.
    """
    return {
        'status': 429,
        'headers': result.headers,
        'body': {
            'error': {
                'code': 'rate_limit_exceeded',
                'message': result.reason,
                'retry_after': result.retry_after,
                'reset_at': datetime.fromtimestamp(
                    int(result.headers.get('X-RateLimit-Reset', time.time()))
                ).isoformat() if 'X-RateLimit-Reset' in result.headers else None
            }
        }
    }


# Example usage and demos
if __name__ == "__main__":
    print("=== Production Rate Limiter Demo ===\n")
    
    # Setup
    redis_client = redis.Redis(host='localhost', decode_responses=True)
    
    try:
        redis_client.ping()
        print("✓ Connected to Redis\n")
    except:
        print("✗ Redis not available, some demos will be skipped\n")
    
    # Demo 1: Multi-tier limiting
    print("Demo 1: Multi-Tier Rate Limiting")
    limiter = ProductionRateLimiter(redis_client)
    
    requests = [
        ('user1', 'free', '/api/users', 'GET'),
        ('user2', 'pro', '/api/data', 'POST'),
        ('user3', 'enterprise', '/api/admin', 'DELETE'),
    ]
    
    for user_id, tier, endpoint, method in requests:
        result = limiter.check_request(user_id, tier, endpoint, method)
        print(f"{method} {endpoint} ({tier}): {'✓' if result.allowed else '✗'} - {result.reason}")
    
    # Demo 2: Rate limit headers
    print("\n\nDemo 2: Rate Limit Headers")
    result = limiter.check_request('demo_user', 'free', '/api/test', 'GET')
    
    print("Headers:")
    for key, value in result.headers.items():
        print(f"  {key}: {value}")
    
    # Demo 3: Metrics
    print("\n\nDemo 3: Metrics Collection")
    metrics_limiter = RateLimiterWithMetrics(redis_client)
    
    # Simulate traffic
    for i in range(50):
        user = f"user{i % 5}"
        tier = 'free' if i % 3 == 0 else 'pro'
        metrics_limiter.check_request(user, tier, '/api/test', 'GET')
    
    metrics = metrics_limiter.get_metrics()
    print("Metrics:")
    for key, value in metrics.items():
        print(f"  {key}: {value}")
    
    # Demo 4: Resilient limiter
    print("\n\nDemo 4: Resilient Rate Limiter")
    resilient = ResilientRateLimiter(redis_client)
    
    result = resilient.check_request('test_user', 'pro', '/api/test', 'GET')
    print(f"Result: {'✓ Allowed' if result.allowed else '✗ Rejected'}")
    print(f"Reason: {result.reason}")
    
    # Demo 5: 429 Response
    print("\n\nDemo 5: 429 Response Format")
    
    # Force a rejection for demo
    for _ in range(200):
        limiter.check_request('demo_reject', 'free', '/api/test', 'GET')
    
    result = limiter.check_request('demo_reject', 'free', '/api/test', 'GET')
    
    if not result.allowed:
        response = build_429_response(result)
        print(f"Status: {response['status']}")
        print("Headers:")
        for k, v in response['headers'].items():
            print(f"  {k}: {v}")
        print("Body:")
        import json
        print(json.dumps(response['body'], indent=2))
    
    print("\n✓ All demos complete!")
    print("\n🎉 Production-ready rate limiter implemented successfully!")


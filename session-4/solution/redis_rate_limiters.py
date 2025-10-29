"""
Distributed Rate Limiters using Redis

Production-ready implementations of rate limiting algorithms using Redis
for distributed systems.
"""

import redis
import time
import os
from typing import Optional


class RedisFixedWindowCounter:
    """
    Distributed fixed window counter using Redis INCR.
    
    Uses atomic INCR command to prevent race conditions across multiple servers.
    """
    
    def __init__(self, redis_client: redis.Redis, limit: int, window_size: int):
        """
        Initialize Redis-based fixed window counter.
        
        Args:
            redis_client: Redis connection
            limit: Maximum requests per window
            window_size: Window duration in seconds
        """
        self.redis = redis_client
        self.limit = limit
        self.window_size = window_size
    
    def _get_window_key(self, user_id: str) -> str:
        """Generate Redis key for current window."""
        current_time = time.time()
        window_id = int(current_time / self.window_size)
        return f"rate_limit:fw:{user_id}:{window_id}"
    
    def allow_request(self, user_id: str) -> bool:
        """
        Check if request is allowed using Redis atomic INCR.
        
        Args:
            user_id: Unique user identifier
        
        Returns:
            True if allowed, False if rejected
        """
        key = self._get_window_key(user_id)
        
        try:
            # Atomic increment
            count = self.redis.incr(key)
            
            # Set expiration on first request
            if count == 1:
                self.redis.expire(key, self.window_size * 2)
            
            return count <= self.limit
        
        except redis.ConnectionError:
            # Fail open on Redis error
            print("Warning: Redis unavailable, allowing request")
            return True


class RedisSlidingWindowCounter:
    """
    Distributed sliding window counter using Lua script.
    
    Uses Lua script for atomic multi-step operations.
    """
    
    # Lua script for sliding window counter
    LUA_SCRIPT = """
    local key = KEYS[1]
    local limit = tonumber(ARGV[1])
    local window_size = tonumber(ARGV[2])
    local current_time = tonumber(ARGV[3])

    -- Get current state
    local state = redis.call('HMGET', key, 'prev_count', 'curr_count', 'window_start')
    local prev_count = tonumber(state[1]) or 0
    local curr_count = tonumber(state[2]) or 0
    local window_start = tonumber(state[3]) or current_time

    -- Check if window expired
    local elapsed = current_time - window_start

    if elapsed >= window_size then
        prev_count = curr_count
        curr_count = 0
        window_start = current_time
        elapsed = 0
    end

    -- Calculate weighted count
    local overlap_ratio = (window_size - elapsed) / window_size
    local weighted_count = (prev_count * overlap_ratio) + curr_count

    -- Check limit
    if weighted_count < limit then
        curr_count = curr_count + 1
        
        redis.call('HMSET', key,
                   'prev_count', prev_count,
                   'curr_count', curr_count,
                   'window_start', window_start)
        
        redis.call('EXPIRE', key, window_size * 2)
        
        return 1
    else
        return 0
    end
    """
    
    def __init__(self, redis_client: redis.Redis, limit: int, window_size: int):
        """
        Initialize Redis-based sliding window counter.
        
        Args:
            redis_client: Redis connection
            limit: Maximum requests per window
            window_size: Window duration in seconds
        """
        self.redis = redis_client
        self.limit = limit
        self.window_size = window_size
        self.script_sha = self._load_lua_script()
    
    def _load_lua_script(self) -> str:
        """Load and register Lua script with Redis."""
        return self.redis.script_load(self.LUA_SCRIPT)
    
    def allow_request(self, user_id: str) -> bool:
        """
        Check if request is allowed using Lua script.
        
        Args:
            user_id: Unique user identifier
        
        Returns:
            True if allowed, False if rejected
        """
        key = f"rate_limit:swc:{user_id}"
        
        try:
            result = self.redis.evalsha(
                self.script_sha,
                1,
                key,
                self.limit,
                self.window_size,
                time.time()
            )
            
            return result == 1
        
        except redis.ConnectionError:
            print("Warning: Redis unavailable, allowing request")
            return True


class RedisTokenBucket:
    """
    Distributed token bucket using Lua script.
    """
    
    LUA_SCRIPT = """
    local key = KEYS[1]
    local capacity = tonumber(ARGV[1])
    local refill_rate = tonumber(ARGV[2])
    local current_time = tonumber(ARGV[3])

    local state = redis.call('HMGET', key, 'tokens', 'last_refill')
    local tokens = tonumber(state[1]) or capacity
    local last_refill = tonumber(state[2]) or current_time

    -- Refill tokens
    local elapsed = current_time - last_refill
    local tokens_to_add = elapsed * refill_rate
    tokens = math.min(capacity, tokens + tokens_to_add)

    -- Check if request allowed
    if tokens >= 1 then
        tokens = tokens - 1
        
        redis.call('HMSET', key, 'tokens', tokens, 'last_refill', current_time)
        redis.call('EXPIRE', key, 3600)
        
        return 1
    else
        return 0
    end
    """
    
    def __init__(self, redis_client: redis.Redis, capacity: int, refill_rate: float):
        """
        Initialize Redis-based token bucket.
        
        Args:
            redis_client: Redis connection
            capacity: Maximum tokens
            refill_rate: Tokens added per second
        """
        self.redis = redis_client
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.script_sha = self.redis.script_load(self.LUA_SCRIPT)
    
    def allow_request(self, user_id: str) -> bool:
        """Check if request is allowed."""
        key = f"rate_limit:tb:{user_id}"
        
        try:
            result = self.redis.evalsha(
                self.script_sha,
                1,
                key,
                self.capacity,
                self.refill_rate,
                time.time()
            )
            
            return result == 1
        
        except redis.ConnectionError:
            print("Warning: Redis unavailable, allowing request")
            return True


class ResilientRateLimiter:
    """
    Rate limiter with local fallback for Redis failures.
    """
    
    def __init__(self, redis_client: redis.Redis, limit: int, window_size: int):
        """Initialize with Redis primary and local fallback."""
        self.redis_limiter = RedisSlidingWindowCounter(redis_client, limit, window_size)
        
        # Local fallback
        from token_bucket import TokenBucket
        self.local_limiter = TokenBucket(capacity=limit, refill_rate=limit/window_size)
        
        self.redis_available = True
    
    def allow_request(self, user_id: str) -> bool:
        """Try Redis first, fallback to local on failure."""
        try:
            return self.redis_limiter.allow_request(user_id)
        
        except redis.ConnectionError:
            if self.redis_available:
                print("⚠️  Redis connection lost, switching to local fallback")
                self.redis_available = False
            
            return self.local_limiter.allow_request()


# Connection pool management
class RedisConnectionManager:
    """Manages Redis connection pool."""
    
    _pool = None
    
    @classmethod
    def get_pool(cls, host='localhost', port=6379, max_connections=50):
        """Get or create connection pool."""
        if cls._pool is None:
            cls._pool = redis.ConnectionPool(
                host=host,
                port=port,
                max_connections=max_connections,
                decode_responses=True,
                socket_keepalive=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
        return cls._pool
    
    @classmethod
    def get_client(cls) -> redis.Redis:
        """Get Redis client from pool."""
        return redis.Redis(connection_pool=cls.get_pool())


# Example usage
if __name__ == "__main__":
    print("=== Redis Distributed Rate Limiters Demo ===\n")
    
    # Setup Redis connection
    try:
        redis_client = redis.Redis(
            host='localhost',
            port=6379,
            decode_responses=True
        )
        redis_client.ping()
        print("✓ Connected to Redis\n")
    except redis.ConnectionError:
        print("✗ Could not connect to Redis")
        print("  Make sure Redis is running: redis-server")
        exit(1)
    
    # Example 1: Fixed Window Counter
    print("Example 1: Redis Fixed Window Counter")
    fw_limiter = RedisFixedWindowCounter(redis_client, limit=5, window_size=10)
    
    for i in range(7):
        allowed = fw_limiter.allow_request("user123")
        print(f"Request {i+1}: {'✓' if allowed else '✗'}")
    
    # Example 2: Sliding Window Counter
    print("\n\nExample 2: Redis Sliding Window Counter")
    sw_limiter = RedisSlidingWindowCounter(redis_client, limit=10, window_size=2)
    
    # Make requests
    for _ in range(10):
        sw_limiter.allow_request("user456")
    
    print(f"Made 10 requests")
    
    # Try more (should reject)
    allowed = sw_limiter.allow_request("user456")
    print(f"11th request: {'✓ ALLOWED' if allowed else '✗ REJECTED'}")
    
    # Wait and retry
    time.sleep(1)
    allowed = sw_limiter.allow_request("user456")
    print(f"After 1s: {'✓ ALLOWED' if allowed else '✗ REJECTED'}")
    
    # Example 3: Token Bucket
    print("\n\nExample 3: Redis Token Bucket")
    tb_limiter = RedisTokenBucket(redis_client, capacity=5, refill_rate=1)
    
    for i in range(7):
        allowed = tb_limiter.allow_request("user789")
        print(f"Request {i+1}: {'✓' if allowed else '✗'}")
    
    # Example 4: Connection Pooling
    print("\n\nExample 4: Connection Pooling")
    
    # Create multiple clients from pool
    manager = RedisConnectionManager()
    
    client1 = manager.get_client()
    client2 = manager.get_client()
    
    limiter1 = RedisFixedWindowCounter(client1, limit=10, window_size=60)
    limiter2 = RedisFixedWindowCounter(client2, limit=10, window_size=60)
    
    # Both share the same limit (same user)
    limiter1.allow_request("shared_user")
    limiter2.allow_request("shared_user")
    
    print("✓ Multiple clients sharing connection pool")
    
    # Example 5: Resilient with Fallback
    print("\n\nExample 5: Resilient Rate Limiter")
    
    resilient = ResilientRateLimiter(redis_client, limit=10, window_size=60)
    
    # Normal operation
    allowed = resilient.allow_request("user_resilient")
    print(f"With Redis: {'✓ ALLOWED' if allowed else '✗ REJECTED'}")
    
    # Simulate Redis failure
    print("(Would fallback to local limiter if Redis fails)")
    
    print("\n✓ Demo complete!")


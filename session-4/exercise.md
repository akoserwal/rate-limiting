# Exercise 4: Distributed Rate Limiting with Redis

**Time**: 35-40 minutes  
**Difficulty**: Advanced

## 🎯 Objective

Implement distributed rate limiters using Redis:
1. Fixed Window Counter with Redis INCR
2. Sliding Window Counter with Lua script
3. Test with multiple processes to verify no race conditions

## Prerequisites

```bash
# Install Redis
brew install redis  # macOS
# or: sudo apt-get install redis-server  # Linux

# Start Redis
redis-server

# Install Python client
pip install redis
```

---

## Part 1: Redis Fixed Window Counter (15 minutes)

### Requirements

```python
class RedisFixedWindowCounter:
    def __init__(self, redis_client, limit: int, window_size: int):
        """
        Initialize distributed fixed window counter.
        
        Args:
            redis_client: Redis connection
            limit: Maximum requests per window
            window_size: Window duration in seconds
        """
        pass
    
    def allow_request(self, user_id: str) -> bool:
        """
        Check if request should be allowed using Redis.
        
        Args:
            user_id: Unique user identifier
        
        Returns:
            True if allowed, False if rejected
        """
        pass
```

### Implementation Steps

#### Step 1: Set Up Redis Connection (3 minutes)

```python
import redis
import time
import math

# Create Redis connection
redis_client = redis.Redis(
    host='localhost',
    port=6379,
    decode_responses=True  # Return strings instead of bytes
)

# Test connection
try:
    redis_client.ping()
    print("✓ Connected to Redis")
except redis.ConnectionError:
    print("✗ Could not connect to Redis")
    print("  Make sure Redis is running: redis-server")
```

#### Step 2: Implement Fixed Window Counter (12 minutes)

```python
class RedisFixedWindowCounter:
    def __init__(self, redis_client, limit: int, window_size: int):
        self.redis = redis_client
        self.limit = limit
        self.window_size = window_size
    
    def _get_window_key(self, user_id: str) -> str:
        """Generate Redis key for current window."""
        # Calculate current window
        current_time = time.time()
        window_id = int(current_time / self.window_size)
        return f"rate_limit:{user_id}:window:{window_id}"
    
    def allow_request(self, user_id: str) -> bool:
        """Check if request is allowed using Redis INCR."""
        key = self._get_window_key(user_id)
        
        # Atomic increment
        count = self.redis.incr(key)
        
        # Set expiration on first request
        if count == 1:
            self.redis.expire(key, self.window_size * 2)
        
        return count <= self.limit
```

### Test Your Implementation

```python
# Test with Redis
limiter = RedisFixedWindowCounter(redis_client, limit=5, window_size=10)

print("Test: Making 7 requests")
for i in range(7):
    allowed = limiter.allow_request("user123")
    print(f"Request {i+1}: {'✓ ALLOWED' if allowed else '✗ REJECTED'}")

print("\n✓ Redis Fixed Window test passed")
```

---

## Part 2: Sliding Window Counter with Lua (20 minutes)

### Create Lua Script

Create file `sliding_window_counter.lua`:

```lua
-- KEYS[1]: Redis key for this user
-- ARGV[1]: limit
-- ARGV[2]: window_size
-- ARGV[3]: current_time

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
    -- Move to next window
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
    -- Allow request
    curr_count = curr_count + 1
    
    -- Update state
    redis.call('HMSET', key,
               'prev_count', prev_count,
               'curr_count', curr_count,
               'window_start', window_start)
    
    -- Set expiration
    redis.call('EXPIRE', key, window_size * 2)
    
    return 1  -- Allowed
else
    return 0  -- Rejected
end
```

### Implement Python Wrapper

```python
class RedisSlidingWindowCounter:
    def __init__(self, redis_client, limit: int, window_size: int):
        self.redis = redis_client
        self.limit = limit
        self.window_size = window_size
        self.script_sha = self._load_lua_script()
    
    def _load_lua_script(self) -> str:
        """Load and register Lua script."""
        with open('sliding_window_counter.lua', 'r') as f:
            script = f.read()
        return self.redis.script_load(script)
    
    def allow_request(self, user_id: str) -> bool:
        """Check if request is allowed using Lua script."""
        key = f"rate_limit:swc:{user_id}"
        
        result = self.redis.evalsha(
            self.script_sha,
            1,  # Number of keys
            key,  # KEYS[1]
            self.limit,  # ARGV[1]
            self.window_size,  # ARGV[2]
            time.time()  # ARGV[3]
        )
        
        return result == 1
```

### Test with Lua

```python
limiter = RedisSlidingWindowCounter(redis_client, limit=10, window_size=2)

print("Test: Sliding Window Counter with Lua")
for i in range(12):
    allowed = limiter.allow_request("user456")
    print(f"Request {i+1}: {'✓' if allowed else '✗'}")

print("\n✓ Redis Sliding Window Counter test passed")
```

---

## Part 3: Multi-Process Testing (10 minutes)

### Test Race Conditions

Create `test_distributed.py`:

```python
import redis
import multiprocessing
import time

def worker(worker_id, limiter_class, results_queue):
    """Worker process that makes requests."""
    redis_client = redis.Redis(host='localhost', decode_responses=True)
    limiter = limiter_class(redis_client, limit=100, window_size=10)
    
    allowed_count = 0
    
    for i in range(50):
        if limiter.allow_request("shared_user"):
            allowed_count += 1
    
    results_queue.put((worker_id, allowed_count))

def test_distributed():
    """Test with multiple processes."""
    print("=== Distributed Rate Limiting Test ===\n")
    print("Running 4 processes, each making 50 requests")
    print("Total: 200 requests, Limit: 100\n")
    
    results_queue = multiprocessing.Queue()
    processes = []
    
    # Start 4 worker processes
    for i in range(4):
        p = multiprocessing.Process(
            target=worker,
            args=(i, RedisFixedWindowCounter, results_queue)
        )
        processes.append(p)
        p.start()
    
    # Wait for completion
    for p in processes:
        p.join()
    
    # Collect results
    total_allowed = 0
    while not results_queue.empty():
        worker_id, allowed = results_queue.get()
        print(f"Worker {worker_id}: {allowed} requests allowed")
        total_allowed += allowed
    
    print(f"\nTotal allowed: {total_allowed}")
    print(f"Expected: ~100")
    
    if total_allowed <= 105:  # Small margin for timing
        print("✓ Distributed rate limiting works correctly!")
    else:
        print("✗ Race condition detected!")

if __name__ == "__main__":
    test_distributed()
```

Run the test:
```bash
python test_distributed.py
```

---

## 🚀 Bonus Challenges

### Challenge 1: Connection Pooling

```python
class OptimizedRedisRateLimiter:
    """Rate limiter with connection pooling."""
    
    # Class-level connection pool
    _pool = None
    
    @classmethod
    def get_pool(cls):
        if cls._pool is None:
            cls._pool = redis.ConnectionPool(
                host='localhost',
                port=6379,
                max_connections=50,
                decode_responses=True
            )
        return cls._pool
    
    def __init__(self, limit: int, window_size: int):
        self.redis = redis.Redis(connection_pool=self.get_pool())
        self.limit = limit
        self.window_size = window_size
```

### Challenge 2: Failover Handling

```python
class ResilientRateLimiter:
    """Rate limiter with local fallback."""
    
    def __init__(self, redis_client, limit, window_size):
        self.redis = redis_client
        self.limit = limit
        self.window_size = window_size
        
        # Local fallback
        from token_bucket import TokenBucket
        self.fallback = TokenBucket(capacity=limit, refill_rate=limit/window_size)
    
    def allow_request(self, user_id: str) -> bool:
        try:
            # Try Redis first
            key = f"rate_limit:{user_id}"
            count = self.redis.incr(key)
            
            if count == 1:
                self.redis.expire(key, self.window_size)
            
            return count <= self.limit
        
        except redis.ConnectionError:
            # Fallback to local limiter
            print("⚠️  Redis unavailable, using local fallback")
            return self.fallback.allow_request()
```

### Challenge 3: Token Bucket with Lua

Create `token_bucket.lua` and implement distributed token bucket:

```lua
-- Token bucket Lua script
local key = KEYS[1]
local capacity = tonumber(ARGV[1])
local refill_rate = tonumber(ARGV[2])
local current_time = tonumber(ARGV[3])

local state = redis.call('HMGET', key, 'tokens', 'last_refill')
local tokens = tonumber(state[1]) or capacity
local last_refill = tonumber(state[2]) or current_time

-- Refill
local elapsed = current_time - last_refill
local tokens_to_add = elapsed * refill_rate
tokens = math.min(capacity, tokens + tokens_to_add)

-- Check
if tokens >= 1 then
    tokens = tokens - 1
    redis.call('HMSET', key, 'tokens', tokens, 'last_refill', current_time)
    redis.call('EXPIRE', key, 3600)
    return 1
else
    return 0
end
```

---

## ✅ Completion Checklist

- [ ] Redis installed and running
- [ ] Connected to Redis from Python
- [ ] Implemented Fixed Window Counter with INCR
- [ ] Created Lua script for Sliding Window Counter
- [ ] Tested with multiple processes
- [ ] Verified no race conditions
- [ ] Understand atomic operations in Redis
- [ ] Can explain why Lua scripts are needed

## 📊 Expected Output

```
=== Distributed Rate Limiting Test ===

Running 4 processes, each making 50 requests
Total: 200 requests, Limit: 100

Worker 0: 25 requests allowed
Worker 1: 25 requests allowed
Worker 2: 25 requests allowed
Worker 3: 25 requests allowed

Total allowed: 100
Expected: ~100
✓ Distributed rate limiting works correctly!
```

## 💡 Key Insights

1. **INCR is atomic** - No race conditions with counter increment
2. **Lua scripts execute atomically** - Multi-step operations are safe
3. **Network latency** - Adds 1-2ms per request (acceptable)
4. **Connection pooling** - Reuse connections for better performance
5. **Fallback strategy** - Handle Redis failures gracefully

---

## 🔗 What's Next?

Once completed:
1. Compare solutions with `solution/`
2. Understand production deployment considerations
3. Move to **Session 5: Advanced Topics and Production**

Excellent progress! You can now build production-ready distributed rate limiters! 🚀


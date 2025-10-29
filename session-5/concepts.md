# Production Rate Limiting - Advanced Topics

## Multi-Tier Rate Limiting

### Why Multiple Tiers?

Different resources need different limits:

```
Use Case: API Service

Global Tier: Protect infrastructure
  → 100,000 requests/sec (total)

User Tier: Fair allocation
  → Free: 100 requests/hour
  → Pro: 1000 requests/hour
  → Enterprise: 10,000 requests/hour

Endpoint Tier: Resource protection
  → GET /users: 1000 req/min (cheap)
  → POST /users: 100 req/min (expensive)
  → DELETE /users: 10 req/min (dangerous)
```

### Implementation Pattern

```python
class MultiTierRateLimiter:
    """
    Applies multiple rate limits in hierarchy.
    Request must pass ALL tiers.
    """
    
    def __init__(self, redis_client):
        self.redis = redis_client
        
        # Global limiter
        self.global_limiter = RedisSlidingWindowCounter(
            redis_client, limit=100000, window_size=1
        )
        
        # User tier limiters
        self.user_limits = {
            'free': RedisSlidingWindowCounter(redis_client, 100, 3600),
            'pro': RedisSlidingWindowCounter(redis_client, 1000, 3600),
            'enterprise': RedisSlidingWindowCounter(redis_client, 10000, 3600)
        }
        
        # Endpoint limiters
        self.endpoint_limits = {
            'GET': RedisSlidingWindowCounter(redis_client, 1000, 60),
            'POST': RedisSlidingWindowCounter(redis_client, 100, 60),
            'DELETE': RedisSlidingWindowCounter(redis_client, 10, 60)
        }
    
    def allow_request(self, user_id: str, user_tier: str, 
                     endpoint: str, method: str) -> tuple:
        """
        Check request against all tiers.
        
        Returns:
            (allowed: bool, reason: str)
        """
        # Check global limit
        if not self.global_limiter.allow_request("global"):
            return False, "Global rate limit exceeded"
        
        # Check user limit
        user_limiter = self.user_limits.get(user_tier)
        if not user_limiter.allow_request(user_id):
            return False, f"User {user_tier} limit exceeded"
        
        # Check endpoint limit
        endpoint_key = f"{user_id}:{endpoint}:{method}"
        endpoint_limiter = self.endpoint_limits.get(method)
        if not endpoint_limiter.allow_request(endpoint_key):
            return False, f"Endpoint {method} {endpoint} limit exceeded"
        
        return True, "OK"
```

### Decision Flow

```
Request arrives
    │
    ▼
┌─────────────────┐
│ Global Limit    │
│ 100k req/sec    │
└────┬────────────┘
     │ Pass
     ▼
┌─────────────────┐
│ User Tier Limit │
│ Pro: 1000/hour  │
└────┬────────────┘
     │ Pass
     ▼
┌─────────────────┐
│ Endpoint Limit  │
│ POST: 100/min   │
└────┬────────────┘
     │ Pass
     ▼
   Allow
   Request
```

### Complete Flow Diagram

```mermaid
flowchart TD
    Start([Request Arrives]) --> Extract[Extract:<br/>- User ID<br/>- User Tier<br/>- Endpoint<br/>- Method]
    
    Extract --> Tier1{Tier 1:<br/>Global Limit<br/>100k req/sec}
    
    Tier1 -->|Pass ✅| Tier2{Tier 2:<br/>User Tier Limit<br/>Free: 100/hour<br/>Pro: 1000/hour}
    Tier1 -->|Fail ❌| Reject1[429: Global<br/>limit exceeded]
    
    Tier2 -->|Pass ✅| Tier3{Tier 3:<br/>Endpoint Limit<br/>GET: 1000/min<br/>POST: 100/min}
    Tier2 -->|Fail ❌| Reject2[429: User<br/>limit exceeded]
    
    Tier3 -->|Pass ✅| Allow[✅ Allow Request<br/>Add rate limit headers]
    Tier3 -->|Fail ❌| Reject3[429: Endpoint<br/>limit exceeded]
    
    Allow --> Process[Process Request]
    Reject1 --> End([Return 429])
    Reject2 --> End
    Reject3 --> End
    Process --> End2([Return 200])
    
    style Allow fill:#90EE90
    style Reject1 fill:#FFB6C1
    style Reject2 fill:#FFB6C1
    style Reject3 fill:#FFB6C1
    style Process fill:#87CEEB
```

### Multi-Tier Architecture

```mermaid
graph TB
    subgraph Global Tier
        G[Global Limiter<br/>100,000 req/sec<br/>Protects infrastructure]
    end
    
    subgraph User Tier
        U1[Free: 100/hour]
        U2[Pro: 1000/hour]
        U3[Enterprise: 10k/hour]
    end
    
    subgraph Endpoint Tier
        E1[GET: 1000/min]
        E2[POST: 100/min]
        E3[DELETE: 10/min]
    end
    
    G --> U1 & U2 & U3
    U1 --> E1 & E2 & E3
    U2 --> E1 & E2 & E3
    U3 --> E1 & E2 & E3
    
    style G fill:#FF6B6B
    style U1 fill:#87CEEB
    style U2 fill:#90EE90
    style U3 fill:#FFD700
```

### Request Processing with Headers

```mermaid
sequenceDiagram
    participant C as Client
    participant API as API Gateway
    participant G as Global Limiter
    participant U as User Limiter
    participant E as Endpoint Limiter
    participant H as Handler
    
    C->>API: POST /api/users
    API->>G: Check global limit
    
    alt Global Limit Exceeded
        G-->>API: ❌ Rejected
        API-->>C: 429 Global limit exceeded
    else Global OK
        G-->>API: ✅ Pass
        API->>U: Check user tier limit
        
        alt User Limit Exceeded
            U-->>API: ❌ Rejected
            API-->>C: 429 User limit exceeded
        else User OK
            U-->>API: ✅ Pass
            API->>E: Check endpoint limit
            
            alt Endpoint Limit Exceeded
                E-->>API: ❌ Rejected
                API-->>C: 429 Endpoint limit exceeded
            else Endpoint OK
                E-->>API: ✅ Pass
                API->>H: Process request
                H-->>API: Success
                API-->>C: 200 OK + Rate limit headers
            end
        end
    end
```

---

## Rate Limit Headers (RFC 6585)

### Standard Headers

```http
HTTP/1.1 200 OK
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 42
X-RateLimit-Reset: 1640995200
```

When limit exceeded:

```http
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1640995260
Retry-After: 60
Content-Type: application/json

{
  "error": {
    "code": "rate_limit_exceeded",
    "message": "Rate limit exceeded. Try again in 60 seconds.",
    "limit": 100,
    "remaining": 0,
    "reset_at": "2021-12-31T23:01:00Z"
  }
}
```

### Implementation

```python
def get_rate_limit_headers(limiter, user_id: str) -> dict:
    """Generate rate limit headers."""
    
    # Get current state
    count = limiter.get_current_count(user_id)
    remaining = max(0, limiter.limit - count)
    
    # Calculate reset time
    if hasattr(limiter, 'get_reset_time'):
        reset = int(limiter.get_reset_time())
    else:
        reset = int(time.time() + limiter.window_size)
    
    return {
        'X-RateLimit-Limit': str(limiter.limit),
        'X-RateLimit-Remaining': str(remaining),
        'X-RateLimit-Reset': str(reset),
    }

def rate_limit_response(limiter, user_id: str):
    """Create 429 response with headers."""
    
    headers = get_rate_limit_headers(limiter, user_id)
    
    # Add Retry-After
    retry_after = int(headers['X-RateLimit-Reset']) - int(time.time())
    headers['Retry-After'] = str(max(0, retry_after))
    
    body = {
        "error": {
            "code": "rate_limit_exceeded",
            "message": f"Rate limit exceeded. Try again in {retry_after} seconds.",
            "limit": int(headers['X-RateLimit-Limit']),
            "remaining": 0,
            "reset_at": datetime.fromtimestamp(
                int(headers['X-RateLimit-Reset'])
            ).isoformat()
        }
    }
    
    return 429, headers, body
```

### Draft Standards

New proposed standard (draft-ietf-httpapi-ratelimit):

```http
RateLimit-Limit: 100
RateLimit-Remaining: 42
RateLimit-Reset: 60
```

Support both for compatibility:

```python
headers = {
    # Legacy (X- prefix)
    'X-RateLimit-Limit': '100',
    'X-RateLimit-Remaining': '42',
    'X-RateLimit-Reset': '1640995200',
    
    # New standard
    'RateLimit-Limit': '100',
    'RateLimit-Remaining': '42',
    'RateLimit-Reset': '60',  # Seconds until reset
}
```

---

## Monitoring and Observability

### Key Metrics

```python
class RateLimiterMetrics:
    """Collect and expose rate limiter metrics."""
    
    def __init__(self):
        self.total_requests = 0
        self.allowed_requests = 0
        self.rejected_requests = 0
        self.rejection_reasons = {}  # reason -> count
        self.response_times = []  # For latency tracking
    
    def record_request(self, allowed: bool, reason: str, 
                      latency_ms: float):
        """Record a request."""
        self.total_requests += 1
        
        if allowed:
            self.allowed_requests += 1
        else:
            self.rejected_requests += 1
            self.rejection_reasons[reason] = \
                self.rejection_reasons.get(reason, 0) + 1
        
        self.response_times.append(latency_ms)
    
    def get_metrics(self) -> dict:
        """Get current metrics."""
        rejection_rate = (
            self.rejected_requests / self.total_requests * 100
            if self.total_requests > 0 else 0
        )
        
        response_times = sorted(self.response_times)
        
        return {
            'total_requests': self.total_requests,
            'allowed': self.allowed_requests,
            'rejected': self.rejected_requests,
            'rejection_rate': f"{rejection_rate:.2f}%",
            'rejection_reasons': self.rejection_reasons,
            'latency_p50': self._percentile(response_times, 0.5),
            'latency_p95': self._percentile(response_times, 0.95),
            'latency_p99': self._percentile(response_times, 0.99),
        }
    
    @staticmethod
    def _percentile(sorted_list, percentile):
        """Calculate percentile."""
        if not sorted_list:
            return 0
        idx = int(len(sorted_list) * percentile)
        return sorted_list[min(idx, len(sorted_list) - 1)]
```

### Prometheus Integration

```python
from prometheus_client import Counter, Histogram, Gauge

# Define metrics
requests_total = Counter(
    'rate_limiter_requests_total',
    'Total requests',
    ['result', 'tier']  # Labels
)

requests_rejected = Counter(
    'rate_limiter_rejected_total',
    'Rejected requests',
    ['reason']
)

latency = Histogram(
    'rate_limiter_latency_seconds',
    'Request latency',
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1]
)

redis_health = Gauge(
    'rate_limiter_redis_healthy',
    'Redis connection health'
)

# Record metrics
def rate_limit_with_metrics(limiter, user_id):
    start = time.time()
    
    try:
        allowed = limiter.allow_request(user_id)
        
        # Record success
        requests_total.labels(
            result='allowed' if allowed else 'rejected',
            tier='user'
        ).inc()
        
        if not allowed:
            requests_rejected.labels(reason='limit_exceeded').inc()
        
        latency.observe(time.time() - start)
        redis_health.set(1)
        
        return allowed
    
    except Exception as e:
        requests_rejected.labels(reason='error').inc()
        redis_health.set(0)
        raise
```

### Logging

```python
import logging
import json

logger = logging.getLogger('rate_limiter')

def structured_log(user_id, endpoint, allowed, reason, **extra):
    """Log with structured data."""
    
    log_data = {
        'timestamp': time.time(),
        'user_id': user_id,
        'endpoint': endpoint,
        'allowed': allowed,
        'reason': reason,
        **extra
    }
    
    if allowed:
        logger.info(json.dumps(log_data))
    else:
        logger.warning(json.dumps(log_data))

# Usage
structured_log(
    user_id='user123',
    endpoint='/api/users',
    allowed=False,
    reason='user_limit_exceeded',
    limit=100,
    current_count=101
)
```

---

## Error Handling and Resilience

### Failure Modes

1. **Redis Connection Failure**
   ```python
   try:
       result = redis.incr(key)
   except redis.ConnectionError:
       # Decision: Fail open or closed?
       return True  # Fail open: allow request
       # return False  # Fail closed: reject request
   ```

2. **Redis Timeout**
   ```python
   try:
       result = redis.incr(key, timeout=0.1)
   except redis.TimeoutError:
       # Redis slow, use local fallback
       return local_limiter.allow_request()
   ```

3. **Lua Script Error**
   ```python
   try:
       result = redis.evalsha(script_sha, ...)
   except redis.exceptions.NoScriptError:
       # Script not loaded, reload and retry
       script_sha = redis.script_load(script)
       result = redis.evalsha(script_sha, ...)
   ```

### Circuit Breaker Pattern

```python
class CircuitBreaker:
    """Protect against cascading failures."""
    
    def __init__(self, failure_threshold=5, timeout=60):
        self.failure_count = 0
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.state = 'CLOSED'  # CLOSED, OPEN, HALF_OPEN
        self.last_failure_time = 0
    
    def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker."""
        
        # Check if circuit should close
        if self.state == 'OPEN':
            if time.time() - self.last_failure_time > self.timeout:
                self.state = 'HALF_OPEN'
                self.failure_count = 0
            else:
                raise Exception("Circuit breaker OPEN")
        
        try:
            result = func(*args, **kwargs)
            
            # Success - reset if half-open
            if self.state == 'HALF_OPEN':
                self.state = 'CLOSED'
                self.failure_count = 0
            
            return result
        
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.failure_count >= self.failure_threshold:
                self.state = 'OPEN'
            
            raise

# Usage
breaker = CircuitBreaker()

def rate_limit_with_breaker(user_id):
    try:
        return breaker.call(redis_limiter.allow_request, user_id)
    except:
        # Circuit open, use fallback
        return local_limiter.allow_request()
```

---

## Performance Optimization

### 1. Connection Pooling

```python
# ❌ Bad: New connection each time
def rate_limit():
    r = redis.Redis()
    return r.incr('key')

# ✅ Good: Reuse connections
pool = redis.ConnectionPool(
    host='localhost',
    max_connections=50,
    socket_keepalive=True
)
r = redis.Redis(connection_pool=pool)

def rate_limit():
    return r.incr('key')
```

### 2. Pipeline Batching

```python
# Check multiple users at once
def rate_limit_batch(user_ids):
    pipe = redis.pipeline()
    
    for user_id in user_ids:
        key = f"rate_limit:{user_id}"
        pipe.incr(key)
        pipe.expire(key, 60)
    
    results = pipe.execute()
    
    # Process results
    return [count <= limit for count in results[::2]]
```

### 3. Local Caching

```python
from functools import lru_cache

class CachedRateLimiter:
    """Cache rate limit checks for very short duration."""
    
    def __init__(self, redis_limiter, cache_ttl=1):
        self.redis_limiter = redis_limiter
        self.cache_ttl = cache_ttl
        self.cache = {}
    
    def allow_request(self, user_id):
        current_time = time.time()
        
        # Check cache
        if user_id in self.cache:
            cached_time, cached_result = self.cache[user_id]
            if current_time - cached_time < self.cache_ttl:
                return cached_result
        
        # Query Redis
        result = self.redis_limiter.allow_request(user_id)
        
        # Update cache
        self.cache[user_id] = (current_time, result)
        
        return result
```

---

## Testing Strategies

### Unit Tests

```python
import pytest
import time

def test_token_bucket_basic():
    """Test basic token bucket behavior."""
    bucket = TokenBucket(capacity=5, refill_rate=1)
    
    # Should allow 5 requests
    for _ in range(5):
        assert bucket.allow_request() == True
    
    # 6th should be rejected
    assert bucket.allow_request() == False

def test_boundary_burst_prevention():
    """Test that sliding window prevents boundary burst."""
    swc = SlidingWindowCounter(limit=10, window_size=2)
    
    # Fill up
    for _ in range(10):
        swc.allow_request()
    
    # Should reject immediately
    assert swc.allow_request() == False
    
    # Should still reject after 1 second
    time.sleep(1)
    assert swc.allow_request() == False
    
    # Should allow after 2+ seconds
    time.sleep(1.1)
    assert swc.allow_request() == True
```

### Integration Tests

```python
def test_redis_distributed():
    """Test distributed rate limiting with Redis."""
    redis_client = redis.Redis()
    limiter = RedisFixedWindowCounter(redis_client, limit=10, window_size=60)
    
    # Clean up
    redis_client.flushdb()
    
    # Test
    for i in range(10):
        assert limiter.allow_request("test_user") == True
    
    assert limiter.allow_request("test_user") == False
```

### Load Tests

```python
import concurrent.futures

def load_test_rate_limiter(limiter, users=100, requests_per_user=50):
    """Load test with multiple concurrent users."""
    
    def make_requests(user_id):
        allowed = 0
        for _ in range(requests_per_user):
            if limiter.allow_request(f"user_{user_id}"):
                allowed += 1
        return allowed
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        results = list(executor.map(make_requests, range(users)))
    
    total_allowed = sum(results)
    print(f"Total allowed: {total_allowed}")
    print(f"Total attempted: {users * requests_per_user}")
    print(f"Rejection rate: {(1 - total_allowed/(users*requests_per_user))*100:.1f}%")
```

---

## Production Deployment Checklist

### Pre-Deployment

- [ ] Load test with expected traffic
- [ ] Test Redis failover scenarios
- [ ] Verify monitoring dashboards
- [ ] Set up alerts
- [ ] Document rate limits in API docs
- [ ] Review security implications

### Redis Setup

- [ ] Redis cluster for high availability
- [ ] Persistence configured (RDB/AOF)
- [ ] Memory limits set
- [ ] Eviction policy configured
- [ ] Monitoring enabled
- [ ] Backup strategy in place

### Application

- [ ] Connection pooling enabled
- [ ] Timeouts configured
- [ ] Error handling tested
- [ ] Logging configured
- [ ] Metrics exported
- [ ] Health checks implemented

### Deployment

- [ ] Gradual rollout (canary/blue-green)
- [ ] Monitor error rates
- [ ] Watch latency metrics
- [ ] Verify Redis load
- [ ] Test rollback procedure

---

## Best Practices Summary

✅ **Architecture**:
- Use Sliding Window Counter for production
- Implement multi-tier limits
- Deploy Redis cluster for HA

✅ **Headers**:
- Always include rate limit headers
- Use RFC 6585 standards
- Provide clear error messages

✅ **Monitoring**:
- Track rejection rates
- Monitor latency (P50, P95, P99)
- Alert on anomalies

✅ **Resilience**:
- Handle Redis failures gracefully
- Use circuit breakers
- Implement fallbacks

✅ **Performance**:
- Use connection pooling
- Optimize Lua scripts
- Consider caching for hot paths

✅ **Testing**:
- Unit test algorithms
- Integration test with Redis
- Load test under realistic conditions

---

Ready to build a production system? Head to `exercise.md`!


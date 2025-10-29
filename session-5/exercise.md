# Exercise 5: Production-Ready Rate Limiter

**Time**: 40 minutes  
**Difficulty**: Advanced

## 🎯 Objective

Build a complete production-ready rate limiting system with:
1. Multi-tier rate limiting
2. Proper HTTP headers
3. Monitoring and metrics
4. Error handling and fallbacks
5. Comprehensive testing

---

## Part 1: Multi-Tier Rate Limiter (15 minutes)

### Requirements

Build a system that enforces:
- Global limit (infrastructure protection)
- User tier limits (fair allocation)
- Endpoint limits (resource protection)

### Implementation

```python
import redis
import time
from datetime import datetime

class ProductionRateLimiter:
    """
    Production-ready multi-tier rate limiter.
    """
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        
        # Define limiters for each tier
        # TODO: Initialize global, user, and endpoint limiters
        pass
    
    def check_request(self, user_id: str, user_tier: str, 
                     endpoint: str, method: str) -> dict:
        """
        Check if request should be allowed.
        
        Returns:
            {
                'allowed': bool,
                'reason': str,
                'headers': dict,
                'retry_after': int
            }
        """
        # TODO: Implement multi-tier checking
        pass
```

**Hint**: Check each tier in order (global → user → endpoint)

---

## Part 2: HTTP Headers (10 minutes)

### Add Standard Headers

```python
def build_rate_limit_headers(limiter, identifier: str) -> dict:
    """
    Build RFC 6585 compliant rate limit headers.
    
    Returns:
        {
            'X-RateLimit-Limit': '100',
            'X-RateLimit-Remaining': '42',
            'X-RateLimit-Reset': '1640995200',
            'Retry-After': '60'  # Only if rate limited
        }
    """
    # TODO: Implement header generation
    pass

def build_429_response(headers: dict, reason: str) -> dict:
    """
    Build 429 Too Many Requests response.
    
    Returns:
        {
            'status': 429,
            'headers': dict,
            'body': dict
        }
    """
    # TODO: Build complete 429 response
    pass
```

### Test Your Headers

```python
# Simulate API endpoint
def api_endpoint(request):
    limiter = ProductionRateLimiter(redis_client)
    
    result = limiter.check_request(
        user_id=request['user_id'],
        user_tier=request['tier'],
        endpoint=request['path'],
        method=request['method']
    )
    
    if result['allowed']:
        return {
            'status': 200,
            'headers': result['headers'],
            'body': {'data': 'success'}
        }
    else:
        return build_429_response(result['headers'], result['reason'])

# Test
response = api_endpoint({
    'user_id': 'user123',
    'tier': 'free',
    'path': '/api/users',
    'method': 'GET'
})

print(f"Status: {response['status']}")
print(f"Headers: {response['headers']}")
```

---

## Part 3: Monitoring (10 minutes)

### Implement Metrics Collection

```python
class RateLimiterWithMetrics:
    """
    Rate limiter with built-in metrics.
    """
    
    def __init__(self, redis_client):
        self.limiter = ProductionRateLimiter(redis_client)
        self.metrics = {
            'total_requests': 0,
            'allowed_requests': 0,
            'rejected_requests': 0,
            'rejection_by_tier': {},
            'response_times': []
        }
    
    def check_request(self, *args, **kwargs):
        """Check request and record metrics."""
        start_time = time.time()
        
        # TODO: Call limiter and record metrics
        
        latency = (time.time() - start_time) * 1000  # ms
        # TODO: Record latency
        
        pass
    
    def get_metrics(self) -> dict:
        """Get current metrics."""
        # TODO: Calculate and return metrics
        pass
```

### Test Metrics

```python
limiter = RateLimiterWithMetrics(redis_client)

# Make requests
for i in range(100):
    limiter.check_request(
        user_id=f"user{i % 10}",
        user_tier='free',
        endpoint='/api/data',
        method='GET'
    )

# View metrics
metrics = limiter.get_metrics()
print("Metrics:")
for key, value in metrics.items():
    print(f"  {key}: {value}")
```

---

## Part 4: Error Handling (10 minutes)

### Implement Graceful Degradation

```python
class ResilientRateLimiter:
    """
    Rate limiter with fallback strategies.
    """
    
    def __init__(self, redis_client):
        self.redis_limiter = ProductionRateLimiter(redis_client)
        
        # Local fallback
        from token_bucket import TokenBucket
        self.local_fallback = TokenBucket(capacity=100, refill_rate=1)
        
        self.redis_failures = 0
        self.max_failures = 5
    
    def check_request(self, user_id, user_tier, endpoint, method):
        """
        Check with fallback on Redis failure.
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
                print("⚠️  Redis unavailable, using local fallback")
                
                # Use local rate limiter
                allowed = self.local_fallback.allow_request()
                
                return {
                    'allowed': allowed,
                    'reason': 'local_fallback' if not allowed else 'ok',
                    'headers': {},
                    'retry_after': 60 if not allowed else 0
                }
            
            # For first few failures, fail open
            return {
                'allowed': True,
                'reason': 'redis_unavailable_fail_open',
                'headers': {},
                'retry_after': 0
            }
```

### Test Failure Scenarios

```python
def test_redis_failure():
    """Test behavior when Redis is unavailable."""
    
    # Create limiter
    limiter = ResilientRateLimiter(redis_client)
    
    # Simulate Redis failure
    redis_client.connection_pool.disconnect()
    
    # Make requests
    for i in range(10):
        result = limiter.check_request(
            'user_test', 'free', '/api/test', 'GET'
        )
        print(f"Request {i+1}: {result['allowed']} - {result['reason']}")

test_redis_failure()
```

---

## Part 5: Complete Integration (5 minutes)

### Build API Middleware

```python
class RateLimitMiddleware:
    """
    WSGI/ASGI middleware for rate limiting.
    """
    
    def __init__(self, redis_client):
        self.limiter = ResilientRateLimiter(redis_client)
    
    def process_request(self, request):
        """
        Process incoming request.
        
        Returns:
            None if allowed, Response if rate limited
        """
        # Extract request info
        user_id = request.get('user_id', 'anonymous')
        user_tier = request.get('user_tier', 'free')
        endpoint = request.get('path', '/')
        method = request.get('method', 'GET')
        
        # Check rate limit
        result = self.limiter.check_request(
            user_id, user_tier, endpoint, method
        )
        
        if result['allowed']:
            # Add headers to response
            request['rate_limit_headers'] = result['headers']
            return None  # Continue processing
        else:
            # Return 429 response
            return {
                'status': 429,
                'headers': result['headers'],
                'body': {
                    'error': 'Rate limit exceeded',
                    'reason': result['reason'],
                    'retry_after': result['retry_after']
                }
            }
```

### Test Complete System

```python
def test_complete_system():
    """Test the complete rate limiting system."""
    
    middleware = RateLimitMiddleware(redis_client)
    
    requests = [
        {'user_id': 'user1', 'user_tier': 'free', 'path': '/api/users', 'method': 'GET'},
        {'user_id': 'user1', 'user_tier': 'free', 'path': '/api/users', 'method': 'POST'},
        {'user_id': 'user2', 'user_tier': 'pro', 'path': '/api/data', 'method': 'GET'},
    ]
    
    for req in requests:
        response = middleware.process_request(req)
        
        if response is None:
            print(f"✓ {req['method']} {req['path']} - Allowed")
        else:
            print(f"✗ {req['method']} {req['path']} - {response['status']}")
            print(f"  Reason: {response['body']['reason']}")

test_complete_system()
```

---

## 🚀 Bonus: Load Testing

```python
import concurrent.futures
import statistics

def load_test(duration_seconds=10, concurrent_users=50):
    """
    Load test the rate limiter.
    """
    middleware = RateLimitMiddleware(redis_client)
    results = []
    
    def make_requests(user_id):
        """Each user makes rapid requests."""
        user_results = {'allowed': 0, 'rejected': 0, 'latencies': []}
        
        end_time = time.time() + duration_seconds
        
        while time.time() < end_time:
            start = time.time()
            
            response = middleware.process_request({
                'user_id': f'user{user_id}',
                'user_tier': 'pro',
                'path': '/api/test',
                'method': 'GET'
            })
            
            latency = (time.time() - start) * 1000  # ms
            user_results['latencies'].append(latency)
            
            if response is None:
                user_results['allowed'] += 1
            else:
                user_results['rejected'] += 1
        
        return user_results
    
    # Run concurrent users
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrent_users) as executor:
        futures = [executor.submit(make_requests, i) for i in range(concurrent_users)]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]
    
    # Aggregate results
    total_allowed = sum(r['allowed'] for r in results)
    total_rejected = sum(r['rejected'] for r in results)
    all_latencies = []
    for r in results:
        all_latencies.extend(r['latencies'])
    
    all_latencies.sort()
    
    print(f"\n=== Load Test Results ===")
    print(f"Duration: {duration_seconds}s")
    print(f"Concurrent Users: {concurrent_users}")
    print(f"Total Requests: {total_allowed + total_rejected}")
    print(f"Allowed: {total_allowed}")
    print(f"Rejected: {total_rejected}")
    print(f"Rejection Rate: {total_rejected/(total_allowed+total_rejected)*100:.1f}%")
    print(f"\nLatency:")
    print(f"  P50: {all_latencies[int(len(all_latencies)*0.5)]:.2f}ms")
    print(f"  P95: {all_latencies[int(len(all_latencies)*0.95)]:.2f}ms")
    print(f"  P99: {all_latencies[int(len(all_latencies)*0.99)]:.2f}ms")
    print(f"  Max: {max(all_latencies):.2f}ms")

# Run load test
load_test(duration_seconds=10, concurrent_users=50)
```

---

## ✅ Final Checklist

- [ ] Multi-tier rate limiting implemented
- [ ] RFC 6585 headers added
- [ ] 429 responses properly formatted
- [ ] Metrics collection working
- [ ] Error handling with fallbacks
- [ ] Complete middleware integration
- [ ] Load test passing
- [ ] All edge cases handled

## 🎓 Congratulations!

You've built a complete, production-ready rate limiting system!

### What You've Learned

✅ Five rate limiting algorithms  
✅ Distributed systems with Redis  
✅ Multi-tier architecture  
✅ Production best practices  
✅ Monitoring and observability  
✅ Error handling and resilience  
✅ Testing strategies  

### Next Steps

1. Deploy to production
2. Monitor metrics in real-world traffic
3. Tune limits based on usage patterns
4. Extend with custom requirements
5. Share knowledge with your team!

---

## 📚 Further Reading

- RFC 6585: Additional HTTP Status Codes
- Redis Best Practices
- System Design: Rate Limiting
- API Design Guidelines

**Thank you for completing the course!** 🎉


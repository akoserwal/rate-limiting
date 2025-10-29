# Exercise 1: Implement Token Bucket Rate Limiter

**Time**: 30-40 minutes  
**Difficulty**: Beginner

## 🎯 Objective

Implement a Token Bucket rate limiter from scratch that:
1. Starts with a full bucket
2. Refills tokens continuously based on elapsed time
3. Allows requests when tokens are available
4. Rejects requests when bucket is empty
5. Handles edge cases properly

## 📝 Requirements

### Core Functionality

Your `TokenBucket` class should support:

```python
class TokenBucket:
    def __init__(self, capacity: int, refill_rate: float):
        """
        Initialize the token bucket.
        
        Args:
            capacity: Maximum number of tokens (bucket size)
            refill_rate: Tokens added per second
        """
        pass
    
    def allow_request(self) -> bool:
        """
        Check if a request should be allowed.
        
        Returns:
            True if request is allowed (token consumed)
            False if request is rejected (no tokens)
        """
        pass
    
    def get_available_tokens(self) -> float:
        """
        Get current number of available tokens.
        
        Returns:
            Current token count (after refill)
        """
        pass
```

## 🔨 Implementation Steps

### Step 1: Set Up Basic Structure (5 minutes)

Create a file `token_bucket.py` with the class skeleton:

```python
import time

class TokenBucket:
    def __init__(self, capacity: int, refill_rate: float):
        # TODO: Initialize instance variables
        # - capacity: max tokens
        # - refill_rate: tokens per second
        # - tokens: current tokens (start with full bucket)
        # - last_refill_time: timestamp of last refill
        pass
```

**Hints**:
- Use `time.time()` to get current timestamp
- Start with a full bucket for good user experience
- Store capacity and refill_rate for later use

### Step 2: Implement Refill Logic (10 minutes)

Create a helper method to refill tokens:

```python
def _refill(self):
    """Refill tokens based on elapsed time."""
    # TODO:
    # 1. Get current time
    # 2. Calculate elapsed time since last refill
    # 3. Calculate tokens to add: elapsed * refill_rate
    # 4. Add tokens to current count (cap at capacity)
    # 5. Update last_refill_time
    pass
```

**Hints**:
- `elapsed_time = current_time - last_refill_time`
- `tokens_to_add = elapsed_time * refill_rate`
- Use `min(capacity, tokens + tokens_to_add)` to cap
- Handle the case where elapsed time might be 0

### Step 3: Implement Request Check (10 minutes)

Implement the main logic:

```python
def allow_request(self) -> bool:
    """Check if request is allowed and consume token if so."""
    # TODO:
    # 1. Refill tokens first
    # 2. Check if at least 1 token is available
    # 3. If yes: consume 1 token and return True
    # 4. If no: return False
    pass
```

**Hints**:
- Call `_refill()` first to update token count
- Check `self.tokens >= 1`
- Remember to decrement tokens if allowed

### Step 4: Implement Token Query (5 minutes)

Implement the getter method:

```python
def get_available_tokens(self) -> float:
    """Get current number of tokens."""
    # TODO:
    # 1. Refill tokens
    # 2. Return current token count
    pass
```

**Hints**:
- Similar to `allow_request` but doesn't consume tokens
- Call `_refill()` first to get accurate count

### Step 5: Add Edge Case Handling (5 minutes)

Consider these edge cases:

1. **Negative elapsed time** (clock adjusted backwards):
   ```python
   elapsed = max(0, current_time - self.last_refill_time)
   ```

2. **Very long idle period**:
   ```python
   # Tokens should cap at capacity automatically
   self.tokens = min(self.capacity, self.tokens + tokens_to_add)
   ```

3. **Fractional tokens**:
   ```python
   # Keep tokens as float, only consume if >= 1
   if self.tokens >= 1:
       self.tokens -= 1
   ```

## 🧪 Test Your Implementation

Create a file `test_token_bucket.py`:

```python
import time
from token_bucket import TokenBucket

def test_basic_functionality():
    """Test basic allow/reject behavior."""
    bucket = TokenBucket(capacity=5, refill_rate=1)
    
    # Should allow 5 requests immediately (full bucket)
    for i in range(5):
        assert bucket.allow_request(), f"Request {i+1} should be allowed"
    
    # 6th request should be rejected (empty bucket)
    assert not bucket.allow_request(), "6th request should be rejected"
    
    print("✓ Basic functionality test passed")

def test_refill():
    """Test token refill over time."""
    bucket = TokenBucket(capacity=10, refill_rate=2)  # 2 tokens/sec
    
    # Consume all tokens
    for _ in range(10):
        bucket.allow_request()
    
    # Wait 1 second (should refill 2 tokens)
    time.sleep(1)
    
    # Should allow 2 requests
    assert bucket.allow_request(), "Request 1 after refill should be allowed"
    assert bucket.allow_request(), "Request 2 after refill should be allowed"
    assert not bucket.allow_request(), "Request 3 should be rejected"
    
    print("✓ Refill test passed")

def test_capacity_cap():
    """Test that tokens don't exceed capacity."""
    bucket = TokenBucket(capacity=5, refill_rate=10)  # Fast refill
    
    # Wait 2 seconds (should refill 20 tokens, but cap at 5)
    time.sleep(2)
    
    tokens = bucket.get_available_tokens()
    assert tokens <= 5, f"Tokens should be capped at 5, got {tokens}"
    
    print("✓ Capacity cap test passed")

def test_partial_refill():
    """Test fractional token refill."""
    bucket = TokenBucket(capacity=10, refill_rate=0.5)  # 0.5 tokens/sec
    
    # Consume all tokens
    for _ in range(10):
        bucket.allow_request()
    
    # Wait 1 second (should refill 0.5 tokens)
    time.sleep(1)
    
    # Should not allow request (need >= 1 token)
    assert not bucket.allow_request(), "Should reject with 0.5 tokens"
    
    # Wait another second (should have 1 token now)
    time.sleep(1)
    
    # Should allow 1 request
    assert bucket.allow_request(), "Should allow with 1+ tokens"
    
    print("✓ Partial refill test passed")

def test_burst_handling():
    """Test burst capacity."""
    bucket = TokenBucket(capacity=100, refill_rate=10)
    
    # Should handle burst of 100 requests
    allowed = 0
    for _ in range(100):
        if bucket.allow_request():
            allowed += 1
    
    assert allowed == 100, f"Should allow 100 burst requests, allowed {allowed}"
    
    # 101st should be rejected
    assert not bucket.allow_request(), "Request 101 should be rejected"
    
    print("✓ Burst handling test passed")

if __name__ == "__main__":
    test_basic_functionality()
    test_refill()
    test_capacity_cap()
    test_partial_refill()
    test_burst_handling()
    
    print("\n✅ All tests passed!")
```

Run your tests:
```bash
python test_token_bucket.py
```

## 🎯 Expected Output

```
✓ Basic functionality test passed
✓ Refill test passed
✓ Capacity cap test passed
✓ Partial refill test passed
✓ Burst handling test passed

✅ All tests passed!
```

## 🚀 Bonus Challenges

### Challenge 1: Add Rate Limit Headers

Extend your class to provide rate limit information:

```python
def get_rate_limit_headers(self) -> dict:
    """
    Return rate limit headers (RFC 6585).
    
    Returns:
        Dictionary with X-RateLimit-* headers
    """
    self._refill()
    return {
        'X-RateLimit-Limit': self.capacity,
        'X-RateLimit-Remaining': int(self.tokens),
        'X-RateLimit-Reset': int(self.last_refill_time + (self.capacity / self.refill_rate))
    }
```

### Challenge 2: Multi-User Rate Limiter

Create a manager class that handles multiple users:

```python
class RateLimiterManager:
    def __init__(self, capacity: int, refill_rate: float):
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.buckets = {}  # user_id -> TokenBucket
    
    def allow_request(self, user_id: str) -> bool:
        """Check rate limit for specific user."""
        if user_id not in self.buckets:
            self.buckets[user_id] = TokenBucket(self.capacity, self.refill_rate)
        return self.buckets[user_id].allow_request()
```

### Challenge 3: Monitoring and Metrics

Add logging and metrics:

```python
class TokenBucketWithMetrics(TokenBucket):
    def __init__(self, capacity: int, refill_rate: float):
        super().__init__(capacity, refill_rate)
        self.total_requests = 0
        self.rejected_requests = 0
    
    def allow_request(self) -> bool:
        self.total_requests += 1
        allowed = super().allow_request()
        if not allowed:
            self.rejected_requests += 1
        return allowed
    
    def get_metrics(self) -> dict:
        """Get rate limiter metrics."""
        rejection_rate = (self.rejected_requests / self.total_requests * 100 
                         if self.total_requests > 0 else 0)
        return {
            'total_requests': self.total_requests,
            'rejected_requests': self.rejected_requests,
            'rejection_rate': f"{rejection_rate:.2f}%",
            'current_tokens': self.get_available_tokens()
        }
```

### Challenge 4: Thread-Safe Implementation

Make your implementation thread-safe:

```python
import threading

class ThreadSafeTokenBucket(TokenBucket):
    def __init__(self, capacity: int, refill_rate: float):
        super().__init__(capacity, refill_rate)
        self.lock = threading.Lock()
    
    def allow_request(self) -> bool:
        with self.lock:
            return super().allow_request()
    
    def get_available_tokens(self) -> float:
        with self.lock:
            return super().get_available_tokens()
```

## 📊 Experimentation Ideas

Try different configurations and observe behavior:

### Experiment 1: Burst vs Sustained

```python
# High capacity, low refill
bucket1 = TokenBucket(capacity=100, refill_rate=1)

# Low capacity, high refill  
bucket2 = TokenBucket(capacity=10, refill_rate=10)

# Both average ~10 req/sec, but different burst handling!
```

### Experiment 2: Rate Limit Visualization

```python
import matplotlib.pyplot as plt
import time

bucket = TokenBucket(capacity=50, refill_rate=5)

times = []
tokens = []

for i in range(100):
    # Make a request every 0.1 seconds
    time.sleep(0.1)
    bucket.allow_request()
    times.append(i * 0.1)
    tokens.append(bucket.get_available_tokens())

plt.plot(times, tokens)
plt.xlabel('Time (seconds)')
plt.ylabel('Available Tokens')
plt.title('Token Bucket Behavior Over Time')
plt.show()
```

## ✅ Completion Checklist

Before moving to the next session, ensure you can:

- [ ] Explain how token bucket works in your own words
- [ ] Implement the core algorithm from scratch
- [ ] Handle time-based refill correctly
- [ ] Cap tokens at capacity
- [ ] Pass all provided tests
- [ ] Understand the trade-off: allows bursts vs smooth rate

## 🔗 What's Next?

Once you've completed this exercise:
1. Compare your solution with `solution/token_bucket.py`
2. Review any differences in implementation
3. Move to **Session 2: Leaky Bucket and Fixed Window**

## 💡 Common Mistakes to Avoid

1. **Forgetting to refill before checking**
   ```python
   # ❌ Wrong
   def allow_request(self):
       if self.tokens >= 1:
           self.tokens -= 1
           return True
       return False
   
   # ✅ Correct
   def allow_request(self):
       self._refill()  # Must refill first!
       if self.tokens >= 1:
           self.tokens -= 1
           return True
       return False
   ```

2. **Not capping tokens at capacity**
   ```python
   # ❌ Wrong
   self.tokens = self.tokens + tokens_to_add
   
   # ✅ Correct
   self.tokens = min(self.capacity, self.tokens + tokens_to_add)
   ```

3. **Using integer division**
   ```python
   # ❌ Wrong (loses precision)
   elapsed = int(current_time - self.last_refill_time)
   
   # ✅ Correct
   elapsed = current_time - self.last_refill_time
   ```

4. **Not handling edge cases**
   ```python
   # ❌ Wrong
   elapsed = current_time - self.last_refill_time
   
   # ✅ Correct (handles clock adjustments)
   elapsed = max(0, current_time - self.last_refill_time)
   ```

---

Good luck! 🚀

Remember: The best way to learn is by doing. Don't peek at the solution until you've tried implementing it yourself!


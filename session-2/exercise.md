# Exercise 2: Implement Leaky Bucket and Fixed Window

**Time**: 35-40 minutes  
**Difficulty**: Intermediate

## 🎯 Objective

Implement two rate limiting algorithms:
1. **Leaky Bucket** - Queue-based, steady rate processing
2. **Fixed Window Counter** - Simple time-window counting

Then compare their behaviors under different scenarios.

---

## Part 1: Leaky Bucket Implementation (20 minutes)

### Requirements

Your `LeakyBucket` class should support:

```python
class LeakyBucket:
    def __init__(self, capacity: int, leak_rate: float):
        """
        Initialize the leaky bucket.
        
        Args:
            capacity: Maximum queue size (number of requests)
            leak_rate: Requests processed per second
        """
        pass
    
    def allow_request(self) -> bool:
        """
        Check if request should be allowed (added to queue).
        
        Returns:
            True if request is allowed (queue not full)
            False if request is rejected (queue full)
        """
        pass
    
    def get_queue_size(self) -> float:
        """
        Get current queue size (after leaking).
        
        Returns:
            Number of requests in queue
        """
        pass
```

### Implementation Steps

#### Step 1: Set Up Structure (5 minutes)

Create `leaky_bucket.py`:

```python
import time

class LeakyBucket:
    def __init__(self, capacity: int, leak_rate: float):
        # TODO: Initialize
        # - capacity: max queue size
        # - leak_rate: requests per second
        # - queue_size: current size (start at 0)
        # - last_leak_time: timestamp
        pass
```

**Hints:**
- Start with empty queue (queue_size = 0)
- Use counter-based approach (more efficient than actual queue)

#### Step 2: Implement Leak Logic (10 minutes)

```python
def _leak(self):
    """Remove requests from queue based on elapsed time."""
    # TODO:
    # 1. Calculate elapsed time since last leak
    # 2. Calculate how much leaked: elapsed * leak_rate
    # 3. Reduce queue_size by leaked amount
    # 4. Ensure queue_size doesn't go below 0
    # 5. Update last_leak_time
    pass
```

**Hints:**
- `leaked = elapsed * self.leak_rate`
- `self.queue_size = max(0, self.queue_size - leaked)`

#### Step 3: Implement Allow Request (5 minutes)

```python
def allow_request(self) -> bool:
    """Add request to queue if space available."""
    # TODO:
    # 1. Leak first (process pending requests)
    # 2. Check if queue has space (queue_size < capacity)
    # 3. If yes: increment queue_size and return True
    # 4. If no: return False
    pass
```

**Hints:**
- Always call `_leak()` first to update queue state
- Check `self.queue_size < self.capacity`

### Test Your Leaky Bucket

```python
# Test 1: Basic queue capacity
bucket = LeakyBucket(capacity=5, leak_rate=1)

# Should allow 5 requests (fill queue)
for i in range(5):
    assert bucket.allow_request(), f"Request {i+1} should be allowed"

# 6th request should be rejected (queue full)
assert not bucket.allow_request(), "Request 6 should be rejected"

print("✓ Leaky Bucket basic test passed")

# Test 2: Leaking over time
bucket = LeakyBucket(capacity=10, leak_rate=2)

# Fill queue
for _ in range(10):
    bucket.allow_request()

# Wait 2 seconds (should leak 4 requests)
time.sleep(2)

# Should allow 4 new requests
for i in range(4):
    assert bucket.allow_request(), f"Request {i+1} after leak should be allowed"

print("✓ Leaky Bucket leak test passed")
```

---

## Part 2: Fixed Window Counter Implementation (15 minutes)

### Requirements

Your `FixedWindowCounter` class should support:

```python
class FixedWindowCounter:
    def __init__(self, limit: int, window_size: int):
        """
        Initialize fixed window counter.
        
        Args:
            limit: Maximum requests per window
            window_size: Window duration in seconds
        """
        pass
    
    def allow_request(self) -> bool:
        """
        Check if request should be allowed.
        
        Returns:
            True if under limit, False if limit exceeded
        """
        pass
    
    def get_current_count(self) -> int:
        """
        Get request count in current window.
        
        Returns:
            Number of requests in current window
        """
        pass
    
    def time_until_reset(self) -> float:
        """
        Get seconds until window resets.
        
        Returns:
            Seconds remaining in current window
        """
        pass
```

### Implementation Steps

#### Step 1: Set Up Structure (3 minutes)

Create `fixed_window.py`:

```python
import time

class FixedWindowCounter:
    def __init__(self, limit: int, window_size: int):
        # TODO: Initialize
        # - limit: max requests per window
        # - window_size: window duration (seconds)
        # - counter: current request count
        # - window_start: when current window started
        pass
```

#### Step 2: Implement Window Reset Logic (5 minutes)

```python
def _reset_if_needed(self):
    """Check if we need to start a new window."""
    # TODO:
    # 1. Get current time
    # 2. Calculate elapsed time since window_start
    # 3. If elapsed >= window_size:
    #    - Reset counter to 0
    #    - Update window_start to current time
    pass
```

**Hints:**
- `elapsed = current_time - self.window_start`
- Reset when `elapsed >= self.window_size`

#### Step 3: Implement Allow Request (5 minutes)

```python
def allow_request(self) -> bool:
    """Check and increment counter if under limit."""
    # TODO:
    # 1. Reset window if needed
    # 2. Check if counter < limit
    # 3. If yes: increment counter and return True
    # 4. If no: return False
    pass
```

#### Step 4: Implement Helper Methods (2 minutes)

```python
def get_current_count(self) -> int:
    """Get count in current window."""
    self._reset_if_needed()
    return self.counter

def time_until_reset(self) -> float:
    """Calculate time until window resets."""
    elapsed = time.time() - self.window_start
    return max(0, self.window_size - elapsed)
```

### Test Your Fixed Window

```python
# Test 1: Basic limit enforcement
window = FixedWindowCounter(limit=5, window_size=60)

# Should allow 5 requests
for i in range(5):
    assert window.allow_request(), f"Request {i+1} should be allowed"

# 6th request should be rejected
assert not window.allow_request(), "Request 6 should be rejected"

print("✓ Fixed Window basic test passed")

# Test 2: Window reset
window = FixedWindowCounter(limit=3, window_size=1)

# Use all 3 requests
for _ in range(3):
    window.allow_request()

assert not window.allow_request(), "Should reject 4th request"

# Wait for window to reset
time.sleep(1.1)

# Should allow requests again
assert window.allow_request(), "Should allow after window reset"

print("✓ Fixed Window reset test passed")
```

---

## Part 3: Comparison Exercise (5 minutes)

### Boundary Burst Demonstration

Create a test to demonstrate the boundary burst problem:

```python
def demonstrate_boundary_burst():
    """Show the boundary burst problem in Fixed Window."""
    print("\n=== Boundary Burst Demonstration ===\n")
    
    window = FixedWindowCounter(limit=10, window_size=2)
    
    # Send 10 requests at the end of first window
    for _ in range(10):
        window.allow_request()
    
    print(f"Sent 10 requests in window 1")
    print(f"Time until reset: {window.time_until_reset():.2f}s")
    
    # Wait for window to be almost over
    time.sleep(1.9)
    
    # Send 10 more requests at the start of next window
    time.sleep(0.2)  # Window should have reset
    
    allowed = 0
    for _ in range(10):
        if window.allow_request():
            allowed += 1
    
    print(f"Sent {allowed} requests in window 2")
    print(f"\n⚠️  Total: 20 requests in ~2 seconds!")
    print(f"Limit was supposed to be 10 per 2 seconds")
    print(f"This is the boundary burst problem!\n")

demonstrate_boundary_burst()
```

### Behavior Comparison

```python
def compare_algorithms():
    """Compare behavior of all three algorithms."""
    print("\n=== Algorithm Comparison ===\n")
    
    # Same configuration: 10 requests per second
    token_bucket = TokenBucket(capacity=10, refill_rate=10)
    leaky_bucket = LeakyBucket(capacity=10, leak_rate=10)
    fixed_window = FixedWindowCounter(limit=10, window_size=1)
    
    # Scenario: Send 15 requests instantly
    print("Scenario: 15 instant requests\n")
    
    tb_allowed = sum(1 for _ in range(15) if token_bucket.allow_request())
    lb_allowed = sum(1 for _ in range(15) if leaky_bucket.allow_request())
    fw_allowed = sum(1 for _ in range(15) if fixed_window.allow_request())
    
    print(f"Token Bucket:  {tb_allowed}/15 allowed (allows burst)")
    print(f"Leaky Bucket:  {lb_allowed}/15 allowed (queues burst)")
    print(f"Fixed Window:  {fw_allowed}/15 allowed (counts burst)")
    
    print(f"\nLeaky Bucket queue size: {leaky_bucket.get_queue_size()}")
    print("(Will process over time at leak rate)")

compare_algorithms()
```

---

## 🚀 Bonus Challenges

### Challenge 1: Demonstrate Latency in Leaky Bucket

Show how Leaky Bucket adds latency:

```python
class LeakyBucketWithLatency(LeakyBucket):
    def get_expected_latency(self) -> float:
        """
        Calculate expected processing time for queued requests.
        
        Returns:
            Seconds until this request would be processed
        """
        self._leak()
        # Each request ahead adds 1/leak_rate seconds
        return self.queue_size / self.leak_rate
```

### Challenge 2: Visualize the Difference

Create a visualization:

```python
import matplotlib.pyplot as plt
import time

def visualize_algorithms():
    tb = TokenBucket(capacity=50, refill_rate=5)
    lb = LeakyBucket(capacity=50, leak_rate=5)
    fw = FixedWindowCounter(limit=50, window_size=10)
    
    times = []
    tb_tokens = []
    lb_queue = []
    fw_count = []
    
    start = time.time()
    
    # Simulate requests and track state
    for i in range(100):
        current = time.time() - start
        times.append(current)
        
        # Make a request every 0.1 seconds
        time.sleep(0.1)
        tb.allow_request()
        lb.allow_request()
        fw.allow_request()
        
        tb_tokens.append(tb.get_available_tokens())
        lb_queue.append(lb.get_queue_size())
        fw_count.append(fw.get_current_count())
    
    # Plot
    plt.figure(figsize=(12, 4))
    
    plt.subplot(1, 3, 1)
    plt.plot(times, tb_tokens)
    plt.title('Token Bucket')
    plt.ylabel('Available Tokens')
    
    plt.subplot(1, 3, 2)
    plt.plot(times, lb_queue)
    plt.title('Leaky Bucket')
    plt.ylabel('Queue Size')
    
    plt.subplot(1, 3, 3)
    plt.plot(times, fw_count)
    plt.title('Fixed Window')
    plt.ylabel('Request Count')
    
    plt.tight_layout()
    plt.savefig('algorithm_comparison.png')
    print("Saved visualization to algorithm_comparison.png")
```

### Challenge 3: Hybrid Algorithm

Combine Fixed Window with Token Bucket:

```python
class HybridRateLimiter:
    """
    Uses Fixed Window for simplicity but Token Bucket
    to smooth boundary bursts.
    """
    def __init__(self, window_limit, window_size, burst_capacity):
        self.fixed_window = FixedWindowCounter(window_limit, window_size)
        self.token_bucket = TokenBucket(burst_capacity, burst_capacity / window_size)
    
    def allow_request(self):
        # Must pass BOTH limiters
        return (self.fixed_window.allow_request() and 
                self.token_bucket.allow_request())
```

---

## ✅ Completion Checklist

Before moving to the next session:

- [ ] Implement Leaky Bucket correctly
- [ ] Implement Fixed Window Counter correctly
- [ ] Understand the leak/drain mechanism
- [ ] Recognize the boundary burst problem
- [ ] Pass all tests for both algorithms
- [ ] Can explain when to use each algorithm

## 📊 Expected Test Results

When you run all tests, you should see:

```
✓ Leaky Bucket basic test passed
✓ Leaky Bucket leak test passed
✓ Fixed Window basic test passed
✓ Fixed Window reset test passed

=== Boundary Burst Demonstration ===
Sent 10 requests in window 1
Time until reset: 0.10s
Sent 10 requests in window 2
⚠️  Total: 20 requests in ~2 seconds!
Limit was supposed to be 10 per 2 seconds
This is the boundary burst problem!

=== Algorithm Comparison ===
Scenario: 15 instant requests

Token Bucket:  10/15 allowed (allows burst)
Leaky Bucket:  10/15 allowed (queues burst)
Fixed Window:  10/15 allowed (counts burst)

Leaky Bucket queue size: 10.0
(Will process over time at leak rate)

✅ All tests passed!
```

## 💡 Common Mistakes

### Leaky Bucket

1. **Forgetting to leak before checking**
   ```python
   # ❌ Wrong
   def allow_request(self):
       if self.queue_size < self.capacity:
           ...
   
   # ✅ Correct
   def allow_request(self):
       self._leak()  # Must leak first!
       if self.queue_size < self.capacity:
           ...
   ```

2. **Queue size going negative**
   ```python
   # ❌ Wrong
   self.queue_size = self.queue_size - leaked
   
   # ✅ Correct
   self.queue_size = max(0, self.queue_size - leaked)
   ```

### Fixed Window

1. **Not resetting at window boundary**
   ```python
   # ❌ Wrong
   def allow_request(self):
       if self.counter < self.limit:
           ...
   
   # ✅ Correct
   def allow_request(self):
       self._reset_if_needed()  # Check for new window!
       if self.counter < self.limit:
           ...
   ```

2. **Incorrect time calculation**
   ```python
   # ❌ Wrong (creates many tiny windows)
   if time.time() > self.window_start:
       reset()
   
   # ✅ Correct
   if time.time() - self.window_start >= self.window_size:
       reset()
   ```

---

## 🔗 What's Next?

Once completed:
1. Compare your solutions with `solution/`
2. Understand the trade-offs between algorithms
3. Move to **Session 3: Sliding Window Algorithms**

Great work! You now understand three fundamental rate limiting algorithms! 🎉


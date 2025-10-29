# Exercise 3: Implement Sliding Window Algorithms

**Time**: 35-40 minutes  
**Difficulty**: Intermediate

## 🎯 Objective

Implement two sliding window algorithms that solve the boundary burst problem:
1. **Sliding Window Log** - Precise timestamp-based tracking
2. **Sliding Window Counter** - Memory-efficient weighted counting

Then compare their accuracy and performance.

---

## Part 1: Sliding Window Log Implementation (15 minutes)

### Requirements

Your `SlidingWindowLog` class should support:

```python
class SlidingWindowLog:
    def __init__(self, limit: int, window_size: int):
        """
        Initialize sliding window log.
        
        Args:
            limit: Maximum requests in window
            window_size: Window duration in seconds
        """
        pass
    
    def allow_request(self) -> bool:
        """
        Check if request should be allowed.
        
        Returns:
            True if allowed, False if rejected
        """
        pass
    
    def get_request_count(self) -> int:
        """
        Get current number of requests in window.
        
        Returns:
            Number of requests in sliding window
        """
        pass
```

### Implementation Steps

#### Step 1: Set Up Structure (3 minutes)

Create `sliding_window_log.py`:

```python
import time

class SlidingWindowLog:
    def __init__(self, limit: int, window_size: int):
        # TODO: Initialize
        # - limit: max requests
        # - window_size: window duration (seconds)
        # - log: list to store request timestamps
        pass
```

**Hints:**
- Use a list to store timestamps: `self.log = []`
- Start with empty log

#### Step 2: Implement Cleanup Logic (5 minutes)

```python
def _remove_old_timestamps(self) -> None:
    """Remove timestamps outside the current window."""
    # TODO:
    # 1. Get current time
    # 2. Calculate cutoff time (current - window_size)
    # 3. Filter log to keep only recent timestamps
    #    self.log = [ts for ts in self.log if ts > cutoff]
    pass
```

**Hints:**
- Cutoff time: `current_time - self.window_size`
- Use list comprehension for filtering
- Timestamps older than cutoff should be removed

#### Step 3: Implement Allow Request (7 minutes)

```python
def allow_request(self) -> bool:
    """Check if request is allowed and add to log if so."""
    # TODO:
    # 1. Remove old timestamps first
    # 2. Check if log size < limit
    # 3. If yes: add current timestamp to log and return True
    # 4. If no: return False
    pass

def get_request_count(self) -> int:
    """Get number of requests in current window."""
    # TODO:
    # 1. Remove old timestamps
    # 2. Return length of log
    pass
```

### Test Your Sliding Window Log

```python
import time

# Test 1: No boundary burst
print("Test 1: Boundary Burst Prevention")
swl = SlidingWindowLog(limit=10, window_size=2)

# Fill up with 10 requests
for _ in range(10):
    swl.allow_request()

print(f"Sent 10 requests, count: {swl.get_request_count()}")

# Immediately try to send more (should reject)
allowed = swl.allow_request()
print(f"11th request: {'✓ ALLOWED' if allowed else '✗ REJECTED'}")

# Wait 1 second (some timestamps should age out)
time.sleep(1.1)
print(f"After 1s wait, count: {swl.get_request_count()}")

# Should reject (still within 2 second window)
allowed = swl.allow_request()
print(f"Next request: {'✓ ALLOWED' if allowed else '✗ REJECTED'}")

# Wait another second (all timestamps age out)
time.sleep(1.1)
print(f"After 2s total, count: {swl.get_request_count()}")

# Should allow (window has passed)
allowed = swl.allow_request()
print(f"Next request: {'✓ ALLOWED' if allowed else '✗ REJECTED'}")

print("✓ Sliding Window Log test passed\n")
```

---

## Part 2: Sliding Window Counter Implementation (20 minutes)

### Requirements

Your `SlidingWindowCounter` class should support:

```python
class SlidingWindowCounter:
    def __init__(self, limit: int, window_size: int):
        """
        Initialize sliding window counter.
        
        Args:
            limit: Maximum requests in window
            window_size: Window duration in seconds
        """
        pass
    
    def allow_request(self) -> bool:
        """
        Check if request should be allowed using weighted counting.
        
        Returns:
            True if allowed, False if rejected
        """
        pass
    
    def get_weighted_count(self) -> float:
        """
        Get current weighted request count.
        
        Returns:
            Weighted count based on window overlap
        """
        pass
```

### Implementation Steps

#### Step 1: Set Up Structure (4 minutes)

Create `sliding_window_counter.py`:

```python
import time

class SlidingWindowCounter:
    def __init__(self, limit: int, window_size: int):
        # TODO: Initialize
        # - limit: max requests
        # - window_size: window duration (seconds)
        # - previous_count: requests in previous window
        # - current_count: requests in current window
        # - current_window_start: timestamp when current window started
        pass
```

**Hints:**
- Start with `previous_count = 0` and `current_count = 0`
- `current_window_start = time.time()`

#### Step 2: Implement Window Transition (6 minutes)

```python
def _move_window_if_needed(self) -> None:
    """Check if we need to move to next window."""
    # TODO:
    # 1. Calculate elapsed time since window start
    # 2. If elapsed >= window_size:
    #    a. Move current count to previous count
    #    b. Reset current count to 0
    #    c. Update window start time
    pass
```

**Hints:**
- `elapsed = current_time - self.current_window_start`
- When moving: `self.previous_count = self.current_count`

#### Step 3: Implement Weighted Count Calculation (10 minutes)

This is the KEY part of the algorithm!

```python
def get_weighted_count(self) -> float:
    """Calculate weighted count based on window overlap."""
    # TODO:
    # 1. Move window if needed
    # 2. Calculate elapsed time in current window
    # 3. Calculate overlap ratio:
    #    overlap_ratio = (window_size - elapsed) / window_size
    # 4. Calculate weighted count:
    #    weighted = (previous_count × overlap_ratio) + current_count
    # 5. Return weighted count
    pass

def allow_request(self) -> bool:
    """Check if request is allowed using weighted count."""
    # TODO:
    # 1. Get weighted count
    # 2. If weighted_count < limit:
    #    a. Increment current_count
    #    b. Return True
    # 3. Else: return False
    pass
```

**Important Formula:**
```
overlap_ratio = (window_size - elapsed) / window_size
weighted_count = (previous_count × overlap_ratio) + current_count
```

**Example Calculation:**
```
window_size = 60s
elapsed = 20s
previous_count = 80
current_count = 30

overlap_ratio = (60 - 20) / 60 = 0.667
weighted_count = (80 × 0.667) + 30 = 53.3 + 30 = 83.3
```

### Test Your Sliding Window Counter

```python
import time

# Test 1: Basic weighted counting
print("Test 1: Weighted Count Calculation")
swc = SlidingWindowCounter(limit=100, window_size=60)

# Add some requests
for _ in range(50):
    swc.allow_request()

print(f"Added 50 requests")
print(f"Weighted count: {swc.get_weighted_count():.1f}")

# Wait 30 seconds (halfway through window)
print("\nSimulating 30s wait...")
# Simulate by manually adjusting window start
swc.current_window_start -= 30

# Previous window had 0, current has 50
print(f"After 30s, weighted count: {swc.get_weighted_count():.1f}")
print(f"Expected: ~25 (from 50 with 50% overlap)\n")

# Test 2: Boundary burst prevention
print("Test 2: Boundary Burst Prevention")
swc = SlidingWindowCounter(limit=10, window_size=2)

# Fill up window
for _ in range(10):
    swc.allow_request()

print(f"Sent 10 requests")
allowed = swc.allow_request()
print(f"11th request: {'✗ REJECTED' if not allowed else '✓ ALLOWED'}")

print("✓ Sliding Window Counter test passed\n")
```

---

## Part 3: Comparison and Analysis (5 minutes)

### Demonstrate No Boundary Burst

Create a comprehensive test:

```python
def demonstrate_no_boundary_burst():
    """Show that sliding windows prevent boundary bursts."""
    print("=== Boundary Burst Comparison ===\n")
    
    # Fixed Window (for comparison)
    from fixed_window import FixedWindowCounter
    fw = FixedWindowCounter(limit=10, window_size=2)
    
    # Sliding Window Log
    swl = SlidingWindowLog(limit=10, window_size=2)
    
    # Sliding Window Counter
    swc = SlidingWindowCounter(limit=10, window_size=2)
    
    print("Scenario: Send 10 requests, wait 1.9s, send 10 more\n")
    
    # First batch
    for _ in range(10):
        fw.allow_request()
        swl.allow_request()
        swc.allow_request()
    
    print("After first 10 requests:")
    print(f"  Fixed Window: {fw.get_current_count()}/10")
    print(f"  Sliding Log: {swl.get_request_count()}/10")
    print(f"  Sliding Counter: {swc.get_weighted_count():.1f}/10")
    
    # Wait 1.9 seconds
    time.sleep(1.9)
    
    print("\nAfter 1.9s wait:")
    # Fixed window might reset, sliding windows still remember
    
    # Second batch
    fw_allowed = sum(1 for _ in range(10) if fw.allow_request())
    swl_allowed = sum(1 for _ in range(10) if swl.allow_request())
    swc_allowed = sum(1 for _ in range(10) if swc.allow_request())
    
    print(f"\nSecond batch results:")
    print(f"  Fixed Window: {fw_allowed}/10 allowed")
    print(f"  Sliding Log: {swl_allowed}/10 allowed")
    print(f"  Sliding Counter: {swc_allowed}/10 allowed")
    
    print(f"\n{'⚠️  ' if fw_allowed == 10 else '✓ '}Fixed Window {'has boundary burst!' if fw_allowed == 10 else 'OK'}")
    print(f"{'✓ ' if swl_allowed < 10 else '⚠️  '}Sliding Log prevents burst")
    print(f"{'✓ ' if swc_allowed < 10 else '⚠️  '}Sliding Counter prevents burst")

demonstrate_no_boundary_burst()
```

### Memory Comparison

```python
def compare_memory_usage():
    """Compare memory usage between algorithms."""
    import sys
    
    print("\n=== Memory Usage Comparison ===\n")
    
    # Create limiters with 1000 requests
    swl = SlidingWindowLog(limit=1000, window_size=60)
    swc = SlidingWindowCounter(limit=1000, window_size=60)
    
    # Fill them up
    for _ in range(1000):
        swl.allow_request()
        swc.allow_request()
    
    # Measure memory
    swl_size = sys.getsizeof(swl.log) + sys.getsizeof(swl)
    swc_size = sys.getsizeof(swc) + 16  # counters + timestamp
    
    print(f"After 1000 requests:")
    print(f"  Sliding Log:     ~{swl_size} bytes")
    print(f"  Sliding Counter: ~{swc_size} bytes")
    print(f"\n  Ratio: {swl_size / swc_size:.1f}x more memory for Log")

compare_memory_usage()
```

---

## 🚀 Bonus Challenges

### Challenge 1: Accurate Sliding Window Log with Cleanup

Optimize the log by removing old entries more efficiently:

```python
class OptimizedSlidingWindowLog(SlidingWindowLog):
    def _remove_old_timestamps(self):
        """Optimized cleanup using binary search."""
        import bisect
        
        current_time = time.time()
        cutoff = current_time - self.window_size
        
        # Binary search to find first valid timestamp
        idx = bisect.bisect_right(self.log, cutoff)
        self.log = self.log[idx:]
```

### Challenge 2: Combine Algorithms

Create a hybrid that switches between algorithms based on traffic:

```python
class AdaptiveRateLimiter:
    """
    Uses Sliding Window Counter normally,
    switches to Sliding Window Log under attack.
    """
    def __init__(self, limit, window_size):
        self.limit = limit
        self.window_size = window_size
        self.counter = SlidingWindowCounter(limit, window_size)
        self.log = None
        self.attack_mode = False
    
    def allow_request(self):
        # Detect attack (high rejection rate)
        if self.counter.get_weighted_count() > self.limit * 0.9:
            if not self.attack_mode:
                print("⚠️  Switching to precise mode")
                self.log = SlidingWindowLog(self.limit, self.window_size)
                self.attack_mode = True
        
        if self.attack_mode:
            return self.log.allow_request()
        else:
            return self.counter.allow_request()
```

### Challenge 3: Visualize the Difference

```python
import matplotlib.pyplot as plt
import time

def visualize_weighted_count():
    """Show how weighted count changes over time."""
    swc = SlidingWindowCounter(limit=100, window_size=60)
    
    # Simulate previous window with 80 requests
    swc.previous_count = 80
    swc.current_window_start = time.time()
    
    times = []
    weighted_counts = []
    
    # Sample weighted count over 60 seconds
    for i in range(60):
        swc.current_count = i  # Simulate i requests in current window
        swc.current_window_start -= 1  # Simulate 1 second passing
        
        times.append(i)
        weighted_counts.append(swc.get_weighted_count())
    
    plt.plot(times, weighted_counts)
    plt.axhline(y=100, color='r', linestyle='--', label='Limit')
    plt.xlabel('Seconds into current window')
    plt.ylabel('Weighted count')
    plt.title('Sliding Window Counter: Weighted Count Over Time')
    plt.legend()
    plt.grid(True)
    plt.savefig('sliding_window_counter_visualization.png')
    print("Saved visualization to sliding_window_counter_visualization.png")
```

---

## ✅ Completion Checklist

Before moving to the next session:

- [ ] Implement Sliding Window Log correctly
- [ ] Implement Sliding Window Counter with weighted formula
- [ ] Understand the overlap ratio calculation
- [ ] Demonstrate boundary burst prevention
- [ ] Compare memory usage between algorithms
- [ ] Pass all tests for both algorithms
- [ ] Understand when to use each algorithm

## 📊 Expected Test Results

```
Test 1: Boundary Burst Prevention
Sent 10 requests, count: 10
11th request: ✗ REJECTED
After 1s wait, count: 10
Next request: ✗ REJECTED
After 2s total, count: 0
Next request: ✓ ALLOWED
✓ Sliding Window Log test passed

Test 1: Weighted Count Calculation
Added 50 requests
Weighted count: 50.0
After 30s, weighted count: 25.0
Expected: ~25 (from 50 with 50% overlap)

Test 2: Boundary Burst Prevention
Sent 10 requests
11th request: ✗ REJECTED
✓ Sliding Window Counter test passed

=== Boundary Burst Comparison ===
Scenario: Send 10 requests, wait 1.9s, send 10 more

After first 10 requests:
  Fixed Window: 10/10
  Sliding Log: 10/10
  Sliding Counter: 10.0/10

After 1.9s wait:

Second batch results:
  Fixed Window: 10/10 allowed
  Sliding Log: 0/10 allowed
  Sliding Counter: 1/10 allowed

⚠️  Fixed Window has boundary burst!
✓ Sliding Log prevents burst
✓ Sliding Counter prevents burst

=== Memory Usage Comparison ===
After 1000 requests:
  Sliding Log:     ~9016 bytes
  Sliding Counter: ~56 bytes

  Ratio: 161.0x more memory for Log

✅ All tests passed!
```

## 💡 Common Mistakes

### Sliding Window Log

1. **Not removing old timestamps before checking**
   ```python
   # ❌ Wrong
   def allow_request(self):
       if len(self.log) < self.limit:
           ...
   
   # ✅ Correct
   def allow_request(self):
       self._remove_old_timestamps()  # Clean first!
       if len(self.log) < self.limit:
           ...
   ```

2. **Wrong cutoff calculation**
   ```python
   # ❌ Wrong
   cutoff = current_time + self.window_size
   
   # ✅ Correct
   cutoff = current_time - self.window_size
   ```

### Sliding Window Counter

1. **Wrong overlap formula**
   ```python
   # ❌ Wrong
   overlap = elapsed / self.window_size
   
   # ✅ Correct
   overlap = (self.window_size - elapsed) / self.window_size
   ```

2. **Forgetting to move window**
   ```python
   # ❌ Wrong
   def allow_request(self):
       weighted = self.get_weighted_count()
       ...
   
   # ✅ Correct
   def allow_request(self):
       self._move_window_if_needed()  # Check window first!
       weighted = self.get_weighted_count()
       ...
   ```

3. **Not handling window transition correctly**
   ```python
   # ❌ Wrong (loses data)
   self.current_count = 0
   self.previous_count = 0
   
   # ✅ Correct
   self.previous_count = self.current_count
   self.current_count = 0
   ```

---

## 🔗 What's Next?

Once completed:
1. Compare your solutions with `solution/`
2. Understand the accuracy vs memory trade-off
3. Remember: Sliding Window Counter is recommended for production
4. Move to **Session 4: Distributed Rate Limiting with Redis**

Excellent work! You now understand all major rate limiting algorithms! 🎉


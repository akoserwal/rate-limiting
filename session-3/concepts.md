# Sliding Window Algorithms - Deep Dive

## The Problem We're Solving

Recall the Fixed Window boundary burst problem:

```
Limit: 100 requests per minute

09:00:58 - 09:00:59: 100 requests ✓ (Window 1)
09:01:00 - 09:01:01: 100 requests ✓ (Window 2)

Result: 200 requests in 2 seconds!
Expected: 100 requests per minute maximum
```

**Why does this happen?**  
Fixed windows reset at boundaries, allowing back-to-back bursts.

**Solution?**  
Use a **sliding window** that moves continuously with time instead of jumping at fixed intervals.

---

## Algorithm 1: Sliding Window Log

### Core Concept

Instead of fixed windows, maintain a rolling window:

```
Current time: 10:05:30
Window size: 60 seconds
Window range: [10:04:30 to 10:05:30]

At 10:05:31, window becomes: [10:04:31 to 10:05:31]
At 10:05:32, window becomes: [10:04:32 to 10:05:32]

The window "slides" forward continuously!
```

### How It Works

**Keep a log of all request timestamps:**

```
Request Log: [T1, T2, T3, T4, T5, ...]

For each new request at time T:
1. Remove timestamps older than (T - window_size)
2. Count remaining timestamps
3. If count < limit → Allow and add T to log
4. If count >= limit → Reject
```

### Step-by-Step Example

```
Configuration:
- Limit: 5 requests per 10 seconds
- Window: 10 seconds (sliding)

Current Time: 10:00:15
Request Log: [10:00:06, 10:00:08, 10:00:12, 10:00:13]

New request arrives at 10:00:15

Step 1: Calculate window boundary
  Cutoff time = 10:00:15 - 10 = 10:00:05

Step 2: Remove old timestamps
  10:00:06 > 10:00:05 → Keep ✓
  10:00:08 > 10:00:05 → Keep ✓
  10:00:12 > 10:00:05 → Keep ✓
  10:00:13 > 10:00:05 → Keep ✓
  
  Cleaned log: [10:00:06, 10:00:08, 10:00:12, 10:00:13]

Step 3: Check count
  Count = 4
  Limit = 5
  4 < 5 → Allow! ✓

Step 4: Add to log
  New log: [10:00:06, 10:00:08, 10:00:12, 10:00:13, 10:00:15]
```

### Complete Flow Diagram

```mermaid
flowchart TD
    Start([Request Arrives]) --> GetTime[Get current_time]
    GetTime --> CalcCutoff[Calculate cutoff:<br/>current_time - window_size]
    CalcCutoff --> CleanLog[Remove timestamps<br/>older than cutoff]
    CleanLog --> CountLog[Count remaining<br/>timestamps in log]
    CountLog --> CheckLimit{count <<br/>limit?}
    
    CheckLimit -->|Yes| AddTimestamp[Add current_time<br/>to log]
    CheckLimit -->|No| Reject[❌ Reject Request<br/>HTTP 429]
    
    AddTimestamp --> Allow[✅ Allow Request<br/>HTTP 200]
    
    Allow --> End([Return to client])
    Reject --> End
    
    style Allow fill:#90EE90
    style Reject fill:#FFB6C1
    style CleanLog fill:#87CEEB
```

### Timeline Visualization

```mermaid
timeline
    title Sliding Window Log (60s window, limit=10)
    section T=0s
        Start : Empty log
    section T=10s
        5 requests : [10s, 10s, 10s, 10s, 10s]
    section T=30s
        3 more requests : [10s, 10s, 10s, 10s, 10s, 30s, 30s, 30s]
    section T=65s
        Cleanup : Remove T=10s timestamps (too old)
        : Window now [5s-65s]
    section T=70s
        Current window : [10s-70s]
        : Valid: [30s, 30s, 30s] (3 requests)
        : Can accept 7 more
```

### Visual Timeline

```
Window size: 10 seconds
Current time: T=15s

Timeline: [0s -------- 5s -------- 10s ------- 15s ------- 20s]

Window: [←───── 10s ──────→]
         |                  ↑
         5s                15s (now)

Requests in log:
  @ 3s: Too old, removed ✗
  @ 6s: Within window ✓
  @ 8s: Within window ✓
  @ 12s: Within window ✓
  @ 13s: Within window ✓
  @ 15s: New request ✓

Count: 5 requests in last 10 seconds
```

### No Boundary Burst!

```
Configuration: 10 requests per minute

Fixed Window Problem:
  T=59s: 10 requests (Window 1)
  T=60s: 10 requests (Window 2) → 20 in 1 second!

Sliding Window Log Solution:
  T=59s: 10 requests added to log
  T=60s: New request arrives
         Window: [T=0s to T=60s]
         Count in log: 10 requests
         10 >= 10 limit → REJECT ✓
  
  No boundary burst! Problem solved!
```

### Implementation

```python
class SlidingWindowLog:
    def __init__(self, limit, window_size):
        self.limit = limit
        self.window_size = window_size  # seconds
        self.log = []  # List of timestamps
    
    def allow_request(self):
        current_time = time.time()
        
        # Remove old timestamps outside window
        cutoff_time = current_time - self.window_size
        self.log = [ts for ts in self.log if ts > cutoff_time]
        
        # Check if under limit
        if len(self.log) < self.limit:
            self.log.append(current_time)
            return True
        
        return False
```

### Advantages of Sliding Window Log

#### ✅ Pros

1. **Perfect Accuracy**
   ```
   Every request is tracked precisely
   No boundary issues
   Exact rate limiting
   ```

2. **No Burst Problem**
   ```
   Window slides continuously
   Always checks last N seconds
   Can't game the system at boundaries
   ```

3. **Simple Logic**
   ```
   Easy to understand
   Straightforward implementation
   No complex math
   ```

#### ❌ Cons

1. **High Memory Usage**
   ```
   Must store every request timestamp
   
   Example: 1 million requests/hour
   - 8 bytes per timestamp
   - 1M × 8 bytes = 8 MB per user!
   
   For 10,000 users = 80 GB memory! 😱
   ```

2. **Slower Performance**
   ```
   Must scan and filter log on every request
   Time complexity: O(n) where n = log size
   
   vs Fixed Window: O(1)
   ```

3. **Not Practical for High Traffic**
   ```
   Fine for: 100 req/min per user
   Problematic for: 10,000 req/min per user
   ```

### When to Use Sliding Window Log

✅ **Use when:**
- Accuracy is critical (compliance, SLA)
- Traffic is moderate (< 1000 req/min per user)
- Memory is not a constraint
- Willing to pay performance cost for precision

❌ **Don't use when:**
- High traffic volume
- Memory is limited
- Need high performance
- Approximate limits are acceptable

---

## Algorithm 2: Sliding Window Counter

### The Big Idea

**Problem:**  
- Sliding Window Log: accurate but memory-heavy
- Fixed Window: memory-light but boundary bursts

**Solution:**  
Combine both! Use approximation to get "good enough" accuracy with low memory.

### How It Works

Use two windows:
1. **Previous window** (complete)
2. **Current window** (in progress)

Calculate a **weighted count** based on time overlap:

```
Previous Window        Current Window
[──────────────]      [──────────────]
    30 requests           10 requests
                    ↑
                    Now (30% into current window)

Overlap with previous window: 70%

Weighted count = (30 × 70%) + 10
               = 21 + 10
               = 31 requests
```

### Mathematical Formula

```
current_time = T
window_start = start of current window
previous_window_count = requests in previous window
current_window_count = requests in current window
window_size = window duration

elapsed_in_current = current_time - window_start
overlap_percentage = (window_size - elapsed_in_current) / window_size

weighted_count = (previous_window_count × overlap_percentage) 
                 + current_window_count

If weighted_count < limit:
    Allow request
Else:
    Reject request
```

### Step-by-Step Example

```
Configuration:
- Limit: 100 requests per minute (60 seconds)
- Window size: 60 seconds

Timeline:
Previous Window: [10:00:00 - 10:00:59]  → 80 requests
Current Window:  [10:01:00 - 10:01:59]  → 30 requests (so far)

Current Time: 10:01:20 (20 seconds into current window)

Step 1: Calculate elapsed time
  elapsed = 10:01:20 - 10:01:00 = 20 seconds

Step 2: Calculate overlap percentage
  overlap = (60 - 20) / 60 = 40 / 60 = 0.667 (66.7%)

Step 3: Calculate weighted count
  weighted = (80 × 0.667) + 30
           = 53.33 + 30
           = 83.33

Step 4: Check limit
  83.33 < 100 → Allow! ✓
```

### Complete Flow Diagram

```mermaid
flowchart TD
    Start([Request Arrives]) --> GetTime[Get current_time]
    GetTime --> CalcElapsed[Calculate elapsed:<br/>current_time - window_start]
    CalcElapsed --> CheckExpired{elapsed >=<br/>window_size?}
    
    CheckExpired -->|Yes| MoveWindow[🔄 Move to next window:<br/>prev_count = curr_count<br/>curr_count = 0<br/>window_start = current_time<br/>elapsed = 0]
    CheckExpired -->|No| KeepWindow[Keep current window]
    
    MoveWindow --> CalcWeighted
    KeepWindow --> CalcWeighted[Calculate weighted count:<br/>overlap = window_size - elapsed / window_size<br/>weighted = prev_count × overlap + curr_count]
    
    CalcWeighted --> CheckLimit{weighted <<br/>limit?}
    
    CheckLimit -->|Yes| Increment[curr_count += 1]
    CheckLimit -->|No| Reject[❌ Reject Request<br/>HTTP 429]
    
    Increment --> Allow[✅ Allow Request<br/>HTTP 200]
    
    Allow --> End([Return to client])
    Reject --> End
    
    style Allow fill:#90EE90
    style Reject fill:#FFB6C1
    style CalcWeighted fill:#FFD700
    style MoveWindow fill:#87CEEB
```

### Weighted Calculation Visualization

```mermaid
graph LR
    subgraph Previous Window
        P1[80 requests<br/>Complete window<br/>T=0-59s]
    end
    
    subgraph Current Window
        C1[30 requests<br/>20s elapsed<br/>T=60-79s]
    end
    
    subgraph Calculation
        O[Overlap: 66.7%<br/>40s/60s remaining]
        W[Weighted Count:<br/>80 × 0.667 + 30<br/>= 83.3 requests]
    end
    
    P1 --> O
    C1 --> O
    O --> W
    
    style W fill:#FFD700
    style O fill:#87CEEB
```

### Visual Representation

```
Time: 10:01:20

Previous Window [10:00:00 - 10:00:59]    Current Window [10:01:00 - 10:01:59]
[████████████████████████████████]      [████████░░░░░░░░░░░░░░░░░░░░░░░]
       80 requests                              30 requests
                                         ↑
                                         Now (20s into window)

Sliding Window [10:00:20 - 10:01:20]:
[════════════════════════════════]
          ↑                        ↑
    Use 66.7% of                20s of
    previous window             current window

Weighted Count:
  80 × 66.7% = 53.3  (from previous)
  30 × 100% = 30.0   (from current)
  Total = 83.3 requests in sliding window
```

### Why Overlap Works

The overlap percentage represents how much the sliding window overlaps with the previous fixed window:

```
At T=0s into current window (window just started):
- Overlap = 100%
- Use all of previous window + none of current
- weighted = (prev × 1.0) + (curr × 1.0)

At T=30s into current window (halfway):
- Overlap = 50%
- Use half of previous + half of current
- weighted = (prev × 0.5) + (curr × 1.0)

At T=60s (window ending):
- Overlap = 0%
- Use none of previous (too old) + all of current
- weighted = (prev × 0.0) + (curr × 1.0)

Smooth transition!
```

### Implementation

```python
class SlidingWindowCounter:
    def __init__(self, limit, window_size):
        self.limit = limit
        self.window_size = window_size
        self.previous_count = 0
        self.current_count = 0
        self.current_window_start = time.time()
    
    def allow_request(self):
        current_time = time.time()
        elapsed = current_time - self.current_window_start
        
        # Check if we need to move to next window
        if elapsed >= self.window_size:
            # Move to next window
            self.previous_count = self.current_count
            self.current_count = 0
            self.current_window_start = current_time
            elapsed = 0
        
        # Calculate weighted count
        overlap_ratio = (self.window_size - elapsed) / self.window_size
        weighted_count = (self.previous_count * overlap_ratio) + self.current_count
        
        # Check limit
        if weighted_count < self.limit:
            self.current_count += 1
            return True
        
        return False
```

### Accuracy Analysis

**How accurate is the approximation?**

```
Scenario: Limit 100 req/min

Worst case (all requests at boundaries):
Previous: 100 requests at T=59s
Current: 100 requests at T=0s

At T=30s:
  overlap = 50%
  weighted = (100 × 0.5) + 100 = 150
  → Reject correctly ✓

Fixed Window would allow both!

Best case (evenly distributed):
Previous: 100 requests spread out
Current: 50 requests spread out
  
Approximation error: < 1%
```

**Empirical accuracy:** 95-99% compared to Sliding Window Log

### Advantages of Sliding Window Counter

#### ✅ Pros

1. **Memory Efficient**
   ```
   Only store:
   - previous_count: int (4 bytes)
   - current_count: int (4 bytes)
   - window_start: timestamp (8 bytes)
   
   Total: ~16-20 bytes per user
   
   vs Sliding Window Log: 8 bytes × number of requests
   ```

2. **Good Accuracy**
   ```
   95-99% accurate in practice
   Prevents boundary bursts
   Close enough for most use cases
   ```

3. **Fast Performance**
   ```
   Time complexity: O(1)
   Just arithmetic operations
   No scanning or filtering needed
   ```

4. **Recommended for Production**
   ```
   Best balance of:
   - Accuracy
   - Performance
   - Memory usage
   - Simplicity
   ```

#### ❌ Cons

1. **Approximation**
   ```
   Not 100% accurate
   Small error margin
   
   For strict compliance: use Sliding Window Log
   For most APIs: good enough
   ```

2. **Slightly More Complex**
   ```
   More complex than Fixed Window
   Requires weighted calculation
   Need to understand the math
   ```

### When to Use Sliding Window Counter

✅ **Use when (Recommended for most cases):**
- Need good accuracy without boundary bursts
- High traffic volume
- Memory efficiency important
- Production systems
- Balance of all factors needed

❌ **Don't use when:**
- Need 100% perfect accuracy (use Sliding Window Log)
- Simplicity is paramount (use Fixed Window)
- Low traffic and unlimited memory (use Sliding Window Log)

---

## Comparison: All Five Algorithms

### Memory Usage

```
Per-user memory for 1 hour window, 1000 requests:

Token Bucket:        24 bytes         ████░░░░░░
Leaky Bucket:        24 + queue       ████░░░░░░
Fixed Window:        16 bytes         ███░░░░░░░
Sliding Window Log:  8000 bytes       ██████████
Sliding Counter:     20 bytes         ████░░░░░░

Winner: Fixed Window (but least accurate)
Balanced: Sliding Window Counter
```

### Accuracy

```
Preventing boundary bursts:

Token Bucket:        N/A (allows bursts by design)
Leaky Bucket:        N/A (queues requests)
Fixed Window:        ❌ Has boundary burst problem
Sliding Window Log:  ✅ 100% accurate
Sliding Counter:     ✅ 95-99% accurate

Winners: Sliding Window Log & Counter
```

### Performance (throughput)

```
Requests per second:

Token Bucket:        ██████████ 100k/s
Leaky Bucket:        ████████░░  80k/s
Fixed Window:        ██████████ 110k/s (fastest)
Sliding Window Log:  ████░░░░░░  40k/s (slowest)
Sliding Counter:     █████████░  90k/s

Winner: Fixed Window
Good enough: Sliding Window Counter
```

### Implementation Complexity

```
Token Bucket:        ████░░░░░░ Easy
Leaky Bucket:        ██████░░░░ Medium
Fixed Window:        ███░░░░░░░ Very Easy
Sliding Window Log:  █████░░░░░ Easy-Medium
Sliding Counter:     ███████░░░ Medium

Simplest: Fixed Window
Balanced: Token Bucket or Sliding Window Log
```

### Use Case Recommendations

```
Use Case                        Best Algorithm
────────────────────────────────────────────────────────
User-facing API                 Token Bucket
Protecting backend service      Leaky Bucket
Simple quota system             Fixed Window
Strict rate enforcement         Sliding Window Log
Production API (general)        Sliding Window Counter ⭐
High-traffic system             Sliding Window Counter
Low-traffic, high accuracy      Sliding Window Log
Embedded/IoT (low memory)       Fixed Window
Billing/metering                Fixed Window
DDoS protection                 Token Bucket
Login rate limiting             Fixed Window or Token Bucket
```

---

## Deep Dive: Sliding Window Counter Math

### Why the Formula Works

The key insight: approximate request distribution

```
Assume requests are evenly distributed within each window

Previous Window [0-60s]: 100 requests
  Average: 100/60 = 1.67 requests per second
  
Current time: 20s into current window

In last 60 seconds:
  - From previous window: 40 seconds (T=20 to T=60)
    Estimated requests: 40 × 1.67 = 66.7
  - From current window: 20 seconds (T=0 to T=20)
    Actual requests: current_count
    
Total ≈ 66.7 + current_count
```

### Formula Derivation

```
Let:
  Wp = previous window count
  Wc = current window count
  T = window size
  t = time elapsed in current window

Sliding window covers:
  - (T - t) seconds from previous window
  - t seconds from current window

Assuming uniform distribution:
  Previous window contribution = Wp × (T - t) / T
  Current window contribution = Wc × t / t = Wc

Total = Wp × (T - t) / T + Wc
      = Wp × overlap_ratio + Wc

Where overlap_ratio = (T - t) / T
```

### Error Analysis

**When is the approximation most accurate?**

✅ When requests are evenly distributed:
```
Previous: [●●●●●●●●●●] (evenly spread)
Current:  [●●●●●●●●●●] (evenly spread)

Error: < 1%
```

❌ When requests are clustered:
```
Previous: [          ●●●●●●●●●●] (all at end)
Current:  [●●●●●●●●●●          ] (all at start)

Error: ~5-10%
But still much better than Fixed Window!
```

### Real-World Performance

In practice, with typical API traffic:
- **Average error**: 1-2%
- **Maximum error**: 5-10% (rare edge cases)
- **Boundary burst prevention**: Yes ✓

Much better than Fixed Window, nearly as good as Sliding Window Log.

---

## Visual Summary

### Sliding Window Log
```
Precise timestamp tracking
[T1][T2][T3][T4]...[Tn]
      ↓ Filter old
  [T3][T4][Tn]
      ↓ Count
    Valid count

Pros: 100% accurate
Cons: High memory
```

### Sliding Window Counter
```
Two counters with weighted overlap
Prev Window [40]    Curr Window [20]
    ↓                    ↓
    × 60% overlap    + 100%
    = 24             + 20
    = 44 (weighted count)

Pros: Balanced, recommended
Cons: ~1% error margin
```

---

## Key Takeaways

🎯 **Sliding Window Log**:
- Perfect accuracy, solves boundary burst
- High memory cost (8 bytes × requests)
- Use for: Critical systems, moderate traffic

🎯 **Sliding Window Counter**:
- **Recommended for most production systems** ⭐
- Great accuracy (95-99%), low memory
- Fast performance, prevents boundary bursts
- Use for: General APIs, high traffic

🎯 **Decision Guide**:
- Need perfect accuracy? → Sliding Window Log
- Need performance + good accuracy? → Sliding Window Counter
- Need simplicity? → Fixed Window (accept boundary bursts)

---

## Next Steps

Ready to implement? Head to `exercise.md` to build both algorithms!


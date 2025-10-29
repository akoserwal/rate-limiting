# Leaky Bucket and Fixed Window - Deep Dive

## Recap: Token Bucket

Before diving into new algorithms, let's quickly recap Token Bucket:

```
Token Bucket:
- Tokens accumulate over time
- Requests consume tokens
- Allows bursts (if tokens available)
- Good for: APIs that can handle spikes
```

Now let's explore two more approaches!

---

## Algorithm 1: Leaky Bucket

### Core Metaphor

Imagine a bucket with a small hole at the bottom:

```
    Requests Pour In
         ↓↓↓
    ┌─────────────┐
    │   [3][2][1] │ ← Queue of requests
    │             │
    └──────┬──────┘
           │ Hole (leak)
           ↓
    Process at fixed rate
    (e.g., 10 req/sec)
```

### How It Works

Unlike Token Bucket which stores "permission tokens," Leaky Bucket stores the **actual requests** in a queue.

```
Key Idea: Requests leak out (process) at a constant rate
```

### Step-by-Step Flow

```
Time: T=0s
Queue: [] (empty, capacity=5, leak_rate=1 req/sec)
Action: Request A arrives
Result: ✓ Add to queue
Queue: [A]

Time: T=0.5s
Queue: [A] (no leak yet, < 1 second elapsed)
Action: Request B arrives
Result: ✓ Add to queue
Queue: [A, B]

Time: T=1s
Queue: [A, B]
Action: Leak occurs (1 request processed)
Queue: [B] (A was processed)
Action: Request C arrives
Result: ✓ Add to queue
Queue: [B, C]

Time: T=2s
Queue: [B, C]
Action: Leak occurs
Queue: [C]

Time: T=3s
Queue: [C]
Action: 6 requests arrive simultaneously
Result: 
  - Requests 1-4: ✓ Added to queue
  - Requests 5-6: ✗ Rejected (queue full at capacity 5)
Queue: [C, 1, 2, 3, 4] (full!)
```

### Complete Flow Diagram

```mermaid
flowchart TD
    Start([Request Arrives]) --> Leak[Calculate leakage:<br/>elapsed × leak_rate]
    Leak --> RemoveLeaked[Remove processed requests<br/>from queue]
    RemoveLeaked --> CheckCapacity{Queue size <<br/>capacity?}
    
    CheckCapacity -->|Yes| AddToQueue[Add request to queue<br/>queue_size += 1]
    CheckCapacity -->|No| Reject[❌ Reject Request<br/>Queue Full<br/>HTTP 429]
    
    AddToQueue --> UpdateTime[Update last_leak_time]
    UpdateTime --> Allow[✅ Allow Request<br/>Queued for processing]
    
    Allow --> Background[Background Process:<br/>Process queue at leak_rate]
    Background --> End([Request processed])
    Reject --> End
    
    style Allow fill:#90EE90
    style Reject fill:#FFB6C1
    style Background fill:#87CEEB
```

### Processing Sequence Diagram

```mermaid
sequenceDiagram
    participant C as Client
    participant B as Leaky Bucket
    participant P as Processor
    participant S as Service
    
    C->>B: Request 1
    B->>B: Add to queue
    B-->>C: 202 Accepted (queued)
    
    C->>B: Request 2
    B->>B: Add to queue
    B-->>C: 202 Accepted (queued)
    
    C->>B: Request 3
    B->>B: Add to queue
    B-->>C: 202 Accepted (queued)
    
    Note over P: Process at fixed rate<br/>(leak_rate)
    
    P->>B: Get next request
    B->>P: Request 1
    P->>S: Process Request 1
    S-->>P: Done
    
    P->>B: Get next request
    B->>P: Request 2
    P->>S: Process Request 2
    S-->>P: Done
    
    Note over B,P: Smooth, steady processing<br/>regardless of input bursts
```

### Leaky Bucket Parameters

1. **Queue Capacity** (`capacity`)
   - Maximum number of requests that can wait
   - Acts as a buffer for bursts
   
2. **Leak Rate** (`leak_rate`)
   - How fast requests are processed (req/sec)
   - Determines steady-state throughput
   
3. **Current Queue** (`queue`)
   - List/array of pending request timestamps
   - Size varies from 0 to capacity

### Implementation Approaches

#### Approach 1: Actual Queue (Intuitive)

```python
class LeakyBucket:
    def __init__(self, capacity, leak_rate):
        self.capacity = capacity
        self.leak_rate = leak_rate
        self.queue = []
        self.last_leak_time = time.time()
    
    def allow_request(self):
        self._leak()  # Process pending requests
        
        if len(self.queue) < self.capacity:
            self.queue.append(time.time())
            return True
        return False
    
    def _leak(self):
        """Process requests at the leak rate."""
        current_time = time.time()
        elapsed = current_time - self.last_leak_time
        
        # Calculate how many requests to process
        requests_to_process = int(elapsed * self.leak_rate)
        
        # Remove processed requests from queue
        self.queue = self.queue[requests_to_process:]
        
        self.last_leak_time = current_time
```

#### Approach 2: Counter-Based (Efficient)

Instead of storing actual requests, just count them:

```python
class LeakyBucket:
    def __init__(self, capacity, leak_rate):
        self.capacity = capacity
        self.leak_rate = leak_rate
        self.queue_size = 0  # Just a counter
        self.last_leak_time = time.time()
    
    def allow_request(self):
        self._leak()
        
        if self.queue_size < self.capacity:
            self.queue_size += 1
            return True
        return False
    
    def _leak(self):
        """Reduce queue size based on leak rate."""
        current_time = time.time()
        elapsed = current_time - self.last_leak_time
        
        # Calculate leakage
        leaked = elapsed * self.leak_rate
        self.queue_size = max(0, self.queue_size - leaked)
        
        self.last_leak_time = current_time
```

### Visual Comparison: Token Bucket vs Leaky Bucket

```
Scenario: 10 requests arrive instantly, then nothing

Token Bucket (capacity=10, refill=1/sec):
T=0s:  10 requests → All processed immediately ⚡
T=1s:  Idle
T=2s:  Idle

Leaky Bucket (capacity=10, leak=1/sec):
T=0s:  10 requests → Queued
T=1s:  9 in queue (1 leaked/processed) 〰️
T=2s:  8 in queue (1 leaked)
T=3s:  7 in queue (1 leaked)
...
T=10s: All processed

Token Bucket: FAST (if tokens available)
Leaky Bucket: STEADY (consistent rate)
```

### Advantages of Leaky Bucket

#### ✅ Pros

1. **Predictable Output Rate**
   ```
   Input:  ⚡⚡⚡⚡⚡ (burst)
   Output: ◆...◆...◆...◆...◆ (steady)
   
   Perfect for downstream services that need consistent load
   ```

2. **Protects Downstream**
   - Database won't get sudden spike
   - External APIs won't be overwhelmed
   - System load is smooth

3. **Fair Queuing**
   - First-come, first-served
   - Natural buffering during spikes

#### ❌ Cons

1. **Adds Latency**
   ```
   Request arrives → Queued → Wait → Processed
   
   In Token Bucket: Immediate (if tokens available)
   In Leaky Bucket: Delayed (queued for processing)
   ```

2. **Recent Requests Dropped**
   ```
   Queue full:
   [Old][Old][Old][Old][Old]
         ↑
         Queue capacity reached
   
   New request → ✗ Rejected (even though old ones are pending)
   ```

3. **More Complex**
   - Need to manage queue
   - Track processing state
   - Handle timing carefully

### When to Use Leaky Bucket

✅ **Use Leaky Bucket when:**
- Downstream services need steady, predictable load
- You're rate limiting calls to external APIs
- System stability > user latency
- Processing capacity is fixed

❌ **Don't use when:**
- User experience requires immediate response
- Bursts are legitimate and should be handled quickly
- Latency is critical

### Real-World Use Cases

1. **API Gateway to Microservices**
   ```
   Internet (spiky) → Leaky Bucket → Microservice (steady load)
   ```

2. **Email Sending Service**
   ```
   User triggers → Queue → Send at 100 emails/min (SMTP limit)
   ```

3. **Database Write Limiter**
   ```
   Write requests → Queue → Process at DB capacity rate
   ```

---

## Algorithm 2: Fixed Window Counter

### Core Metaphor

Divide time into fixed windows and count requests in each window:

```
Time Windows (1 minute each):

Window 1           Window 2           Window 3
[0:00 - 0:59]     [1:00 - 1:59]     [2:00 - 2:59]
     ↓                 ↓                 ↓
  Count: 8          Count: 3          Count: 10
  Limit: 10✓        Limit: 10✓        Limit: 10✓
```

### How It Works

```
1. Define a time window (e.g., 1 minute)
2. Count requests in current window
3. If count < limit → Allow
4. If count >= limit → Reject
5. At window boundary → Reset counter to 0
```

### Step-by-Step Example

```
Limit: 5 requests per minute
Window size: 60 seconds

Time: 10:00:00 (Window start)
Counter: 0
Request arrives → Counter: 1 ✓ Allow

Time: 10:00:15
Counter: 1
Request arrives → Counter: 2 ✓ Allow

Time: 10:00:30
Counter: 2
Requests arrive: 3 rapid requests
Counter: 5 ✓ Allow all (5 <= limit)

Time: 10:00:45
Counter: 5
Request arrives → ✗ Reject (5 >= limit)

Time: 10:01:00 (New window!)
Counter: 0 (RESET)
Request arrives → Counter: 1 ✓ Allow
```

### The Boundary Burst Problem 🚨

This is the MAIN issue with Fixed Window:

```
Window 1 [10:00:00 - 10:00:59]
Window 2 [10:01:00 - 10:01:59]

Limit: 10 requests per minute

10:00:50: 10 requests arrive (Counter: 10) ✓ All allowed
10:00:59: Counter: 10 (at limit)

10:01:00: NEW WINDOW! Counter resets to 0
10:01:00: 10 requests arrive (Counter: 10) ✓ All allowed

Result: 20 requests in 10 seconds!
Limit was supposed to be 10 per minute!
```

**Visual Representation:**

```
        Window 1              Window 2
|←──────── 60s ────────→|←──────── 60s ────────→|
                      ⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡ 
                      ↑ (10 req)
                                  ⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡
                                  ↑ (10 req)
                      
10 @ T=59s + 10 @ T=60s = 20 requests in 1 second!
```

### Fixed Window Parameters

1. **Limit** (`limit`)
   - Maximum requests per window
   
2. **Window Size** (`window_size`)
   - Duration of each window (in seconds)
   - Common values: 1, 60, 3600 (1 hour)
   
3. **Current Count** (`counter`)
   - Requests in current window
   
4. **Window Start** (`window_start`)
   - Timestamp when current window began

### Implementation

```python
class FixedWindowCounter:
    def __init__(self, limit, window_size):
        self.limit = limit
        self.window_size = window_size  # in seconds
        self.counter = 0
        self.window_start = time.time()
    
    def allow_request(self):
        current_time = time.time()
        
        # Check if we're in a new window
        if current_time - self.window_start >= self.window_size:
            # Reset for new window
            self.counter = 0
            self.window_start = current_time
        
        # Check limit
        if self.counter < self.limit:
            self.counter += 1
            return True
        
        return False
```

### Complete Flow Diagram

```mermaid
flowchart TD
    Start([Request Arrives]) --> GetTime[Get current time]
    GetTime --> CalcWindow[Calculate window:<br/>elapsed = now - window_start]
    CalcWindow --> CheckWindow{elapsed >=<br/>window_size?}
    
    CheckWindow -->|Yes| NewWindow[🔄 New Window!<br/>counter = 0<br/>window_start = now]
    CheckWindow -->|No| SameWindow[Same window<br/>Keep counter]
    
    NewWindow --> CheckLimit
    SameWindow --> CheckLimit{counter <<br/>limit?}
    
    CheckLimit -->|Yes| Increment[counter += 1]
    CheckLimit -->|No| Reject[❌ Reject Request<br/>Limit exceeded<br/>HTTP 429]
    
    Increment --> Allow[✅ Allow Request<br/>HTTP 200]
    
    Allow --> End([Return to client])
    Reject --> End
    
    style Allow fill:#90EE90
    style Reject fill:#FFB6C1
    style NewWindow fill:#FFD700
```

### Boundary Burst Timeline

```mermaid
gantt
    title Fixed Window - Boundary Burst Problem
    dateFormat ss
    axisFormat %Ss
    
    section Window 1 (0-59s)
    Requests 1-10 at T=50s :active, w1r, 50, 1s
    All allowed :done, 50, 9s
    
    section Window 2 (60-119s)
    Window Reset :milestone, m1, 60, 0s
    Requests 11-20 at T=60s :active, w2r, 60, 1s
    All allowed :done, 60, 1s
    
    section Problem
    20 requests in 1 second! :crit, burst, 50, 11s
```

### Advantages of Fixed Window

#### ✅ Pros

1. **Extremely Simple**
   ```python
   # Minimal state
   counter = 0
   window_start = time
   
   # Simple logic
   if counter < limit:
       allow()
   ```

2. **Memory Efficient**
   ```
   Only need:
   - limit: int (4 bytes)
   - counter: int (4 bytes)
   - window_start: timestamp (8 bytes)
   Total: ~16 bytes per user
   
   vs Token Bucket: ~24 bytes
   vs Sliding Window Log: 8 bytes × number of requests
   ```

3. **Very Fast**
   ```
   Operations:
   - Check time: O(1)
   - Increment counter: O(1)
   - No loops, no queue operations
   ```

4. **Easy to Understand**
   - Non-technical people can grasp it
   - Simple to explain to stakeholders

#### ❌ Cons

1. **Boundary Burst Problem**
   - As shown above, can get 2× traffic at boundaries
   - Not suitable for strict rate limiting

2. **Uneven Distribution**
   ```
   Scenario: 100 req/hour limit
   
   User sends 100 requests in first minute
   → Allowed ✓
   → But must wait 59 minutes for next request
   
   vs Token Bucket: Would spread out naturally
   ```

3. **Coarse Granularity**
   - Only accurate at window boundaries
   - Short windows = more resets
   - Long windows = less accurate

### When to Use Fixed Window

✅ **Use Fixed Window when:**
- Simplicity is paramount
- Approximate limits are acceptable
- Very high throughput needed (minimal overhead)
- Quota systems (e.g., "1000 API calls per day")

❌ **Don't use when:**
- Strict rate limiting required
- Boundary bursts are unacceptable
- Need precision in enforcement

### Real-World Use Cases

1. **Daily Quotas**
   ```
   "Free tier: 1000 requests per day"
   Window: 24 hours (86400 seconds)
   Reset: Midnight
   ```

2. **Simple API Rate Limiting**
   ```
   "100 requests per hour"
   Windows: 1 hour each
   Good enough for non-critical APIs
   ```

3. **Billing/Metering**
   ```
   "Count requests per billing period"
   Easy to calculate, matches billing cycle
   ```

---

## Comparison: Three Algorithms Side by Side

### Behavior Under Burst

```
Scenario: 100 requests arrive instantly
Then: 1 request per second for next 10 seconds

Token Bucket (capacity=100, refill=10/sec):
T=0s:  100 requests → All allowed ✓ (burst)
T=1-10s: 10 requests → All allowed ✓
Total: 110 allowed

Leaky Bucket (capacity=100, leak=10/sec):
T=0s:  100 requests → All queued
T=1s:  1 request → Queued (101 total, 1 rejected)
T=1-10s: Processing queue at 10/sec
Total: 100 allowed, 10 still processing

Fixed Window (limit=100, window=60s):
T=0s:  100 requests → All allowed ✓
T=1-10s: 10 requests → All rejected ✗ (limit reached)
Total: 100 allowed, 10 rejected
```

### Memory Footprint

```
For 1 million users:

Token Bucket:
- 24 bytes × 1M = 24 MB ✓

Leaky Bucket:
- 24 bytes + (queue size × 8 bytes) × 1M
- Varies: 24-200 MB depending on queue

Fixed Window:
- 16 bytes × 1M = 16 MB ✓✓ (winner)
```

### Accuracy

```
Token Bucket:    ████████░░ (80%) Good
Leaky Bucket:    ██████████ (95%) Excellent
Fixed Window:    █████░░░░░ (50%) Poor (boundary issues)
```

### Burst Tolerance

```
Token Bucket:    ██████████ High (allows bursts)
Leaky Bucket:    ████░░░░░░ Low (queues bursts)
Fixed Window:    ████████░░ Medium (allows bursts, then blocks)
```

### Implementation Complexity

```
Fixed Window:    ██░░░░░░░░ Very Easy
Token Bucket:    ████░░░░░░ Easy
Leaky Bucket:    ██████░░░░ Medium
```

### Decision Matrix

```
Need steady output?        → Leaky Bucket
Need to allow bursts?      → Token Bucket
Need simplicity?           → Fixed Window
Need precision?            → NOT Fixed Window
High traffic?              → Token or Fixed Window
Protecting downstream?     → Leaky Bucket
User experience priority?  → Token Bucket
```

## Visual Summary

### Token Bucket
```
    Accumulate tokens → Allow burst → Refill gradually
    
    Best for: User-facing APIs, bursty traffic
    Trade-off: May overwhelm downstream
```

### Leaky Bucket
```
    Queue requests → Process steadily → Predictable load
    
    Best for: Protecting services, steady output
    Trade-off: Adds latency
```

### Fixed Window
```
    Count in window → Reset boundary → Simple tracking
    
    Best for: Simple quotas, billing
    Trade-off: Boundary bursts
```

## Common Configurations

### API Rate Limits

```
Endpoint: GET /api/users

Token Bucket:
- Capacity: 100
- Refill: 10/sec
- Allows: Burst of 100, then 10/sec sustained

Leaky Bucket:
- Capacity: 50
- Leak: 10/sec
- Allows: Max 50 queued, processed at 10/sec

Fixed Window:
- Limit: 600
- Window: 60 seconds
- Allows: 600 per minute (but boundary bursts possible)
```

### Email Sending

```
Leaky Bucket (best choice):
- Capacity: 100
- Leak: 10/sec
- Why: SMTP servers need steady rate

Token Bucket (problematic):
- Capacity: 100
- Refill: 10/sec
- Issue: Burst of 100 might trigger SPAM filters
```

### Login Attempts

```
Fixed Window (acceptable):
- Limit: 5
- Window: 300 seconds (5 minutes)
- Why: Simple, security-focused

Token Bucket (better):
- Capacity: 5
- Refill: 1 per 60 seconds
- Why: Can retry immediately after timeout
```

## Key Takeaways

🎯 **Leaky Bucket**:
- Queue-based, steady output
- Best for protecting downstream
- Adds latency but prevents overload

🎯 **Fixed Window**:
- Simplest algorithm
- Fast and memory efficient
- Boundary burst problem makes it less accurate

🎯 **Choose based on**:
- Token: User experience, allow bursts
- Leaky: Steady load, protect services
- Fixed: Simplicity, rough limits OK

---

## Next Steps

Ready to implement? Head to `exercise.md` to build both algorithms!


# Token Bucket Algorithm - Deep Dive

## What is Rate Limiting?

Imagine a popular API service that receives millions of requests per day. Without rate limiting:
- A single user could overwhelm the server
- Malicious actors could DDoS the service
- Server costs could spiral out of control

**Rate limiting** is like a bouncer at a club - it controls how fast clients can enter (make requests).

## Real-World Examples

### 1. Twitter API
```
Free Tier: 500 tweets per day
Paid Tier: 10,000 tweets per day
```

### 2. GitHub API
```
Authenticated: 5,000 requests per hour
Unauthenticated: 60 requests per hour
```

### 3. Stripe Payment API
```
100 requests per second per API key
Prevents accidental loops from draining your account!
```

## The Token Bucket Algorithm

### Core Metaphor

Think of it like a bucket that holds tokens:

```
    🪣 Bucket (Capacity: 5 tokens)
    ┌─────────────┐
    │ ●●●●●       │ ← 5 tokens currently in bucket
    └─────────────┘
         ↓
    Every second, add 1 token (refill rate)
    
    Request arrives → Remove 1 token
    No tokens? → Reject request (429 Too Many Requests)
```

### Key Parameters

1. **Bucket Capacity** (`capacity`)
   - Maximum number of tokens the bucket can hold
   - Determines maximum burst size
   - Example: 10 tokens = can handle burst of 10 requests instantly

2. **Refill Rate** (`refill_rate`)
   - How fast tokens are added back
   - Usually measured in tokens per second
   - Example: 2 tokens/second = sustained rate of 2 requests/second

3. **Current Tokens** (`tokens`)
   - How many tokens are currently available
   - Decreases when requests are made
   - Increases over time (up to capacity)

### How It Works: Step by Step

```
Time: T=0 seconds
Bucket: [●●●●●] (5 tokens, capacity=5, refill=1 token/sec)
Action: Request arrives
Result: ✓ Allow (consume 1 token)
Bucket: [●●●●] (4 tokens)

Time: T=1 second
Bucket: [●●●●] (4 tokens + 1 refilled = 5 tokens, capped at capacity)
Action: Request arrives
Result: ✓ Allow (consume 1 token)
Bucket: [●●●●] (4 tokens)

Time: T=2 seconds
Bucket: [●●●●●] (5 tokens, capped at capacity)
Action: 6 requests arrive simultaneously
Result: 
  - Request 1-5: ✓ Allow (consume 5 tokens)
  - Request 6: ✗ Reject (no tokens left)
Bucket: [] (0 tokens)

Time: T=3 seconds
Bucket: [●] (0 + 1 refilled = 1 token)
Action: Request arrives
Result: ✓ Allow
Bucket: [] (0 tokens)
```

### Complete Flow Diagram

```mermaid
flowchart TD
    Start([Request Arrives]) --> Init{First<br/>request?}
    Init -->|Yes| CreateBucket[Create bucket:<br/>tokens = capacity<br/>last_refill = now]
    Init -->|No| Refill[Calculate elapsed time<br/>since last refill]
    
    CreateBucket --> CheckTokens
    Refill --> AddTokens[Add tokens:<br/>elapsed × refill_rate]
    AddTokens --> Cap[Cap at capacity:<br/>min tokens, capacity]
    Cap --> CheckTokens{Tokens >= 1?}
    
    CheckTokens -->|Yes| Consume[Consume token:<br/>tokens -= 1<br/>last_refill = now]
    CheckTokens -->|No| Reject[❌ Reject Request<br/>HTTP 429]
    
    Consume --> Allow[✅ Allow Request<br/>HTTP 200]
    
    Allow --> End([Return to client])
    Reject --> End
    
    style Allow fill:#90EE90
    style Reject fill:#FFB6C1
    style Cap fill:#FFD700
```

### State Diagram

```mermaid
stateDiagram-v2
    [*] --> Empty: Initialize
    Empty --> Filling: Time passes<br/>(refill tokens)
    Filling --> Partial: Request consumes<br/>some tokens
    Partial --> Full: Enough time<br/>passes
    Partial --> Empty: Requests consume<br/>all tokens
    Full --> Partial: Request consumes<br/>token
    
    Empty --> Empty: Request rejected<br/>(no tokens)
    Partial --> Partial: Refill + Consume<br/>balanced
    Full --> Full: Tokens capped<br/>at capacity
    
    note right of Empty
        tokens = 0
        All requests rejected
        Refilling over time
    end note
    
    note right of Full
        tokens = capacity
        Can handle burst
        Ready for traffic
    end note
    
    note right of Partial
        0 < tokens < capacity
        Normal operation
        Most common state
    end note
```

## The Refill Mechanism

### Continuous vs Discrete Refill

**Discrete Refill** (simpler but less accurate):
```python
# Add tokens at fixed intervals
every 1 second:
    tokens = min(capacity, tokens + 1)
```

**Continuous Refill** (more accurate):
```python
# Add tokens based on elapsed time
elapsed = current_time - last_refill_time
tokens_to_add = elapsed * refill_rate
tokens = min(capacity, tokens + tokens_to_add)
last_refill_time = current_time
```

### Example: Continuous Refill

```
capacity = 10
refill_rate = 2 tokens per second
current_tokens = 5
last_refill = T=0s

Request at T=3.5s:
elapsed = 3.5 - 0 = 3.5 seconds
tokens_to_add = 3.5 * 2 = 7 tokens
new_tokens = min(10, 5 + 7) = 10 tokens (capped)
last_refill = 3.5s

✓ Allow request
current_tokens = 10 - 1 = 9
```

## Burst Handling

### Why Token Bucket Allows Bursts

The bucket "saves up" tokens during quiet periods:

```
Scenario: capacity=100, refill_rate=10/sec

Quiet Period (10 seconds, no requests):
Tokens accumulate: 10 + 10 + 10 + ... = 100 tokens

Burst (instant):
100 requests arrive simultaneously
Result: ✓ All allowed! (consume all 100 tokens)

This is a FEATURE, not a bug!
```

### Burst vs Sustained Rate

```
Token Bucket Config:
- Capacity: 100 tokens
- Refill: 10 tokens/second

Burst Capacity: 100 requests instantly
Sustained Rate: 10 requests/second

Timeline:
T=0s:  [●●●●●●●●●●...] 100 tokens
       100 requests → all allowed
       [         ] 0 tokens

T=1s:  [●●●●●●●●●●] 10 tokens (refilled)
       10 requests → all allowed
       [         ] 0 tokens

T=2s:  [●●●●●●●●●●] 10 tokens
       20 requests → 10 allowed, 10 rejected
       [         ] 0 tokens
```

## Mathematical Model

### Formula for Available Tokens

```
tokens_available = min(
    capacity,
    last_tokens + (current_time - last_refill_time) * refill_rate
)
```

### Request Decision

```
if tokens_available >= 1:
    allow_request()
    tokens_available -= 1
else:
    reject_request()  # 429 Too Many Requests
```

## Advantages of Token Bucket

### ✅ Pros

1. **Memory Efficient**
   ```
   Only need to store:
   - capacity: integer
   - tokens: float
   - last_refill: timestamp
   - refill_rate: float
   Total: ~20-30 bytes per user
   ```

2. **Allows Bursts**
   - Good user experience
   - Handles legitimate traffic spikes
   - Natural accumulation during quiet periods

3. **Simple to Implement**
   - Few variables to track
   - Straightforward logic
   - Easy to reason about

4. **Flexible**
   - Can tune capacity and rate independently
   - Capacity controls burst size
   - Rate controls sustained throughput

### ❌ Cons

1. **Potential Downstream Overload**
   ```
   Token bucket allows 100 requests instantly
   ↓
   Database might not handle 100 simultaneous queries
   ↓
   Downstream service crashes
   ```

2. **Not Perfectly Smooth**
   - Can have spiky traffic patterns
   - Might not protect resources that need steady flow

## Edge Cases to Consider

### 1. First Request
```
Initial state: No last_refill_time
Solution: Initialize with full bucket
```

### 2. Long Idle Period
```
Problem: User idle for 1 hour
         Tokens calculation: 1 hour * rate = huge number
Solution: Cap at bucket capacity
```

### 3. Time Synchronization
```
Problem: System clock adjusted backwards
Solution: Handle negative elapsed time
         Use monotonic clock if available
```

### 4. Fractional Tokens
```
Refill rate: 0.5 tokens per second
After 1 second: 0.5 tokens
Question: Can this consume 1 token? No.
Solution: Track as float, consume only if >= 1
```

### 5. Concurrent Requests
```
Problem: Two threads check tokens simultaneously
Thread A: sees 1 token, decides to allow
Thread B: sees 1 token, decides to allow
Both decrement: -1 token! (Negative!)

Solution: Use atomic operations or locks
```

## Comparison: Token Bucket vs Others

```
Scenario: 100 req/min limit (capacity=100, rate=100/60 per sec)

Fixed Window:
Window 1 (0-59s): [100 req] ✓
Window 2 (60-119s): [100 req] ✓
Problem: 100 at T=59s + 100 at T=60s = 200 in 1 second!

Token Bucket:
T=0-59s: 100 requests spread out ✓
T=60s: Even if 200 requests arrive, only 100 tokens available
       100 allowed, 100 rejected ✓
No boundary problem!
```

## Visual Summary

```
┌─────────────────────────────────────────┐
│         TOKEN BUCKET RATE LIMITER       │
└─────────────────────────────────────────┘
                    │
        ┌───────────┴───────────┐
        ▼                       ▼
   Initialize              Request Arrives
   ┌─────────┐                 │
   │capacity │                 ▼
   │ tokens  │            Refill Tokens
   │last_time│            (continuous)
   │rate     │                 │
   └─────────┘                 ▼
                          Check Tokens
                               │
                    ┌──────────┼──────────┐
                    ▼                     ▼
              tokens >= 1           tokens < 1
                    │                     │
                    ▼                     ▼
            Consume 1 token         Reject Request
                    │                     │
                    ▼                     ▼
            Return: ALLOW          Return: REJECT
                                    HTTP 429
```

## Configuration Guidelines

### How to Choose Capacity

```
Questions:
1. What burst size is acceptable?
   - Small API: capacity = 10
   - Medium API: capacity = 100
   - Large API: capacity = 1000

2. How long to recover from burst?
   recovery_time = capacity / refill_rate
   
   Example: capacity=100, rate=10/s
   recovery_time = 100/10 = 10 seconds
```

### How to Choose Refill Rate

```
Questions:
1. What sustained rate do you support?
   - Light: 1-10 req/sec
   - Medium: 10-100 req/sec
   - Heavy: 100-1000 req/sec

2. What's your resource capacity?
   - Database can handle: X queries/sec
   - CPU can handle: Y requests/sec
   - Set refill_rate < min(X, Y)
```

### Common Configurations

```
API Type          Capacity  Refill Rate    Burst  Sustained
─────────────────────────────────────────────────────────────
Public Free API      10      1/sec         10     1 req/sec
Public Paid API     100     10/sec        100    10 req/sec
Internal API       1000    100/sec       1000   100 req/sec
Critical Resource     5    0.5/sec          5   0.5 req/sec
```

## Implementation Checklist

When implementing Token Bucket, make sure to:

- [ ] Initialize bucket with full tokens (good first impression!)
- [ ] Use continuous refill (not discrete intervals)
- [ ] Cap tokens at capacity (don't accumulate forever)
- [ ] Handle negative elapsed time (clock adjustments)
- [ ] Use float for tokens (support fractional refill rates)
- [ ] Consider thread safety (concurrent requests)
- [ ] Return rate limit headers (X-RateLimit-*)
- [ ] Log rejections for monitoring

## Practice Scenarios

### Scenario 1: API Rate Limit
```
Requirement: Allow 1000 requests per hour
Solution:
  capacity = 1000
  refill_rate = 1000 / 3600 ≈ 0.278 tokens/sec
  
Allows: Burst of 1000, then steady 0.278/sec
```

### Scenario 2: Login Attempts
```
Requirement: Prevent brute force, allow 5 tries, then 1 per minute
Solution:
  capacity = 5
  refill_rate = 1 / 60 ≈ 0.0167 tokens/sec
  
Allows: 5 quick attempts, then 1 per minute
```

### Scenario 3: Email Sending
```
Requirement: Send max 100 emails/day, but allow bursts of 10
Solution:
  capacity = 10
  refill_rate = 100 / 86400 ≈ 0.00116 tokens/sec
  
Allows: Burst of 10, total 100 per day
```

---

## Next Steps

Ready to implement? Head to `exercise.md` to start coding!

## Key Takeaways

🎯 **Token Bucket**:
- Best for APIs that can handle occasional bursts
- Memory efficient
- Good user experience (allows natural bursts)
- Need to consider downstream capacity

🔑 **Remember**:
- Capacity = Burst size
- Refill Rate = Sustained throughput
- Tokens accumulate during quiet periods
- Simple to implement, powerful in practice


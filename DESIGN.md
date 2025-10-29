# Rate Limiter Design Document

## Table of Contents
1. [Introduction](#introduction)
2. [Why Rate Limiting?](#why-rate-limiting)
3. [Core Concepts](#core-concepts)
4. [Rate Limiting Algorithms](#rate-limiting-algorithms)
5. [Architecture Patterns](#architecture-patterns)
6. [Distributed Systems](#distributed-systems)
7. [Trade-offs and Comparisons](#trade-offs-and-comparisons)

> 📊 **Visual Learner?** Check out [DIAGRAMS.md](DIAGRAMS.md) for comprehensive flow diagrams and visual representations of all concepts!

---

## Introduction

A **rate limiter** is a system that controls the rate at which clients can make requests to a service. It's a critical component for API protection, resource management, and ensuring fair usage.

### Key Questions a Rate Limiter Answers:
- Has this client exceeded their allowed request rate?
- Should we allow this request or reject it?
- How many requests can the client still make?

---

## Why Rate Limiting?

### 1. **Prevent Resource Exhaustion**
```
Without Rate Limiting:        With Rate Limiting:
┌─────────┐                  ┌─────────┐
│ Client  │─────────────────▶│ Client  │
└─────────┘                  └─────────┘
     │                            │
     ▼ 1000s of requests          ▼ Controlled flow
┌─────────┐                  ┌─────────┐
│ Server  │──▶ CRASH!        │ Server  │──▶ Stable
└─────────┘                  └─────────┘
```

### 2. **Prevent Abuse**
- Protect against DDoS attacks
- Stop brute force attempts
- Prevent API scraping

### 3. **Fair Resource Allocation**
- Ensure all users get fair access
- Prevent one client from monopolizing resources
- Implement tiered service levels

### 4. **Cost Control**
- Limit usage of expensive operations
- Control third-party API costs
- Manage infrastructure expenses

---

## Core Concepts

### 1. Rate Limit Parameters

```
Rate = Number of Requests / Time Window

Examples:
- 100 requests per second
- 1000 requests per hour
- 5 requests per minute per user
```

### 2. Rate Limit Strategies

**Per User/IP**: Different limits for each user
```
User A: 100 req/min ✓
User B: 100 req/min ✓
User C: 1000 req/min (premium) ✓
```

**Global**: Shared limit for all users
```
Total: 10,000 req/min across all users
```

**Per Resource**: Different limits per endpoint
```
GET /users: 1000 req/min
POST /users: 100 req/min
DELETE /users: 10 req/min
```

### 3. Response to Rate Limit Violation

When a limit is exceeded:
```
HTTP 429 Too Many Requests

Headers:
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1640995200
Retry-After: 60
```

---

## Rate Limiting Algorithms

### 1. Token Bucket Algorithm

#### Concept
Tokens are added to a bucket at a fixed rate. Each request consumes one token. If no tokens are available, the request is rejected.

#### Diagram
```
Time →

T=0s: [●●●●●] (5 tokens, capacity=5)
Request → consumes 1 token
T=1s: [●●●●] (4 tokens)
Request → consumes 1 token
T=2s: [●●●] (3 tokens)
      +1 token added (refill rate = 1/sec)
T=2s: [●●●●] (4 tokens)
```

#### Visual Flow
```
                ┌─────────────────┐
                │  Token Bucket   │
                │   [●●●●●]       │
                │  Capacity: 5    │
                └────────┬────────┘
                         │
                         │ Refill Rate: 2 tokens/sec
                         │
        Request ─────────┤
                         │
                         ▼
                 ┌───────────────┐
                 │ Token         │
                 │ Available?    │
                 └───┬───────┬───┘
                     │       │
                   YES      NO
                     │       │
                     ▼       ▼
                 Allow    Reject
                 Request  (429)
```

### Detailed Flow Diagram

```mermaid
flowchart TD
    Start([Request Arrives]) --> Init{First request?}
    Init -->|Yes| CreateBucket[Initialize:<br/>tokens = capacity<br/>last_refill = now]
    Init -->|No| Refill[Calculate elapsed time]
    
    CreateBucket --> CheckTokens
    Refill --> AddTokens[Add tokens:<br/>elapsed × refill_rate]
    AddTokens --> Cap[Cap at capacity]
    Cap --> CheckTokens{Tokens >= 1?}
    
    CheckTokens -->|Yes| Consume[tokens -= 1<br/>last_refill = now]
    CheckTokens -->|No| Reject[Return: False<br/>HTTP 429]
    
    Consume --> Allow[Return: True<br/>HTTP 200]
    
    Allow --> End([Continue])
    Reject --> End
    
    style Allow fill:#90EE90
    style Reject fill:#FFB6C1
```

#### Characteristics
- **Pros**: 
  - Allows bursts of traffic
  - Memory efficient
  - Simple to implement
- **Cons**: 
  - May allow bursts that overwhelm downstream services
- **Use Case**: APIs that can handle occasional bursts

#### Pseudocode
```python
class TokenBucket:
    def __init__(self, capacity, refill_rate):
        self.capacity = capacity
        self.tokens = capacity
        self.refill_rate = refill_rate  # tokens per second
        self.last_refill = now()
    
    def allow_request(self):
        self.refill()
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False
    
    def refill(self):
        now = current_time()
        elapsed = now - self.last_refill
        tokens_to_add = elapsed * self.refill_rate
        self.tokens = min(self.capacity, self.tokens + tokens_to_add)
        self.last_refill = now
```

---

### 2. Leaky Bucket Algorithm

#### Concept
Requests are added to a queue (bucket) and processed at a fixed rate. If the queue is full, new requests are rejected.

#### Diagram
```
Requests →  [1][2][3][4][5]  ← Queue (Bucket)
                  │
                  │ Process at fixed rate
                  ▼
             Processing at 10 req/sec
```

#### Visual Flow
```
        Requests
           │
           ▼
    ┌─────────────┐
    │    QUEUE    │
    │  [1][2][3]  │
    │  Max: 10    │
    └──────┬──────┘
           │ Fixed outflow rate
           │ (e.g., 10 req/sec)
           ▼
    ┌─────────────┐
    │  Processing │
    └─────────────┘

If Queue Full → Reject (429)
```

#### Characteristics
- **Pros**: 
  - Smooths out bursts
  - Predictable output rate
  - Protects downstream services
- **Cons**: 
  - Can add latency (requests wait in queue)
  - Recent requests may be dropped while old ones process
- **Use Case**: Systems that need smooth, steady traffic

#### Pseudocode
```python
class LeakyBucket:
    def __init__(self, capacity, leak_rate):
        self.capacity = capacity
        self.queue = []
        self.leak_rate = leak_rate  # requests per second
        self.last_leak = now()
    
    def allow_request(self):
        self.leak()
        if len(self.queue) < self.capacity:
            self.queue.append(current_time())
            return True
        return False
    
    def leak(self):
        now = current_time()
        elapsed = now - self.last_leak
        requests_to_process = int(elapsed * self.leak_rate)
        self.queue = self.queue[requests_to_process:]
        self.last_leak = now
```

---

### 3. Fixed Window Counter

#### Concept
Divide time into fixed windows. Count requests in each window. Reset counter at window boundaries.

#### Diagram
```
Time Windows (1 minute each):

Window 1 (0:00-0:59)     Window 2 (1:00-1:59)     Window 3 (2:00-2:59)
[●●●●●●●●] (8 req)       [●●●] (3 req)            [●●●●●●●●●●] (10 req)
  Limit: 10 ✓              Limit: 10 ✓              Limit: 10 ✓
```

#### Edge Case Problem
```
Window 1 (0:00-0:59)          Window 2 (1:00-1:59)
         ●●●●●●●● (8 req at 0:59)
                              ●●●●●●●● (8 req at 1:00)
                              
Combined: 16 requests in 1 second! (Burst at boundary)
Limit: 10 req/minute
```

#### Visual Flow
```
Current Window: [0:00 - 0:59]
Counter: 7
Limit: 10

Request arrives → Increment counter → 8
                  Is 8 ≤ 10? YES → Allow

Request arrives → Increment counter → 11
                  Is 11 ≤ 10? NO → Reject (429)

Time reaches 1:00 → Reset counter to 0
New Window: [1:00 - 1:59]
```

#### Characteristics
- **Pros**: 
  - Very simple to implement
  - Memory efficient (one counter per window)
  - Fast lookup
- **Cons**: 
  - Burst at window boundaries
  - Not accurate for short time periods
- **Use Case**: Simple rate limiting with lenient requirements

#### Pseudocode
```python
class FixedWindowCounter:
    def __init__(self, limit, window_size):
        self.limit = limit
        self.window_size = window_size  # in seconds
        self.counter = 0
        self.window_start = now()
    
    def allow_request(self):
        current = current_time()
        if current - self.window_start >= self.window_size:
            # New window
            self.counter = 0
            self.window_start = current
        
        if self.counter < self.limit:
            self.counter += 1
            return True
        return False
```

---

### 4. Sliding Window Log

#### Concept
Keep a log of all request timestamps. For each new request, remove old timestamps outside the window and check the count.

#### Diagram
```
Current Time: 10:05:30
Window: 1 minute (60 seconds)

Request Log:
[10:04:31, 10:04:45, 10:05:02, 10:05:15, 10:05:28]
    ✓         ✓         ✓         ✓         ✓

All within 60 seconds → Count = 5
If limit = 10 → Allow request
If limit = 5 → Reject request
```

#### Visual Flow
```
Timeline (1 minute window):
|←────────── 60 seconds ──────────→|
                                    ↑ Now: 10:05:30

Timestamps in log:
10:04:25 ← Remove (too old)
10:04:31 ← Keep
10:04:45 ← Keep
10:05:02 ← Keep
10:05:15 ← Keep
10:05:28 ← Keep

Valid timestamps: 5
Limit: 10
5 ≤ 10 → Allow request → Add 10:05:30 to log
```

#### Characteristics
- **Pros**: 
  - Very accurate
  - No boundary burst problem
  - Precise tracking
- **Cons**: 
  - High memory usage (stores all timestamps)
  - Slower (need to scan and filter timestamps)
- **Use Case**: When precision is critical and traffic is moderate

#### Pseudocode
```python
class SlidingWindowLog:
    def __init__(self, limit, window_size):
        self.limit = limit
        self.window_size = window_size  # in seconds
        self.log = []  # list of timestamps
    
    def allow_request(self):
        current = current_time()
        # Remove old timestamps
        cutoff = current - self.window_size
        self.log = [ts for ts in self.log if ts > cutoff]
        
        if len(self.log) < self.limit:
            self.log.append(current)
            return True
        return False
```

---

### 5. Sliding Window Counter

#### Concept
Combines fixed window counter with sliding window. Uses two windows: current and previous. Calculates a weighted count based on overlap.

#### Diagram
```
Previous Window [0:00-0:59]: 20 requests
Current Window [1:00-1:59]: 10 requests
Current Time: 1:30 (30 seconds into current window)

Overlap: 50% of previous window

Weighted Count = (20 × 50%) + 10 = 10 + 10 = 20

|←─── Previous ───→|←──── Current ────→|
[        20        ][       10         ]
                    ↑ 1:00              ↑ 1:30
                    |←─ 50% ─→|
```

#### Calculation Formula
```
current_time = 1:30
window_start = 1:00
previous_window_requests = 20
current_window_requests = 10

overlap_percentage = (60 - 30) / 60 = 0.5 (50%)

weighted_count = (previous_window_requests × overlap_percentage) 
                 + current_window_requests
               = (20 × 0.5) + 10
               = 20
```

#### Visual Flow
```
Time: 1:45 (45 seconds into window)

Previous [0:00-0:59]: 30 requests
Current [1:00-1:59]: 15 requests

Overlap: (60-45)/60 = 25%

Weighted = (30 × 0.25) + 15 = 7.5 + 15 = 22.5

If limit = 100 → Allow
If limit = 20 → Reject
```

#### Characteristics
- **Pros**: 
  - More accurate than fixed window
  - Memory efficient (only 2 counters)
  - Smooths boundary bursts
- **Cons**: 
  - Approximation (not 100% accurate)
  - Slightly more complex logic
- **Use Case**: Good balance between accuracy and performance

#### Pseudocode
```python
class SlidingWindowCounter:
    def __init__(self, limit, window_size):
        self.limit = limit
        self.window_size = window_size
        self.current_window_start = now()
        self.current_count = 0
        self.previous_count = 0
    
    def allow_request(self):
        current = current_time()
        elapsed = current - self.current_window_start
        
        if elapsed >= self.window_size:
            # Move to next window
            self.previous_count = self.current_count
            self.current_count = 0
            self.current_window_start = current
            elapsed = 0
        
        # Calculate weighted count
        overlap_ratio = (self.window_size - elapsed) / self.window_size
        weighted_count = (self.previous_count * overlap_ratio) + self.current_count
        
        if weighted_count < self.limit:
            self.current_count += 1
            return True
        return False
```

#### Flow Diagram

```mermaid
flowchart TD
    Start([Request Arrives]) --> GetTime[Get current_time]
    GetTime --> CalcElapsed[elapsed = <br/>current_time - window_start]
    CalcElapsed --> CheckExpired{elapsed >=<br/>window_size?}
    
    CheckExpired -->|Yes| MoveWindow[Move window:<br/>prev = curr<br/>curr = 0<br/>window_start = now<br/>elapsed = 0]
    CheckExpired -->|No| KeepWindow[Keep current window]
    
    MoveWindow --> CalcWeighted
    KeepWindow --> CalcWeighted[Calculate weighted:<br/>overlap = window_size - elapsed / window_size<br/>weighted = prev × overlap + curr]
    
    CalcWeighted --> CheckLimit{weighted <<br/>limit?}
    
    CheckLimit -->|Yes| Increment[curr += 1<br/>Return True]
    CheckLimit -->|No| Reject[Return False<br/>HTTP 429]
    
    Increment --> End([Allow])
    Reject --> End
    
    style Increment fill:#90EE90
    style Reject fill:#FFB6C1
    style CalcWeighted fill:#FFD700
```

---

## Architecture Patterns

### Single Server Architecture

```
┌─────────┐         ┌──────────────────────┐
│ Client  │────────▶│   API Server         │
└─────────┘         │                      │
                    │  ┌────────────────┐  │
                    │  │ Rate Limiter   │  │
                    │  │ (In-Memory)    │  │
                    │  └────────────────┘  │
                    │         │            │
                    │         ▼            │
                    │  ┌────────────────┐  │
                    │  │ Application    │  │
                    │  │ Logic          │  │
                    │  └────────────────┘  │
                    └──────────────────────┘
```

**Use Case**: Single instance applications, development environment

---

### Distributed Architecture with Redis

```
                    ┌──────────────────┐
                    │      Redis       │
                    │  (Shared State)  │
                    └────────┬─────────┘
                             │
            ┌────────────────┼────────────────┐
            │                │                │
            ▼                ▼                ▼
    ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
    │ API Server 1 │ │ API Server 2 │ │ API Server 3 │
    │              │ │              │ │              │
    │ ┌──────────┐ │ │ ┌──────────┐ │ │ ┌──────────┐ │
    │ │Rate Limit│ │ │ │Rate Limit│ │ │ │Rate Limit│ │
    │ └──────────┘ │ │ └──────────┘ │ │ └──────────┘ │
    └──────────────┘ └──────────────┘ └──────────────┘
            ▲                ▲                ▲
            │                │                │
            └────────────────┼────────────────┘
                             │
                    ┌────────┴─────────┐
                    │  Load Balancer   │
                    └────────┬─────────┘
                             │
                        ┌────┴────┐
                        │ Clients │
                        └─────────┘
```

**Use Case**: Horizontally scaled applications, microservices

#### Distributed System Flow

```mermaid
flowchart TD
    subgraph Clients
        C1[Client 1]
        C2[Client 2]
        C3[Client 3]
    end
    
    subgraph Load Balancer
        LB[Load Balancer]
    end
    
    subgraph Application Servers
        S1[Server 1<br/>Rate Limiter]
        S2[Server 2<br/>Rate Limiter]
        S3[Server 3<br/>Rate Limiter]
    end
    
    subgraph Redis Cluster
        R1[Redis Master<br/>Shared State]
        R2[Redis Replica]
    end
    
    C1 & C2 & C3 --> LB
    LB --> S1 & S2 & S3
    S1 & S2 & S3 -.->|INCR/EVALSHA| R1
    R1 -.->|Replicate| R2
    
    style R1 fill:#FF6B6B
    style R2 fill:#FFB6C1
    style S1 fill:#87CEEB
    style S2 fill:#87CEEB
    style S3 fill:#87CEEB
```

---

### Multi-Tier Rate Limiting

```
Layer 1: Global Rate Limit
┌────────────────────────────────────┐
│ 100,000 req/sec (all users)        │
└────────────────────────────────────┘
                │
                ▼
Layer 2: User Tier Limits
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│ Free Tier   │ │ Pro Tier    │ │ Enterprise  │
│ 100 req/min │ │ 1000 req/min│ │ 10000 req/m │
└─────────────┘ └─────────────┘ └─────────────┘
                │
                ▼
Layer 3: Per-Endpoint Limits
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│ GET /users  │ │ POST /users │ │ DELETE      │
│ 1000 r/min  │ │ 100 r/min   │ │ 10 r/min    │
└─────────────┘ └─────────────┘ └─────────────┘
```

---

## Distributed Systems

### Challenge: Synchronizing State

```
Problem: Race Conditions

Server 1: Reads count = 99
Server 2: Reads count = 99
Server 1: Increments to 100, allows request ✓
Server 2: Increments to 100, allows request ✓
Actual count: 101 (exceeded limit of 100!)
```

### Solution 1: Redis with Atomic Operations

```python
# Using Redis INCR (atomic operation)
def allow_request(user_id):
    key = f"rate_limit:{user_id}"
    count = redis.incr(key)
    
    if count == 1:
        # First request in window
        redis.expire(key, 60)  # 60 second window
    
    return count <= 100
```

### Solution 2: Redis Lua Script (Multiple Operations)

```lua
-- Atomic rate limit check with Lua
local key = KEYS[1]
local limit = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local current = redis.call('GET', key)

if current == false then
    redis.call('SET', key, 1)
    redis.call('EXPIRE', key, window)
    return 1
elseif tonumber(current) < limit then
    return redis.call('INCR', key)
else
    return 0  -- Rate limit exceeded
end
```

### Redis Data Structures for Rate Limiting

#### 1. String Counter (Fixed Window)
```
Key: "rate_limit:user:123:window:167000000"
Value: "45"
TTL: 60 seconds
```

#### 2. Sorted Set (Sliding Window Log)
```
Key: "rate_limit:user:123"
Members: Timestamps with scores
  - Score: 1670000001, Member: "req1"
  - Score: 1670000005, Member: "req2"
  - Score: 1670000010, Member: "req3"
```

#### 3. Hash (Token Bucket)
```
Key: "rate_limit:user:123"
Fields:
  - tokens: 8.5
  - last_refill: 1670000015
```

---

## Trade-offs and Comparisons

### Algorithm Comparison Table

| Algorithm | Memory | Accuracy | Burst Handling | Complexity | Best For |
|-----------|--------|----------|----------------|------------|----------|
| **Token Bucket** | Low | Good | Allows bursts | Low | APIs with bursty traffic |
| **Leaky Bucket** | Medium | Good | Smooths bursts | Medium | Steady processing needed |
| **Fixed Window** | Very Low | Poor | Boundary issues | Very Low | Simple requirements |
| **Sliding Log** | High | Excellent | Perfect | Medium | Critical accuracy |
| **Sliding Counter** | Low | Very Good | Good | Medium | **Recommended** |

### Performance Comparison

```
Requests per Second (Higher is better)
Token Bucket:       ████████████████░░  100k
Leaky Bucket:       ███████████░░░░░░░   75k
Fixed Window:       ██████████████████  110k
Sliding Log:        ███████░░░░░░░░░░░   50k
Sliding Counter:    ████████████████░░   95k

Memory Usage per User (Lower is better)
Token Bucket:       ████░░░░░░░░░░░░░░   16 bytes
Leaky Bucket:       ████████░░░░░░░░░░  varies (queue)
Fixed Window:       ███░░░░░░░░░░░░░░░   12 bytes
Sliding Log:        ██████████████████  high (timestamps)
Sliding Counter:    ████░░░░░░░░░░░░░░   20 bytes
```

### When to Use Each Algorithm

#### Use **Token Bucket** when:
- ✅ You want to allow short bursts
- ✅ Memory is a concern
- ✅ User experience is important (occasional bursts allowed)
- ❌ Don't use if downstream can't handle bursts

#### Use **Leaky Bucket** when:
- ✅ You need steady, predictable output
- ✅ Protecting downstream services
- ✅ Can tolerate request queuing
- ❌ Don't use if latency is critical

#### Use **Fixed Window** when:
- ✅ Simplicity is the priority
- ✅ Approximate limits are acceptable
- ✅ Very high throughput needed
- ❌ Don't use if precision matters

#### Use **Sliding Window Log** when:
- ✅ Accuracy is critical
- ✅ Traffic is moderate
- ✅ Compliance/SLA requirements
- ❌ Don't use for high-traffic systems

#### Use **Sliding Window Counter** when:
- ✅ **Recommended for most use cases**
- ✅ Good balance of accuracy and performance
- ✅ Need to prevent boundary bursts
- ✅ Memory efficiency important

---

## Production Considerations

### 1. Rate Limit Headers (RFC 6585)

```http
HTTP/1.1 200 OK
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 42
X-RateLimit-Reset: 1640995200

or

HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1640995260
Retry-After: 60
Content-Type: application/json

{
  "error": "Rate limit exceeded",
  "retry_after_seconds": 60
}
```

### 2. Monitoring and Alerting

```
Metrics to Track:
- Rate limit hit rate (%)
- Rejected requests per minute
- Per-user request patterns
- 429 response counts
- Redis latency (if distributed)

Alerts:
- High rejection rate (> 10%)
- Redis connection failures
- Unusual spike in 429 responses
```

### 3. Graceful Degradation

```python
def rate_limit_with_fallback(user_id):
    try:
        return redis_rate_limiter.allow(user_id)
    except RedisConnectionError:
        # Fallback: Allow request but log warning
        log.warning("Rate limiter unavailable, allowing request")
        return True
```

### 4. Testing Strategy

- **Load Testing**: Simulate high traffic
- **Boundary Testing**: Test window transitions
- **Distributed Testing**: Multiple servers simultaneously
- **Failure Testing**: Redis down, network issues
- **Race Condition Testing**: Concurrent requests

---

## Summary

Rate limiting is essential for:
- 🛡️ **Protection**: Against abuse and attacks
- ⚖️ **Fairness**: Equitable resource allocation
- 💰 **Cost Control**: Managing infrastructure expenses
- 📊 **SLAs**: Meeting service level agreements

Choose your algorithm based on:
- Accuracy requirements
- Traffic patterns
- Memory constraints
- Implementation complexity

**Recommended starting point**: Sliding Window Counter with Redis for distributed systems.

---

## Next Steps

Ready to implement? Head to **Session 1** to start building!


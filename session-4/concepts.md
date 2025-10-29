# Distributed Rate Limiting - Deep Dive

## The Challenge: Moving from Single to Multiple Servers

### Single Server (Sessions 1-3)

```
┌─────────────────────┐
│   API Server        │
│                     │
│  ┌──────────────┐   │
│  │ Rate Limiter │   │
│  │  (In-Memory) │   │
│  └──────────────┘   │
│         │           │
│         ▼           │
│  ┌──────────────┐   │
│  │   Handler    │   │
│  └──────────────┘   │
└─────────────────────┘

Everything in one process
State is local ✓
Simple and fast ✓
```

### Multiple Servers (The Problem)

```
        Load Balancer
             │
      ┌──────┼──────┐
      │      │      │
      ▼      ▼      ▼
   Server1 Server2 Server3
   
User makes 150 requests:
- 50 to Server1 → Each server sees 50 < 100 limit
- 50 to Server2 → All allowed ✓
- 50 to Server3 → Total: 150 requests! ❌

Expected: 100 request limit
Actual: Each server allows 100 independently
Result: 300 requests allowed!
```

### Distributed System Architecture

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

## Race Conditions in Distributed Systems

### The Classic Race Condition

```
Time  Server 1           Server 2           Redis
────────────────────────────────────────────────
T1    Read count=99                         99
T2                       Read count=99      99
T3    Increment: 100                        99
T4                       Increment: 100     99
T5    Write: 100                            100
T6                       Write: 100         100

Expected: 101 (reject one)
Actual: 100 (both allowed) ❌
```

### Why This Happens

1. **Non-Atomic Read-Modify-Write**
   ```python
   # ❌ Not atomic
   count = redis.get(key)         # Read
   count = count + 1              # Modify
   redis.set(key, count)          # Write
   
   # Another server can interleave here!
   ```

2. **Network Latency**
   ```
   Server1 --[5ms]--> Redis --[5ms]--> Server1 (10ms total)
   Server2 --[5ms]--> Redis --[5ms]--> Server2 (10ms total)
   
   Both read "old" value during this window
   ```

---

## Solution 1: Redis Atomic Operations

### INCR Command

Redis provides atomic increment:

```
INCR key

Atomically:
1. Reads current value
2. Increments by 1
3. Stores new value
4. Returns new value

All in ONE operation - cannot be interrupted!
```

### Example: Fixed Window with INCR

```python
def allow_request(user_id):
    key = f"rate_limit:{user_id}:{current_window}"
    
    # Atomic increment
    count = redis.incr(key)
    
    if count == 1:
        # First request in window - set expiration
        redis.expire(key, window_size)
    
    return count <= limit
```

### Why INCR Solves the Race Condition

```
Time  Server 1           Server 2           Redis
────────────────────────────────────────────────
T1    INCR (atomic)                         99
T2                                          100 (returned to S1)
T3                       INCR (atomic)      100
T4                                          101 (returned to S2)

Server1: Gets 100, allows ✓
Server2: Gets 101, rejects ✓
No race condition!
```

### Race Condition Sequence Diagrams

**Without Atomic Operations:**

```mermaid
sequenceDiagram
    participant S1 as Server 1
    participant S2 as Server 2
    participant R as Redis
    
    Note over S1,R: Both read at same time
    S1->>R: GET count
    R-->>S1: 99
    S2->>R: GET count
    R-->>S2: 99
    
    Note over S1,S2: Both increment locally
    S1->>S1: 99 + 1 = 100
    S2->>S2: 99 + 1 = 100
    
    Note over S1,R: Both write
    S1->>R: SET count 100
    S2->>R: SET count 100
    
    rect rgb(255, 200, 200)
        Note right of R: ❌ Lost update!<br/>Final: 100<br/>Expected: 101
    end
```

**With Atomic Operations:**

```mermaid
sequenceDiagram
    participant S1 as Server 1
    participant S2 as Server 2
    participant R as Redis
    
    Note over S1,R: Server 1 atomic increment
    S1->>R: INCR count
    Note over R: Atomic:<br/>read, increment, write<br/>99 → 100
    R-->>S1: 100 (new value)
    
    Note over S2,R: Server 2 atomic increment
    S2->>R: INCR count
    Note over R: Atomic:<br/>read, increment, write<br/>100 → 101
    R-->>S2: 101 (new value)
    
    rect rgb(200, 255, 200)
        Note right of R: ✅ Correct!<br/>Final: 101<br/>No race condition
    end
```

---

## Redis Data Structures for Rate Limiting

### 1. String (Counter)

**Use Case:** Fixed Window Counter

```
Key: "rate_limit:user123:window_1670000000"
Value: "45"
TTL: 60 seconds

Commands:
INCR rate_limit:user123:window_1670000000
EXPIRE rate_limit:user123:window_1670000000 60
```

**Pros:**
- Simple
- Fast
- Atomic with INCR

**Cons:**
- Fixed window only
- Boundary burst issue

### 2. Sorted Set (Z-SET)

**Use Case:** Sliding Window Log

```
Key: "rate_limit:user123"
Members: Request IDs with timestamp scores

ZADD rate_limit:user123 1670000001 "req1"
ZADD rate_limit:user123 1670000005 "req2"
ZADD rate_limit:user123 1670000010 "req3"

Count requests in last 60 seconds:
current_time = 1670000070
cutoff = current_time - 60 = 1670000010

ZREMRANGEBYSCORE rate_limit:user123 -inf 1670000010
ZCARD rate_limit:user123
```

**Commands:**
```
ZADD key score member        # Add request
ZREMRANGEBYSCORE key min max  # Remove old requests
ZCARD key                     # Count requests
ZRANGE key start stop         # Get requests
```

**Pros:**
- Perfect accuracy (Sliding Window Log)
- No boundary burst

**Cons:**
- High memory (stores all timestamps)
- Slower than string counter

### 3. Hash

**Use Case:** Token Bucket or complex state

```
Key: "rate_limit:user123"
Fields:
  tokens: 8.5
  last_refill: 1670000015
  capacity: 10
  refill_rate: 2

HSET rate_limit:user123 tokens 8.5
HSET rate_limit:user123 last_refill 1670000015
HGETALL rate_limit:user123
```

**Commands:**
```
HSET key field value      # Set field
HGET key field           # Get field
HGETALL key              # Get all fields
HINCRBY key field amount # Increment field
```

**Pros:**
- Can store complex state
- Atomic field operations

**Cons:**
- Multi-field updates not atomic
- Need Lua for atomic multi-step

---

## Solution 2: Lua Scripts for Atomic Multi-Step Operations

### Why Lua Scripts?

**Problem:** Multiple Redis commands are not atomic:

```python
# ❌ Not atomic
tokens = redis.get("tokens")
last_refill = redis.get("last_refill")
# ... calculate new tokens ...
redis.set("tokens", new_tokens)
redis.set("last_refill", current_time)

# Another server can execute between these!
```

**Solution:** Lua scripts execute atomically:

```lua
-- Entire script runs atomically
local tokens = redis.call('GET', KEYS[1])
local last_refill = redis.call('GET', KEYS[2])
-- ... calculations ...
redis.call('SET', KEYS[1], new_tokens)
redis.call('SET', KEYS[2], current_time)
return result
```

### Lua Script Example: Token Bucket

```lua
-- token_bucket.lua
local key = KEYS[1]
local capacity = tonumber(ARGV[1])
local refill_rate = tonumber(ARGV[2])
local current_time = tonumber(ARGV[3])

-- Get current state
local state = redis.call('HMGET', key, 'tokens', 'last_refill')
local tokens = tonumber(state[1]) or capacity
local last_refill = tonumber(state[2]) or current_time

-- Calculate refill
local elapsed = current_time - last_refill
local tokens_to_add = elapsed * refill_rate
tokens = math.min(capacity, tokens + tokens_to_add)

-- Check if request allowed
if tokens >= 1 then
    tokens = tokens - 1
    
    -- Update state
    redis.call('HMSET', key, 
               'tokens', tokens,
               'last_refill', current_time)
    
    return 1  -- Allowed
else
    return 0  -- Rejected
end
```

### Using Lua Scripts in Python

```python
import redis

r = redis.Redis()

# Load script
with open('token_bucket.lua', 'r') as f:
    script = f.read()

# Register script (returns SHA)
sha = r.script_load(script)

# Execute script
result = r.evalsha(
    sha,
    1,  # Number of keys
    "rate_limit:user123",  # KEYS[1]
    10,   # ARGV[1]: capacity
    2,    # ARGV[2]: refill_rate
    time.time()  # ARGV[3]: current_time
)

if result == 1:
    print("Allowed")
else:
    print("Rejected")
```

---

## Sliding Window Counter with Redis

### Challenge

Sliding Window Counter needs:
1. Previous window count
2. Current window count  
3. Window start time
4. Calculate weighted count

**Problem:** Multiple fields need atomic update!

### Solution: Hash + Lua Script

```lua
-- sliding_window_counter.lua
local key = KEYS[1]
local limit = tonumber(ARGV[1])
local window_size = tonumber(ARGV[2])
local current_time = tonumber(ARGV[3])

-- Get state
local state = redis.call('HMGET', key, 
                         'prev_count', 'curr_count', 'window_start')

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
    
    -- Set expiration (2x window to keep previous)
    redis.call('EXPIRE', key, window_size * 2)
    
    return 1  -- Allowed
else
    return 0  -- Rejected
end
```

---

## Performance Considerations

### Redis Latency

**In-Memory:** ~1-5 microseconds  
**Local Redis:** ~1-2 milliseconds  
**Remote Redis:** ~10-50 milliseconds (network)

```
Request flow with Redis:
User → Server → Redis → Server → User
        ↓       ↓      ↓
      0ms    1-2ms   1-2ms
      
Total added latency: 2-4ms (acceptable for most APIs)
```

### Optimization: Redis Pipeline

```python
# ❌ Multiple round-trips
redis.incr("key1")     # Round-trip 1
redis.incr("key2")     # Round-trip 2
redis.incr("key3")     # Round-trip 3

# ✅ Single round-trip
pipe = redis.pipeline()
pipe.incr("key1")
pipe.incr("key2")
pipe.incr("key3")
pipe.execute()  # One round-trip!
```

### Optimization: Connection Pooling

```python
# ❌ New connection each time
def rate_limit():
    r = redis.Redis()  # Expensive!
    return r.incr("key")

# ✅ Reuse connections
pool = redis.ConnectionPool(host='localhost', port=6379)
r = redis.Redis(connection_pool=pool)

def rate_limit():
    return r.incr("key")  # Reuses connection
```

---

## High Availability and Fault Tolerance

### Redis Cluster

```
┌──────────┐   ┌──────────┐   ┌──────────┐
│ Master 1 │   │ Master 2 │   │ Master 3 │
└────┬─────┘   └────┬─────┘   └────┬─────┘
     │              │              │
┌────┴─────┐   ┌────┴─────┐   ┌────┴─────┐
│ Replica  │   │ Replica  │   │ Replica  │
└──────────┘   └──────────┘   └──────────┘

Automatic failover ✓
High availability ✓
```

### Handling Redis Failures

**Strategy 1: Fail Open (Allow requests)**

```python
def allow_request(user_id):
    try:
        count = redis.incr(f"rate_limit:{user_id}")
        return count <= limit
    except RedisError:
        # Redis down - allow request (fail open)
        log.warning("Redis unavailable, allowing request")
        return True
```

**Strategy 2: Fail Closed (Reject requests)**

```python
def allow_request(user_id):
    try:
        count = redis.incr(f"rate_limit:{user_id}")
        return count <= limit
    except RedisError:
        # Redis down - reject request (fail closed)
        log.error("Redis unavailable, rejecting request")
        return False
```

**Strategy 3: Fallback to Local**

```python
local_limiter = TokenBucket(capacity=100, refill_rate=10)

def allow_request(user_id):
    try:
        count = redis.incr(f"rate_limit:{user_id}")
        return count <= limit
    except RedisError:
        # Fallback to local rate limiter
        log.warning("Redis unavailable, using local limiter")
        return local_limiter.allow_request()
```

---

## Architecture Patterns

### Pattern 1: Redis Per Data Center

```
Data Center 1          Data Center 2
┌───────────┐         ┌───────────┐
│  Redis 1  │         │  Redis 2  │
└─────┬─────┘         └─────┬─────┘
      │                     │
  ┌───┴───┐             ┌───┴───┐
  │Server │             │Server │
  └───────┘             └───────┘

Pros: Low latency within DC
Cons: Different limits per DC
```

### Pattern 2: Global Redis

```
        Global Redis Cluster
        ┌─────────────────┐
        │   Redis Leader  │
        └────────┬────────┘
                 │
      ┌──────────┼──────────┐
      │                     │
Data Center 1         Data Center 2
┌───────────┐         ┌───────────┐
│  Servers  │         │  Servers  │
└───────────┘         └───────────┘

Pros: Global rate limits
Cons: Higher latency for remote DCs
```

### Pattern 3: Hierarchical Limits

```
Global Limit: 100,000 req/sec (Redis)
    │
    ├─ DC1 Limit: 50,000 req/sec (Local Redis)
    │
    └─ DC2 Limit: 50,000 req/sec (Local Redis)

Per-user limits: Local in-memory
```

---

## Comparison: Local vs Distributed

### Memory

```
Local (In-Memory):
- 10,000 users × 24 bytes = 240 KB ✓

Distributed (Redis):
- Same data, but shared across servers
- Multiple servers can access
- Redis memory: ~240 KB (shared)
```

### Latency

```
Local:
- Function call: 1-10 microseconds ✓✓

Redis (local):
- Network + Redis: 1-2 milliseconds ✓

Redis (remote):
- Network latency: 10-50 milliseconds
```

### Accuracy

```
Local:
- Per-server limits
- User could get N × limit (N servers) ❌

Redis:
- Global limits
- Accurate across all servers ✓
```

### When to Use Each

**Use Local (In-Memory) when:**
- Single server
- Development environment
- Per-server limits acceptable
- Ultra-low latency required

**Use Redis when:**
- Multiple servers
- Need global limits
- Production environment
- Shared state required

---

## Key Takeaways

🎯 **Distributed Challenges**:
- Race conditions from concurrent access
- Need for atomic operations
- Network latency added

🎯 **Redis Solutions**:
- INCR for atomic counter
- Lua scripts for multi-step atomic operations
- TTL/EXPIRE for automatic cleanup

🎯 **Best Practices**:
- Use connection pooling
- Handle Redis failures gracefully
- Use Lua scripts for complex logic
- Monitor Redis performance

🎯 **Recommended Approach**:
- Sliding Window Counter with Lua script
- Redis cluster for high availability
- Fail open for better user experience
- Local fallback for resilience

---

## Next Steps

Ready to implement? Head to `exercise.md` to build distributed rate limiters!


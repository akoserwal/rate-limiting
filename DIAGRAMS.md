# Rate Limiter Visual Diagrams - Quick Reference

> 📍 **Note**: All diagrams have been integrated into their respective session's `concepts.md` files for better context. This document serves as a quick reference index.

## Where to Find Diagrams

### Session 1: Token Bucket
📁 Location: `session-1/concepts.md`
- Complete Flow Diagram
- State Diagram (Empty → Filling → Partial → Full)

### Session 2: Leaky Bucket & Fixed Window
📁 Location: `session-2/concepts.md`
- Leaky Bucket Flow Diagram
- Leaky Bucket Processing Sequence
- Fixed Window Flow Diagram
- Fixed Window Boundary Burst Timeline (Gantt chart)

### Session 3: Sliding Windows
📁 Location: `session-3/concepts.md`
- Sliding Window Log Flow Diagram
- Sliding Window Log Timeline
- Sliding Window Counter Flow Diagram
- Sliding Window Counter Weighted Calculation

### Session 4: Distributed Systems
📁 Location: `session-4/concepts.md`
- Distributed System Architecture
- Race Condition Sequence (Without Atomic Ops)
- Atomic Operations Solution Sequence

### Session 5: Production
📁 Location: `session-5/concepts.md`
- Multi-Tier Flow Diagram
- Multi-Tier Architecture
- Request Processing with Headers Sequence

---

## Quick Reference Diagrams

Below are high-level overview diagrams. For detailed algorithm-specific diagrams, see the session files above.

## Table of Contents
1. [Algorithm Decision Flow](#algorithm-decision-flow)
2. [Algorithm Comparison](#algorithm-comparison)
3. [Production Deployment](#production-deployment)
4. [Monitoring Dashboard](#monitoring-dashboard)

---

## Algorithm Decision Flow

```mermaid
graph TD
    A[New Rate Limiting Requirement] --> B{Need to allow<br/>bursts?}
    B -->|Yes| C{Can downstream<br/>handle bursts?}
    B -->|No| D{Need steady<br/>output rate?}
    
    C -->|Yes| E[Token Bucket]
    C -->|No| F[Leaky Bucket]
    
    D -->|Yes| F
    D -->|No| G{Need perfect<br/>accuracy?}
    
    G -->|Yes| H{High traffic<br/>volume?}
    G -->|No| I{Multiple<br/>servers?}
    
    H -->|Yes| J[Sliding Window Counter]
    H -->|No| K[Sliding Window Log]
    
    I -->|Yes| L{Simple is<br/>OK?}
    I -->|No| M[In-Memory Algorithm]
    
    L -->|Yes| N[Fixed Window<br/>with Redis]
    L -->|No| J
    
    style E fill:#90EE90
    style F fill:#87CEEB
    style J fill:#FFD700
    style K fill:#FFA500
    style N fill:#DDA0DD
    style M fill:#F0E68C
```

---

## Token Bucket Flow

```mermaid
flowchart TD
    Start([Request Arrives]) --> Init{First<br/>request?}
    Init -->|Yes| CreateBucket[Create bucket<br/>with full tokens]
    Init -->|No| Refill[Calculate elapsed time<br/>since last refill]
    
    CreateBucket --> CheckTokens
    Refill --> AddTokens[Add tokens:<br/>elapsed × refill_rate]
    AddTokens --> Cap[Cap at capacity:<br/>min tokens, capacity]
    Cap --> CheckTokens{Tokens >= 1?}
    
    CheckTokens -->|Yes| Consume[Consume 1 token<br/>tokens -= 1]
    CheckTokens -->|No| Reject[Reject Request<br/>HTTP 429]
    
    Consume --> UpdateTime[Update last_refill_time]
    UpdateTime --> Allow[Allow Request<br/>HTTP 200]
    
    Allow --> End([Return to client])
    Reject --> End
    
    style Allow fill:#90EE90
    style Reject fill:#FFB6C1
```

### Token Bucket State Diagram

```mermaid
stateDiagram-v2
    [*] --> Empty: Start
    Empty --> Filling: Time passes
    Filling --> Partial: Request consumes token
    Partial --> Full: Enough time passes
    Partial --> Empty: Requests consume all
    Full --> Partial: Request consumes token
    
    Empty --> Empty: Request rejected
    Partial --> Partial: Refill + Consume balanced
    Full --> Full: Request rejected (would overflow)
    
    note right of Empty
        tokens = 0
        All requests rejected
    end note
    
    note right of Full
        tokens = capacity
        Can handle burst
    end note
```

---

## Leaky Bucket Flow

```mermaid
flowchart TD
    Start([Request Arrives]) --> Leak[Calculate leakage<br/>elapsed × leak_rate]
    Leak --> RemoveLeaked[Remove processed requests<br/>from queue]
    RemoveLeaked --> CheckCapacity{Queue size <<br/>capacity?}
    
    CheckCapacity -->|Yes| AddToQueue[Add request to queue<br/>queue_size += 1]
    CheckCapacity -->|No| Reject[Reject Request<br/>Queue Full<br/>HTTP 429]
    
    AddToQueue --> UpdateTime[Update last_leak_time]
    UpdateTime --> Allow[Allow Request<br/>Queued for processing]
    
    Allow --> Background[Background: Process<br/>queue at leak_rate]
    Background --> End([Request processed])
    Reject --> End
    
    style Allow fill:#90EE90
    style Reject fill:#FFB6C1
    style Background fill:#87CEEB
```

### Leaky Bucket Processing

```mermaid
sequenceDiagram
    participant Client
    participant Bucket
    participant Processor
    participant Service
    
    Client->>Bucket: Request 1
    Bucket->>Bucket: Add to queue
    Bucket-->>Client: 202 Accepted (queued)
    
    Client->>Bucket: Request 2
    Bucket->>Bucket: Add to queue
    Bucket-->>Client: 202 Accepted (queued)
    
    Client->>Bucket: Request 3
    Bucket->>Bucket: Add to queue
    Bucket-->>Client: 202 Accepted (queued)
    
    Note over Processor: Process at fixed rate
    
    Processor->>Bucket: Get next request
    Bucket->>Processor: Request 1
    Processor->>Service: Process Request 1
    Service-->>Processor: Done
    
    Processor->>Bucket: Get next request
    Bucket->>Processor: Request 2
    Processor->>Service: Process Request 2
    Service-->>Processor: Done
```

---

## Fixed Window Flow

```mermaid
flowchart TD
    Start([Request Arrives]) --> GetTime[Get current time]
    GetTime --> CalcWindow[Calculate window ID:<br/>floor time / window_size]
    CalcWindow --> CheckWindow{Current window<br/>!= stored window?}
    
    CheckWindow -->|Yes| NewWindow[New window!<br/>Reset counter = 0<br/>Update window_start]
    CheckWindow -->|No| SameWindow[Same window<br/>Keep counter]
    
    NewWindow --> CheckLimit
    SameWindow --> CheckLimit{Counter < limit?}
    
    CheckLimit -->|Yes| Increment[Increment counter<br/>counter += 1]
    CheckLimit -->|No| Reject[Reject Request<br/>Limit exceeded<br/>HTTP 429]
    
    Increment --> Allow[Allow Request<br/>HTTP 200]
    
    Allow --> End([Return to client])
    Reject --> End
    
    style Allow fill:#90EE90
    style Reject fill:#FFB6C1
    style NewWindow fill:#FFD700
```

### Fixed Window Timeline

```mermaid
gantt
    title Fixed Window Counter (1 min windows, limit=10)
    dateFormat ss
    axisFormat %S
    
    section Window 1
    Request 1-10 (allowed) :active, w1r, 00, 10s
    Request 11-15 (rejected) :crit, 10, 20s
    
    section Window 2
    Counter Reset :milestone, m1, 60, 0s
    Request 1-10 (allowed) :active, w2r, 60, 10s
    Request 11-15 (rejected) :crit, 70, 20s
    
    section Boundary Burst
    10 req at T=59s :active, 59, 1s
    10 req at T=60s :active, 60, 1s
    20 requests in 1 second! :crit, 59, 2s
```

---

## Sliding Window Log Flow

```mermaid
flowchart TD
    Start([Request Arrives]) --> GetTime[Get current_time]
    GetTime --> CalcCutoff[Calculate cutoff:<br/>current_time - window_size]
    CalcCutoff --> CleanLog[Remove timestamps<br/>older than cutoff]
    CleanLog --> CountLog[Count remaining<br/>timestamps in log]
    CountLog --> CheckLimit{Count < limit?}
    
    CheckLimit -->|Yes| AddTimestamp[Add current_time<br/>to log]
    CheckLimit -->|No| Reject[Reject Request<br/>HTTP 429]
    
    AddTimestamp --> Allow[Allow Request<br/>HTTP 200]
    
    Allow --> End([Return to client])
    Reject --> End
    
    style Allow fill:#90EE90
    style Reject fill:#FFB6C1
    style CleanLog fill:#87CEEB
```

### Sliding Window Log Timeline

```mermaid
timeline
    title Sliding Window Log (60s window, limit=10)
    section T=0s
        Start: Empty log
    section T=10s
        5 requests : [10s, 10s, 10s, 10s, 10s]
    section T=30s
        3 more : [10s, 10s, 10s, 10s, 10s, 30s, 30s, 30s]
    section T=65s
        Cleanup : Remove T=10s (too old)
        Current : [30s, 30s, 30s] (3 requests)
    section T=70s
        Check : Window [10s-70s]
        Valid : [30s, 30s, 30s] (3 requests)
        Status : Can accept 7 more
```

---

## Sliding Window Counter Flow

```mermaid
flowchart TD
    Start([Request Arrives]) --> GetTime[Get current_time]
    GetTime --> CalcElapsed[Calculate elapsed:<br/>current_time - window_start]
    CalcElapsed --> CheckExpired{elapsed >=<br/>window_size?}
    
    CheckExpired -->|Yes| MoveWindow[Move to next window:<br/>prev_count = curr_count<br/>curr_count = 0<br/>window_start = current_time]
    CheckExpired -->|No| KeepWindow[Keep current window]
    
    MoveWindow --> CalcWeighted
    KeepWindow --> CalcWeighted[Calculate weighted count:<br/>overlap = window_size - elapsed / window_size<br/>weighted = prev_count × overlap + curr_count]
    
    CalcWeighted --> CheckLimit{weighted <<br/>limit?}
    
    CheckLimit -->|Yes| Increment[Increment:<br/>curr_count += 1]
    CheckLimit -->|No| Reject[Reject Request<br/>HTTP 429]
    
    Increment --> Allow[Allow Request<br/>HTTP 200]
    
    Allow --> End([Return to client])
    Reject --> End
    
    style Allow fill:#90EE90
    style Reject fill:#FFB6C1
    style CalcWeighted fill:#FFD700
```

### Sliding Window Counter Calculation

```mermaid
graph LR
    subgraph Previous Window
        P1[20 requests<br/>Complete window]
    end
    
    subgraph Current Window
        C1[10 requests<br/>30s elapsed]
    end
    
    subgraph Calculation
        O[Overlap: 50%<br/>30s/60s remaining]
        W[Weighted:<br/>20 × 0.5 + 10<br/>= 20 requests]
    end
    
    P1 --> O
    C1 --> O
    O --> W
    
    style W fill:#FFD700
```

---

## Distributed System Flow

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
    
    subgraph Servers
        S1[Server 1]
        S2[Server 2]
        S3[Server 3]
    end
    
    subgraph Redis Cluster
        R1[Redis Master]
        R2[Redis Replica]
    end
    
    C1 --> LB
    C2 --> LB
    C3 --> LB
    
    LB --> S1
    LB --> S2
    LB --> S3
    
    S1 -.->|INCR rate_limit:user123| R1
    S2 -.->|INCR rate_limit:user123| R1
    S3 -.->|INCR rate_limit:user123| R1
    
    R1 -.->|Replicate| R2
    
    style R1 fill:#FF6B6B
    style R2 fill:#FFB6C1
```

### Race Condition Without Atomic Operations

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
    
    Note over S1,R: ❌ Lost update!<br/>Should be 101
    
    rect rgb(255, 200, 200)
        Note right of R: Final count: 100<br/>Expected: 101<br/>Race condition!
    end
```

### Atomic Operations Solution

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
        Note right of R: ✓ Correct count: 101<br/>No race condition!
    end
```

---

## Multi-Tier Flow

```mermaid
flowchart TD
    Start([Request Arrives]) --> Extract[Extract:<br/>- User ID<br/>- User Tier<br/>- Endpoint<br/>- Method]
    
    Extract --> Tier1{Tier 1:<br/>Global Limit<br/>100k req/sec}
    
    Tier1 -->|Pass| Tier2{Tier 2:<br/>User Tier Limit<br/>Free: 100/hour<br/>Pro: 1000/hour}
    Tier1 -->|Fail| Reject1[429: Global limit exceeded]
    
    Tier2 -->|Pass| Tier3{Tier 3:<br/>Endpoint Limit<br/>GET: 1000/min<br/>POST: 100/min}
    Tier2 -->|Fail| Reject2[429: User limit exceeded]
    
    Tier3 -->|Pass| Allow[✓ Allow Request<br/>Add rate limit headers]
    Tier3 -->|Fail| Reject3[429: Endpoint limit exceeded]
    
    Allow --> Process[Process Request]
    Reject1 --> End([Return 429])
    Reject2 --> End
    Reject3 --> End
    Process --> End2([Return 200])
    
    style Allow fill:#90EE90
    style Reject1 fill:#FFB6C1
    style Reject2 fill:#FFB6C1
    style Reject3 fill:#FFB6C1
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
    
    G --> U1
    G --> U2
    G --> U3
    
    U1 --> E1
    U1 --> E2
    U1 --> E3
    
    U2 --> E1
    U2 --> E2
    U2 --> E3
    
    U3 --> E1
    U3 --> E2
    U3 --> E3
    
    style G fill:#FF6B6B
    style U1 fill:#87CEEB
    style U2 fill:#90EE90
    style U3 fill:#FFD700
```

---

## Request Processing Flow with Headers

```mermaid
sequenceDiagram
    participant C as Client
    participant M as Middleware
    participant L as Rate Limiter
    participant R as Redis
    participant H as Handler
    
    C->>M: GET /api/users
    M->>L: Check rate limit
    L->>R: EVALSHA (Lua script)
    R-->>L: allowed=true, remaining=42
    L-->>M: RateLimitResult
    
    alt Request Allowed
        M->>M: Add headers:<br/>X-RateLimit-Limit: 100<br/>X-RateLimit-Remaining: 42<br/>X-RateLimit-Reset: 1640995200
        M->>H: Process request
        H-->>M: Response data
        M-->>C: 200 OK + headers + data
    else Request Rejected
        M->>M: Add headers:<br/>X-RateLimit-Limit: 100<br/>X-RateLimit-Remaining: 0<br/>X-RateLimit-Reset: 1640995260<br/>Retry-After: 60
        M-->>C: 429 Too Many Requests + headers
    end
```

---

## Error Handling Flow

```mermaid
flowchart TD
    Start([Request]) --> Try[Try Redis Rate Limit]
    
    Try --> Check{Redis<br/>Available?}
    
    Check -->|Yes| Success[Rate limit checked<br/>Reset failure count]
    Check -->|No| Error[Connection Error]
    
    Error --> CountFail[Increment failure count]
    CountFail --> CheckCount{Failures ><br/>threshold?}
    
    CheckCount -->|No| FailOpen[Fail Open:<br/>Allow request<br/>with warning]
    CheckCount -->|Yes| UseFallback[Use Local Fallback:<br/>In-memory limiter]
    
    Success --> Normal{Rate limit<br/>OK?}
    Normal -->|Yes| Allow200[200 OK]
    Normal -->|No| Reject429[429 Too Many]
    
    UseFallback --> LocalCheck{Local limit<br/>OK?}
    LocalCheck -->|Yes| Allow200
    LocalCheck -->|No| Reject429
    
    FailOpen --> Allow200
    
    Allow200 --> End([Response])
    Reject429 --> End
    
    style Allow200 fill:#90EE90
    style Reject429 fill:#FFB6C1
    style UseFallback fill:#FFD700
    style FailOpen fill:#FFA500
```

---

## Comparison Matrix Visualization

```mermaid
graph TD
    subgraph Accuracy
        A1[Fixed Window: 50%]
        A2[Token Bucket: 80%]
        A3[Leaky Bucket: 85%]
        A4[Sliding Counter: 95%]
        A5[Sliding Log: 100%]
    end
    
    subgraph Memory
        M1[Fixed: 16B]
        M2[Token: 24B]
        M3[Sliding Counter: 20B]
        M4[Leaky: 24B + queue]
        M5[Sliding Log: 8B × requests]
    end
    
    subgraph Speed
        S1[All: O1 except Log]
        S2[Sliding Log: On]
    end
    
    style A5 fill:#90EE90
    style A4 fill:#FFD700
    style M1 fill:#90EE90
    style M3 fill:#FFD700
    style S1 fill:#90EE90
```

---

## Production Deployment Flow

```mermaid
flowchart TD
    Start([Development]) --> Test[Unit Tests]
    Test --> Integration[Integration Tests<br/>with Redis]
    Integration --> Load[Load Testing<br/>Expected Traffic]
    
    Load --> Pass{Tests<br/>Pass?}
    Pass -->|No| Fix[Fix Issues]
    Fix --> Test
    
    Pass -->|Yes| Setup[Setup Redis Cluster:<br/>- HA Configuration<br/>- Persistence<br/>- Monitoring]
    
    Setup --> Deploy1[Deploy to Canary<br/>5% traffic]
    Deploy1 --> Monitor1{Monitor Metrics:<br/>- Error rate<br/>- Latency<br/>- Redis health}
    
    Monitor1 -->|Issues| Rollback1[Rollback]
    Monitor1 -->|Good| Deploy2[Deploy to 25%]
    
    Deploy2 --> Monitor2{Monitor}
    Monitor2 -->|Issues| Rollback2[Rollback]
    Monitor2 -->|Good| Deploy3[Deploy to 100%]
    
    Deploy3 --> Monitor3[Continuous Monitoring]
    
    Rollback1 --> Fix
    Rollback2 --> Fix
    
    Monitor3 --> Alert{Alerts<br/>Triggered?}
    Alert -->|Yes| Investigate[Investigate & Fix]
    Alert -->|No| Monitor3
    
    style Deploy3 fill:#90EE90
    style Monitor3 fill:#87CEEB
```

---

## Algorithm Comparison Visualization

```mermaid
graph TB
    subgraph Memory Usage Per User
        M1[Fixed Window<br/>16 bytes]
        M2[Token Bucket<br/>24 bytes]
        M3[Sliding Counter<br/>20 bytes]
        M4[Leaky Bucket<br/>24 + queue]
        M5[Sliding Log<br/>8 × requests]
    end
    
    subgraph Accuracy Score
        A1[Fixed: 50%<br/>❌ Boundary bursts]
        A2[Token: 80%<br/>✓ Allows bursts]
        A3[Leaky: 85%<br/>✓ Smooth output]
        A4[Sliding Counter: 95%<br/>✓ Good balance]
        A5[Sliding Log: 100%<br/>✓ Perfect]
    end
    
    subgraph Best Use Case
        U1[Fixed<br/>Simple quotas]
        U2[Token<br/>Bursty APIs]
        U3[Leaky<br/>Steady processing]
        U4[Sliding Counter<br/>Production APIs ⭐]
        U5[Sliding Log<br/>Critical accuracy]
    end
    
    M1 -.-> A1 -.-> U1
    M2 -.-> A2 -.-> U2
    M3 -.-> A4 -.-> U4
    M4 -.-> A3 -.-> U3
    M5 -.-> A5 -.-> U5
    
    style M1 fill:#90EE90
    style M3 fill:#FFD700
    style A5 fill:#90EE90
    style A4 fill:#FFD700
    style U4 fill:#FFD700
```

---

## Request Processing with Multi-Tier

```mermaid
sequenceDiagram
    participant C as Client
    participant API as API Gateway
    participant G as Global Limiter
    participant U as User Limiter
    participant E as Endpoint Limiter
    participant H as Handler
    participant DB as Database
    
    C->>API: POST /api/users
    API->>G: Check global limit
    
    alt Global Limit Exceeded
        G-->>API: ❌ Rejected
        API-->>C: 429 Global limit exceeded
    else Global OK
        G-->>API: ✓ Pass
        API->>U: Check user tier limit
        
        alt User Limit Exceeded
            U-->>API: ❌ Rejected
            API-->>C: 429 User limit exceeded
        else User OK
            U-->>API: ✓ Pass
            API->>E: Check endpoint limit
            
            alt Endpoint Limit Exceeded
                E-->>API: ❌ Rejected
                API-->>C: 429 Endpoint limit exceeded
            else Endpoint OK
                E-->>API: ✓ Pass
                API->>H: Process request
                H->>DB: Create user
                DB-->>H: Success
                H-->>API: User created
                API-->>C: 200 OK + Rate limit headers
            end
        end
    end
```

---

## Monitoring Dashboard View

```mermaid
graph TB
    subgraph Metrics Collection
        M1[Total Requests]
        M2[Allowed Requests]
        M3[Rejected Requests]
        M4[Rejection by Tier]
        M5[Latency P50/P95/P99]
    end
    
    subgraph Alerts
        A1{Rejection Rate<br/>> 10%?}
        A2{Latency P95<br/>> 50ms?}
        A3{Redis Down?}
    end
    
    subgraph Actions
        Act1[Alert On-Call]
        Act2[Scale Redis]
        Act3[Switch to Fallback]
    end
    
    M1 & M2 & M3 --> M4
    M3 --> A1
    M5 --> A2
    M1 --> A3
    
    A1 -->|Yes| Act1
    A2 -->|Yes| Act2
    A3 -->|Yes| Act3
    
    style A1 fill:#FFB6C1
    style A2 fill:#FFB6C1
    style A3 fill:#FF6B6B
```

---

## Time Complexity Comparison

```mermaid
graph LR
    subgraph Algorithm Time Complexity
        T1[Token Bucket<br/>O1]
        T2[Leaky Bucket<br/>O1]
        T3[Fixed Window<br/>O1]
        T4[Sliding Counter<br/>O1]
        T5[Sliding Log<br/>On where n = requests]
    end
    
    subgraph Operations
        O1[Refill + Check]
        O2[Leak + Check]
        O3[Increment + Check]
        O4[Calculate + Check]
        O5[Filter + Count]
    end
    
    T1 -.->|Fast| O1
    T2 -.->|Fast| O2
    T3 -.->|Fastest| O3
    T4 -.->|Fast| O4
    T5 -.->|Slower| O5
    
    style T3 fill:#90EE90
    style T5 fill:#FFB6C1
```

---

## Algorithm Selection Decision Tree

```mermaid
graph TD
    Start([Choose Rate Limiter]) --> Q1{Multiple<br/>servers?}
    
    Q1 -->|No| Single[Use In-Memory]
    Q1 -->|Yes| Q2{Need perfect<br/>accuracy?}
    
    Q2 -->|Yes| Q3{High traffic<br/>> 10k req/min?}
    Q2 -->|No| Q4{Allow<br/>bursts?}
    
    Q3 -->|Yes| Rec1[❌ Not Sliding Log<br/>Too much memory]
    Q3 -->|No| Rec2[✓ Sliding Log with Redis<br/>Perfect accuracy]
    
    Q4 -->|Yes| Q5{Can downstream<br/>handle bursts?}
    Q4 -->|No| Q6{Need steady<br/>output?}
    
    Q5 -->|Yes| Rec3[✓ Token Bucket with Redis<br/>Good for APIs]
    Q5 -->|No| Rec4[✓ Leaky Bucket with Redis<br/>Protect downstream]
    
    Q6 -->|Yes| Rec4
    Q6 -->|No| Rec5[✓ Sliding Counter with Redis<br/>⭐ Best for most cases]
    
    Rec1 --> Rec5
    
    Single --> LocalQ{Choose algorithm}
    LocalQ --> Rec3 & Rec4 & Rec5
    
    style Rec5 fill:#FFD700
    style Rec2 fill:#90EE90
    style Rec3 fill:#87CEEB
    style Rec4 fill:#DDA0DD
    style Rec1 fill:#FFB6C1
```

---

These diagrams can be viewed in any Mermaid-compatible Markdown viewer (GitHub, GitLab, VS Code with plugins, etc.)

## How to View These Diagrams

### Online Viewers
- **GitHub/GitLab**: Automatically renders Mermaid diagrams
- **Mermaid Live Editor**: https://mermaid.live/
- **VS Code**: Install "Markdown Preview Mermaid Support" extension

### Command Line
```bash
# Install mermaid CLI
npm install -g @mermaid-js/mermaid-cli

# Generate images
mmdc -i DIAGRAMS.md -o diagrams.pdf
```

### In Your Application
```html
<!-- Include Mermaid.js -->
<script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
<script>mermaid.initialize({startOnLoad:true});</script>
```


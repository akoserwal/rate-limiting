# Session 4: Distributed Rate Limiting with Redis

**Duration**: 1 hour  
**Difficulty**: Advanced

## 🎯 Learning Objectives

By the end of this session, you will:
- ✅ Understand challenges of distributed rate limiting
- ✅ Learn how to use Redis for shared state
- ✅ Implement distributed rate limiters using Redis
- ✅ Use Lua scripts for atomic operations
- ✅ Handle race conditions and synchronization issues

## 📚 Session Structure

### Part 1: Theory (15 minutes)
- Why distributed rate limiting is needed
- Challenges: race conditions, consistency, latency
- Redis as a solution
- Atomic operations and Lua scripts

### Part 2: Implementation (35 minutes)
- Set up Redis connection
- Implement distributed Fixed Window with Redis
- Implement distributed Sliding Window Counter with Redis
- Use Lua scripts for atomic multi-step operations

### Part 3: Testing & Deployment (10 minutes)
- Test with multiple processes
- Measure Redis latency impact
- Production considerations

## 📖 Materials

1. **concepts.md** - Distributed systems and Redis deep dive
2. **exercise.md** - Step-by-step implementation
3. **solution/** - Production-ready implementations
4. **tests/** - Multi-process test suite
5. **lua-scripts/** - Redis Lua scripts

## 🚀 Getting Started

### Prerequisites

Install Redis and Python client:

```bash
# macOS
brew install redis
brew services start redis

# Python client
pip install redis
```

Then:
1. Read `concepts.md` for distributed systems theory
2. Follow `exercise.md` for implementations
3. Test with multiple processes

## 💡 Key Concepts

### The Problem
```
Server 1: reads count=99
Server 2: reads count=99
Server 1: writes count=100 ✓ allows
Server 2: writes count=100 ✓ allows
Actual: 101 requests! ❌
```

### The Solution
```
Redis with atomic operations:
- INCR (atomic increment)
- Lua scripts (multi-step atomic)
- Shared state across all servers ✓
```

## 🔍 Redis Data Structures

```
String: Simple counter
Sorted Set: Timestamp log
Hash: Token bucket state
```

## 🎓 Prerequisites

- Completed Sessions 1-3
- Basic understanding of Redis
- Comfortable with concurrency concepts
- Redis installed locally

## ✅ Success Criteria

You'll know you've mastered this session when you can:
- Explain race conditions in distributed systems
- Use Redis INCR and EXPIRE commands
- Write Lua scripts for Redis
- Deploy rate limiters across multiple servers
- Handle Redis connection failures gracefully

## 🔗 Resources

- Previous Session: `../session-3/`
- Redis Documentation: https://redis.io/docs/
- Main Design Document: `../DESIGN.md`
- Next Session: `../session-5/`

---

**Ready?** Open `concepts.md` to begin!


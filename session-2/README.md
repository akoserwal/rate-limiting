# Session 2: Leaky Bucket and Fixed Window Algorithms

**Duration**: 1 hour  
**Difficulty**: Beginner to Intermediate

## 🎯 Learning Objectives

By the end of this session, you will:
- ✅ Understand the Leaky Bucket algorithm and how it differs from Token Bucket
- ✅ Learn the Fixed Window Counter algorithm
- ✅ Recognize the boundary burst problem in Fixed Window
- ✅ Implement both algorithms from scratch
- ✅ Compare the trade-offs between different rate limiting strategies

## 📚 Session Structure

### Part 1: Theory (20 minutes)
- Leaky Bucket algorithm deep dive
- Fixed Window Counter explained
- Comparing Token Bucket vs Leaky Bucket vs Fixed Window

### Part 2: Implementation (30 minutes)
- Implement Leaky Bucket rate limiter
- Implement Fixed Window Counter
- Handle edge cases for both

### Part 3: Testing & Comparison (10 minutes)
- Test both implementations
- Observe different behaviors
- Understand when to use each

## 📖 Materials

1. **concepts.md** - Detailed explanation of both algorithms
2. **exercise.md** - Step-by-step coding tasks
3. **solution/** - Reference implementations
4. **tests/** - Test cases to validate your code

## 🚀 Getting Started

1. Review Session 1 concepts (Token Bucket)
2. Read `concepts.md` for this session
3. Follow the instructions in `exercise.md`
4. Implement both algorithms
5. Run tests and compare behaviors

## 💡 Key Concepts

### Leaky Bucket
- **Queue-based**: Requests are queued and processed at fixed rate
- **Smoothing**: Provides predictable, steady output
- **Protection**: Better for protecting downstream services

### Fixed Window Counter
- **Simplest**: Just count requests in time windows
- **Efficient**: Very low memory and fast
- **Boundary Issue**: Can have bursts at window edges

## 🔍 Key Differences

```
Token Bucket:  Allows bursts ⚡
Leaky Bucket:  Smooths bursts 〰️
Fixed Window:  Simple counting 📊
```

## 🎓 Prerequisites

- Completed Session 1 (Token Bucket)
- Understanding of queues (for Leaky Bucket)
- Basic time/date handling

## ✅ Success Criteria

You'll know you've mastered this session when you can:
- Explain why Leaky Bucket is better for steady rate
- Demonstrate the boundary burst problem in Fixed Window
- Implement both algorithms correctly
- Choose between the three algorithms based on requirements

## 🔗 Resources

- Previous Session: `../session-1/`
- Main Design Document: `../DESIGN.md`
- Next Session: `../session-3/`

---

**Ready?** Open `concepts.md` to begin!


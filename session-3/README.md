# Session 3: Sliding Window Log and Sliding Window Counter

**Duration**: 1 hour  
**Difficulty**: Intermediate

## 🎯 Learning Objectives

By the end of this session, you will:
- ✅ Understand how Sliding Window Log provides precise rate limiting
- ✅ Learn how Sliding Window Counter combines accuracy with efficiency
- ✅ Implement both sliding window algorithms
- ✅ Solve the boundary burst problem
- ✅ Choose the right algorithm for your use case

## 📚 Session Structure

### Part 1: Theory (20 minutes)
- Sliding Window Log deep dive
- Sliding Window Counter explained
- Mathematical model and weighted counting
- Comparison with previous algorithms

### Part 2: Implementation (30 minutes)
- Implement Sliding Window Log
- Implement Sliding Window Counter
- Optimize for performance

### Part 3: Testing & Analysis (10 minutes)
- Test both implementations
- Analyze memory and performance trade-offs
- Compare accuracy across all algorithms

## 📖 Materials

1. **concepts.md** - Detailed explanation of sliding window algorithms
2. **exercise.md** - Step-by-step implementation guide
3. **solution/** - Reference implementations
4. **tests/** - Comprehensive test suite

## 🚀 Getting Started

1. Review Fixed Window boundary burst problem from Session 2
2. Read `concepts.md` to understand sliding windows
3. Follow `exercise.md` for implementation
4. Test and compare with previous algorithms

## 💡 Key Concepts

### Sliding Window Log
- **Precise**: No boundary burst issues
- **Memory Intensive**: Stores all request timestamps
- **Perfect Accuracy**: Exact request counting

### Sliding Window Counter
- **Balanced**: Good accuracy with low memory
- **Weighted**: Uses overlap calculation
- **Recommended**: Best for most production use cases

## 🔍 Problem They Solve

```
Fixed Window Problem:
Window 1: [●●●●●●●●●●] at T=59s (10 requests)
Window 2: [●●●●●●●●●●] at T=60s (10 requests)
Result: 20 requests in 1 second! ❌

Sliding Window Solution:
Always counts requests in last 60 seconds
No boundary issues ✓
```

## 🎓 Prerequisites

- Completed Sessions 1 and 2
- Understanding of time windows
- Basic list/array operations
- Comfortable with floating-point arithmetic

## ✅ Success Criteria

You'll know you've mastered this session when you can:
- Explain why sliding windows prevent boundary bursts
- Implement the weighted counting formula correctly
- Describe the memory trade-offs between algorithms
- Recommend Sliding Window Counter for production use

## 🔗 Resources

- Previous Session: `../session-2/`
- Main Design Document: `../DESIGN.md`
- Next Session: `../session-4/`

---

**Ready?** Open `concepts.md` to begin!


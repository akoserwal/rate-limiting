# Session 1: Introduction and Token Bucket Algorithm

**Duration**: 1 hour  
**Difficulty**: Beginner

## 🎯 Learning Objectives

By the end of this session, you will:
- ✅ Understand what rate limiting is and why it's important
- ✅ Learn how the Token Bucket algorithm works
- ✅ Implement a working token bucket rate limiter from scratch
- ✅ Test your implementation with various scenarios

## 📚 Session Structure

### Part 1: Theory (15 minutes)
- What is rate limiting?
- Real-world use cases
- Token Bucket algorithm deep dive

### Part 2: Implementation (30 minutes)
- Code a token bucket rate limiter
- Handle edge cases
- Add refill mechanism

### Part 3: Testing & Experimentation (15 minutes)
- Test with provided test cases
- Experiment with different parameters
- Observe burst behavior

## 📖 Materials

1. **concepts.md** - Detailed explanation of Token Bucket algorithm
2. **exercise.md** - Step-by-step coding tasks
3. **solution/** - Reference implementation (try not to peek early!)
4. **tests/** - Test cases to validate your code

### 📊 Visual Aids

For visual learners, check out these diagrams in `../DIAGRAMS.md`:
- **Token Bucket Flow** - Complete request processing flow
- **Token Bucket State Diagram** - State transitions
- **Algorithm Decision Flow** - When to use Token Bucket

Or view them directly in the [DESIGN.md](../DESIGN.md#token-bucket-algorithm) section.

## 🚀 Getting Started

1. Read `concepts.md` first
2. Follow the instructions in `exercise.md`
3. Implement your solution
4. Run the tests
5. Compare with the reference solution

## 💡 Key Concepts

- **Tokens**: Permission to make a request
- **Bucket Capacity**: Maximum number of tokens
- **Refill Rate**: Speed at which tokens are added
- **Burst**: Short spike in traffic that can be handled

## 🎓 Prerequisites

- Basic programming knowledge (Python recommended)
- Understanding of time-based logic
- Basic data structures (variables, conditionals)

## ✅ Success Criteria

You'll know you've mastered this session when you can:
- Explain how token bucket prevents overwhelming a service
- Implement the refill mechanism correctly
- Handle concurrent refills properly
- Answer: "Why does token bucket allow bursts?"

## 🔗 Resources

- Main Design Document: `../DESIGN.md`
- Next Session: `../session-2/`

---

**Ready?** Open `concepts.md` to begin!


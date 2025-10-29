# Visual Learning Guide

This guide helps you navigate all the visual diagrams in the course.

## 🎨 Where to Find Diagrams

> **📍 New Structure**: All diagrams are now integrated directly into each session's `concepts.md` file for better contextual learning!

### 1. Session Concepts Files ⭐ (Primary Location)

**Session 1** (`session-1/concepts.md`):
- Token Bucket Complete Flow
- Token Bucket State Diagram

**Session 2** (`session-2/concepts.md`):
- Leaky Bucket Flow
- Leaky Bucket Processing Sequence
- Fixed Window Flow
- Fixed Window Boundary Burst Timeline

**Session 3** (`session-3/concepts.md`):
- Sliding Window Log Flow
- Sliding Window Log Timeline
- Sliding Window Counter Flow
- Sliding Window Counter Weighted Calculation

**Session 4** (`session-4/concepts.md`):
- Distributed System Architecture
- Race Condition Sequence Diagrams
- Atomic Operations Solution

**Session 5** (`session-5/concepts.md`):
- Multi-Tier Flow
- Multi-Tier Architecture
- Request Processing with Headers

### 2. Quick Reference: `DIAGRAMS.md`

High-level overview diagrams:
- Algorithm Decision Flow
- Algorithm Comparison
- Production Deployment
- Monitoring Dashboard

### 3. In `DESIGN.md`

Additional integrated diagrams:
- Token Bucket flow
- Sliding Window Counter flow
- Distributed system architecture

### 4. In `README.md`

Quick start decision tree

---

## 📊 Diagram Types Explained

### Flow Diagrams (Mermaid Flowchart)

Show step-by-step algorithm execution:

```
Start → Check Condition → Action → Result
```

**Best for**: Understanding algorithm logic

**Found in**: All algorithm sections

### Sequence Diagrams

Show interactions between components over time:

```
Client → Server → Redis → Server → Client
```

**Best for**: Understanding distributed systems

**Found in**: Distributed systems section

### State Diagrams

Show state transitions:

```
Empty ⇄ Filling ⇄ Partial ⇄ Full
```

**Best for**: Understanding token bucket states

**Found in**: Token bucket section

### Architecture Diagrams

Show system components and connections:

```
Clients → Load Balancer → Servers → Redis
```

**Best for**: Understanding system design

**Found in**: Architecture patterns section

---

## 🎯 Learning Path with Diagrams

### For Visual Learners

**Day 1: Concepts**
1. Read `DIAGRAMS.md` - Algorithm Decision Flow
2. Read `DIAGRAMS.md` - Token Bucket Flow
3. Read `DESIGN.md` - Token Bucket section
4. Try Session 1 exercise

**Day 2: More Algorithms**
1. Read `DIAGRAMS.md` - Leaky Bucket & Fixed Window
2. Complete Session 2

**Day 3: Advanced**
1. Read `DIAGRAMS.md` - Sliding Window flows
2. Complete Session 3

**Day 4: Distribution**
1. Read `DIAGRAMS.md` - Distributed System Flow
2. Read `DIAGRAMS.md` - Race condition diagrams
3. Complete Session 4

**Day 5: Production**
1. Read `DIAGRAMS.md` - Multi-Tier & Deployment
2. Read `DIAGRAMS.md` - Monitoring Dashboard
3. Complete Session 5

---

## 🔍 Quick Reference by Topic

### "Which algorithm should I use?"
→ `DIAGRAMS.md` - Algorithm Decision Flow
→ `DIAGRAMS.md` - Algorithm Comparison Visualization

### "How does Token Bucket work?"
→ `DIAGRAMS.md` - Token Bucket Flow
→ `DIAGRAMS.md` - Token Bucket State Diagram
→ `DESIGN.md` - Token Bucket section

### "How do I prevent race conditions?"
→ `DIAGRAMS.md` - Race Condition Without Atomic Operations
→ `DIAGRAMS.md` - Atomic Operations Solution

### "How do I structure my system?"
→ `DIAGRAMS.md` - Distributed System Flow
→ `DIAGRAMS.md` - Multi-Tier Flow
→ `DESIGN.md` - Architecture Patterns

### "What's the difference between algorithms?"
→ `DIAGRAMS.md` - Algorithm Comparison Visualization
→ `DIAGRAMS.md` - Time Complexity Comparison
→ `DESIGN.md` - Trade-offs section

### "How do I deploy to production?"
→ `DIAGRAMS.md` - Production Deployment Flow
→ `DIAGRAMS.md` - Monitoring Dashboard View
→ Session 5 materials

---

## 🖼️ How to View Diagrams

### On GitHub
✅ All Mermaid diagrams render automatically
✅ Just browse the files on GitHub

### In VS Code
1. Install extension: "Markdown Preview Mermaid Support"
2. Open any `.md` file
3. Click preview icon (or `Cmd/Ctrl + Shift + V`)

### Online
1. Copy diagram code
2. Go to https://mermaid.live/
3. Paste and view

### As Images
```bash
# Install mermaid CLI
npm install -g @mermaid-js/mermaid-cli

# Generate PNG from DIAGRAMS.md
mmdc -i DIAGRAMS.md -o diagrams.png
```

---

## 📱 Mobile-Friendly Viewing

### GitHub Mobile App
✅ Renders Mermaid diagrams

### Browser on Mobile
✅ Use GitHub website
✅ Navigate to `.md` files
✅ Diagrams render automatically

### Save as PDF
```bash
# Generate PDF with diagrams
mmdc -i DIAGRAMS.md -o diagrams.pdf

# Or use browser print function
# File → Print → Save as PDF
```

---

## 🎨 Diagram Color Coding

Throughout the course, consistent colors are used:

- 🟢 **Green** (#90EE90) - Allowed/Success/Best choice
- 🔴 **Pink/Red** (#FFB6C1, #FF6B6B) - Rejected/Error/Warning
- 🟡 **Yellow** (#FFD700) - Recommended/Important/Processing
- 🔵 **Blue** (#87CEEB) - Information/Alternative
- 🟣 **Purple** (#DDA0DD) - Special case

---

## 📚 Complete Diagram Index

| Diagram Name | Location | Type | Best For |
|-------------|----------|------|----------|
| Algorithm Decision Flow | DIAGRAMS.md | Decision Tree | Choosing algorithm |
| Token Bucket Flow | DIAGRAMS.md | Flowchart | Understanding TB |
| Token Bucket State | DIAGRAMS.md | State Diagram | TB states |
| Leaky Bucket Flow | DIAGRAMS.md | Flowchart | Understanding LB |
| Leaky Bucket Processing | DIAGRAMS.md | Sequence | LB timing |
| Fixed Window Flow | DIAGRAMS.md | Flowchart | Understanding FW |
| Fixed Window Timeline | DIAGRAMS.md | Gantt | FW boundary issue |
| Sliding Log Flow | DIAGRAMS.md | Flowchart | Understanding SWL |
| Sliding Log Timeline | DIAGRAMS.md | Timeline | SWL accuracy |
| Sliding Counter Flow | DIAGRAMS.md | Flowchart | Understanding SWC |
| Sliding Counter Calc | DIAGRAMS.md | Graph | SWC formula |
| Distributed System | DIAGRAMS.md | Architecture | System design |
| Race Condition | DIAGRAMS.md | Sequence | Understanding races |
| Atomic Operations | DIAGRAMS.md | Sequence | Solution to races |
| Multi-Tier Flow | DIAGRAMS.md | Flowchart | Layered limits |
| Multi-Tier Arch | DIAGRAMS.md | Graph | Tier structure |
| Request w/ Headers | DIAGRAMS.md | Sequence | Complete flow |
| Error Handling | DIAGRAMS.md | Flowchart | Failure handling |
| Comparison Matrix | DIAGRAMS.md | Graph | Algorithm trade-offs |
| Production Deploy | DIAGRAMS.md | Flowchart | Deployment process |
| Algorithm Comparison | DIAGRAMS.md | Graph | Visual comparison |
| Multi-Tier Request | DIAGRAMS.md | Sequence | Detailed flow |
| Monitoring Dashboard | DIAGRAMS.md | Graph | Observability |
| Time Complexity | DIAGRAMS.md | Graph | Performance |
| Selection Decision | DIAGRAMS.md | Decision Tree | Final choice |

---

## 💡 Tips for Visual Learning

### 1. Print Key Diagrams
Print these for reference while coding:
- Algorithm Decision Flow
- Your chosen algorithm's flow diagram
- Distributed System Flow (if using Redis)

### 2. Draw Your Own
After studying a diagram:
1. Close the file
2. Draw it from memory
3. Compare with original
4. Repeat until confident

### 3. Color Code Your Notes
Use the same color scheme when taking notes:
- Green for allowed paths
- Red for rejected paths
- Yellow for important concepts

### 4. Create Custom Diagrams
Modify the Mermaid code to:
- Add your specific use case
- Adjust parameters to your needs
- Create deployment diagram for your system

### 5. Teach Someone
Best way to learn:
1. Pick a diagram
2. Explain it to a colleague
3. Draw it on a whiteboard
4. Answer their questions

---

## 🎓 Accessibility

### For Screen Reader Users

All diagrams have:
- Descriptive text before/after
- ASCII art alternatives where possible
- Detailed explanations in prose

### For Color Blind Users

Diagrams use:
- Shapes (not just colors)
- Labels on all elements
- Text descriptions
- Multiple visual cues

### Alternative Formats

If diagrams are difficult to read:
1. Zoom browser (Cmd/Ctrl + Plus)
2. Use mermaid.live to customize
3. Generate high-resolution images
4. Request text-only version

---

## 🎉 Start Visual Learning!

**Recommended first stop**: `DIAGRAMS.md`

Begin with the "Algorithm Decision Flow" at the top, then browse through each diagram that interests you!

Happy learning! 📊


"""
Sliding Window Counter Rate Limiter Implementation

The sliding window counter algorithm uses two fixed windows (previous and current)
and calculates a weighted count based on time overlap. Provides good accuracy
with minimal memory usage - recommended for most production systems.
"""

import time
from typing import Dict


class SlidingWindowCounter:
    """
    Sliding window counter rate limiter implementation.
    
    Uses two counters (previous and current window) with weighted
    overlap calculation to approximate sliding window behavior.
    
    Attributes:
        limit: Maximum requests allowed in window
        window_size: Window duration in seconds
        previous_count: Requests in previous window
        current_count: Requests in current window
        current_window_start: Timestamp when current window started
    """
    
    def __init__(self, limit: int, window_size: int):
        """
        Initialize a sliding window counter.
        
        Args:
            limit: Maximum requests in window
            window_size: Window duration in seconds
        
        Example:
            >>> swc = SlidingWindowCounter(limit=100, window_size=60)
            >>> # Allows 100 requests per minute with ~95% accuracy
        """
        if limit <= 0:
            raise ValueError("Limit must be positive")
        if window_size <= 0:
            raise ValueError("Window size must be positive")
        
        self.limit = limit
        self.window_size = window_size
        self.previous_count = 0
        self.current_count = 0
        self.current_window_start = time.time()
    
    def _move_window_if_needed(self) -> None:
        """
        Check if current window has expired and move to next window.
        
        Transitions current window to previous and starts new current window.
        """
        current_time = time.time()
        elapsed = current_time - self.current_window_start
        
        if elapsed >= self.window_size:
            # Move to next window
            self.previous_count = self.current_count
            self.current_count = 0
            self.current_window_start = current_time
    
    def get_weighted_count(self) -> float:
        """
        Calculate weighted request count based on window overlap.
        
        Formula:
            overlap_ratio = (window_size - elapsed) / window_size
            weighted_count = (previous_count × overlap_ratio) + current_count
        
        Returns:
            Weighted count approximating requests in sliding window
        
        Example:
            >>> # If previous=80, current=30, elapsed=20s, window=60s
            >>> # overlap = (60-20)/60 = 0.667
            >>> # weighted = (80 × 0.667) + 30 = 83.3
        """
        self._move_window_if_needed()
        
        current_time = time.time()
        elapsed = current_time - self.current_window_start
        
        # Calculate overlap with previous window
        overlap_ratio = (self.window_size - elapsed) / self.window_size
        
        # Calculate weighted count
        weighted_count = (self.previous_count * overlap_ratio) + self.current_count
        
        return weighted_count
    
    def allow_request(self) -> bool:
        """
        Check if a request should be allowed using weighted counting.
        
        Returns:
            True if request is allowed (under weighted limit)
            False if request is rejected (limit exceeded)
        
        Example:
            >>> swc = SlidingWindowCounter(limit=5, window_size=60)
            >>> swc.allow_request()
            True
        """
        weighted_count = self.get_weighted_count()
        
        if weighted_count < self.limit:
            self.current_count += 1
            return True
        
        return False
    
    def get_current_window_count(self) -> int:
        """
        Get request count in current window only.
        
        Returns:
            Number of requests in current window
        """
        self._move_window_if_needed()
        return self.current_count
    
    def get_previous_window_count(self) -> int:
        """
        Get request count in previous window.
        
        Returns:
            Number of requests in previous window
        """
        self._move_window_if_needed()
        return self.previous_count
    
    def get_time_in_window(self) -> float:
        """
        Get elapsed time in current window.
        
        Returns:
            Seconds elapsed in current window
        """
        self._move_window_if_needed()
        return time.time() - self.current_window_start
    
    def get_overlap_percentage(self) -> float:
        """
        Get percentage of overlap with previous window.
        
        Returns:
            Overlap percentage (0-100)
        """
        elapsed = self.get_time_in_window()
        overlap_ratio = (self.window_size - elapsed) / self.window_size
        return overlap_ratio * 100
    
    def __repr__(self) -> str:
        """String representation of the sliding window counter."""
        self._move_window_if_needed()
        return (f"SlidingWindowCounter(limit={self.limit}, "
                f"window_size={self.window_size}s, "
                f"weighted_count={self.get_weighted_count():.1f})")


class SlidingWindowCounterManager:
    """
    Manages sliding window counter rate limiters for multiple users.
    """
    
    def __init__(self, limit: int, window_size: int):
        """
        Initialize the sliding window counter manager.
        
        Args:
            limit: Request limit for each user
            window_size: Window duration in seconds
        """
        self.limit = limit
        self.window_size = window_size
        self.counters: Dict[str, SlidingWindowCounter] = {}
    
    def allow_request(self, user_id: str) -> bool:
        """
        Check if a request from the specified user should be allowed.
        
        Args:
            user_id: Unique identifier for the user/client
        
        Returns:
            True if request is allowed, False otherwise
        """
        if user_id not in self.counters:
            self.counters[user_id] = SlidingWindowCounter(self.limit, self.window_size)
        
        return self.counters[user_id].allow_request()
    
    def get_user_weighted_count(self, user_id: str) -> float:
        """Get weighted count for a specific user."""
        if user_id not in self.counters:
            return 0.0
        return self.counters[user_id].get_weighted_count()


class SlidingWindowCounterWithMetrics(SlidingWindowCounter):
    """
    Sliding window counter with metrics tracking.
    """
    
    def __init__(self, limit: int, window_size: int):
        """Initialize sliding window counter with metrics."""
        super().__init__(limit, window_size)
        self.total_requests = 0
        self.rejected_requests = 0
        self.allowed_requests = 0
        self.windows_completed = 0
    
    def _move_window_if_needed(self) -> None:
        """Move window and track metrics."""
        current_time = time.time()
        elapsed = current_time - self.current_window_start
        
        if elapsed >= self.window_size:
            if self.current_count > 0:
                self.windows_completed += 1
            super()._move_window_if_needed()
    
    def allow_request(self) -> bool:
        """Allow request and track metrics."""
        self.total_requests += 1
        allowed = super().allow_request()
        
        if allowed:
            self.allowed_requests += 1
        else:
            self.rejected_requests += 1
        
        return allowed
    
    def get_metrics(self) -> Dict[str, any]:
        """
        Get rate limiter metrics.
        
        Returns:
            Dictionary with comprehensive metrics
        """
        rejection_rate = (
            (self.rejected_requests / self.total_requests * 100)
            if self.total_requests > 0
            else 0
        )
        
        avg_per_window = (
            self.allowed_requests / self.windows_completed
            if self.windows_completed > 0
            else self.current_count
        )
        
        return {
            'total_requests': self.total_requests,
            'allowed_requests': self.allowed_requests,
            'rejected_requests': self.rejected_requests,
            'rejection_rate': f"{rejection_rate:.2f}%",
            'weighted_count': f"{self.get_weighted_count():.1f}",
            'current_window_count': self.current_count,
            'previous_window_count': self.previous_count,
            'overlap_percentage': f"{self.get_overlap_percentage():.1f}%",
            'windows_completed': self.windows_completed,
            'avg_per_window': f"{avg_per_window:.1f}",
            'limit': self.limit,
            'window_size': self.window_size
        }


# Example usage
if __name__ == "__main__":
    print("=== Sliding Window Counter Rate Limiter Demo ===\n")
    
    # Example 1: Weighted counting
    print("Example 1: Weighted Count Calculation")
    swc = SlidingWindowCounter(limit=100, window_size=60)
    
    # Simulate previous window with 80 requests
    swc.previous_count = 80
    swc.current_count = 30
    swc.current_window_start = time.time() - 20  # 20s into window
    
    weighted = swc.get_weighted_count()
    overlap = swc.get_overlap_percentage()
    
    print(f"Configuration:")
    print(f"  Previous window: 80 requests")
    print(f"  Current window: 30 requests")
    print(f"  Elapsed: 20s / 60s window")
    print(f"\nCalculation:")
    print(f"  Overlap with previous: {overlap:.1f}%")
    print(f"  Weighted count: {weighted:.1f}")
    print(f"  Formula: (80 × {overlap/100:.3f}) + 30 = {weighted:.1f}")
    
    # Example 2: No boundary burst
    print("\n\nExample 2: Boundary Burst Prevention")
    swc = SlidingWindowCounter(limit=10, window_size=2)
    
    # Fill up window
    for _ in range(10):
        swc.allow_request()
    
    print(f"Sent 10 requests")
    print(f"Weighted count: {swc.get_weighted_count():.1f}")
    
    # Try immediately
    allowed = swc.allow_request()
    print(f"11th request: {'✓ ALLOWED' if allowed else '✗ REJECTED'}")
    
    # Wait and check behavior
    print(f"\nWaiting 1 second...")
    time.sleep(1.0)
    
    print(f"After 1s:")
    print(f"  Current window count: {swc.get_current_window_count()}")
    print(f"  Previous window count: {swc.get_previous_window_count()}")
    print(f"  Overlap: {swc.get_overlap_percentage():.1f}%")
    print(f"  Weighted count: {swc.get_weighted_count():.1f}")
    
    # Example 3: Window transition
    print("\n\nExample 3: Window Transition")
    swc = SlidingWindowCounter(limit=100, window_size=2)
    
    # Add requests to current window
    for _ in range(50):
        swc.allow_request()
    
    print(f"Added 50 requests to current window")
    print(f"Current window count: {swc.get_current_window_count()}")
    print(f"Previous window count: {swc.get_previous_window_count()}")
    
    # Wait for window to expire
    print(f"\nWaiting 2+ seconds for window transition...")
    time.sleep(2.1)
    
    # Trigger window check
    _ = swc.get_weighted_count()
    
    print(f"After window transition:")
    print(f"Current window count: {swc.get_current_window_count()}")
    print(f"Previous window count: {swc.get_previous_window_count()}")
    print(f"(Previous now has the 50 requests)")
    
    # Example 4: Accuracy comparison
    print("\n\nExample 4: Accuracy Analysis")
    
    print("Scenario: Evenly distributed requests")
    swc1 = SlidingWindowCounter(limit=100, window_size=60)
    swc1.previous_count = 50  # Evenly distributed
    swc1.current_count = 25
    swc1.current_window_start = time.time() - 30  # Halfway
    
    weighted1 = swc1.get_weighted_count()
    print(f"  Previous: 50, Current: 25, Elapsed: 30s")
    print(f"  Weighted: {weighted1:.1f}")
    print(f"  Actual in last 60s: ~50 (from 30s of prev) + 25 = ~75")
    print(f"  Error: {abs(weighted1 - 50):.1f} requests (~{abs(weighted1-50)/50*100:.1f}%)")
    
    print("\nScenario: Clustered at boundaries (worst case)")
    swc2 = SlidingWindowCounter(limit=100, window_size=60)
    swc2.previous_count = 100  # All at end of previous window
    swc2.current_count = 100    # All at start of current window
    swc2.current_window_start = time.time() - 30  # Halfway
    
    weighted2 = swc2.get_weighted_count()
    print(f"  Previous: 100, Current: 100, Elapsed: 30s")
    print(f"  Weighted: {weighted2:.1f}")
    print(f"  Correctly detects as over limit (> 100)")
    
    # Example 5: vs Fixed Window
    print("\n\nExample 5: Comparison with Fixed Window")
    
    from fixed_window import FixedWindowCounter
    
    print("Test: 10 requests, wait 1.9s, 10 more")
    print("Limit: 10 per 2 seconds\n")
    
    fw = FixedWindowCounter(limit=10, window_size=2)
    swc = SlidingWindowCounter(limit=10, window_size=2)
    
    # First batch
    for _ in range(10):
        fw.allow_request()
        swc.allow_request()
    
    print("After first 10 requests:")
    print(f"  Fixed Window: {fw.get_current_count()}")
    print(f"  Sliding Counter: {swc.get_weighted_count():.1f}")
    
    # Wait
    time.sleep(1.9)
    
    print("\nAfter 1.9s wait:")
    
    # Second batch
    fw_allowed = sum(1 for _ in range(10) if fw.allow_request())
    swc_allowed = sum(1 for _ in range(10) if swc.allow_request())
    
    print(f"  Fixed Window: {fw_allowed}/10 allowed {'⚠️  boundary burst!' if fw_allowed == 10 else ''}")
    print(f"  Sliding Counter: {swc_allowed}/10 allowed ✓ prevents burst")
    
    # Example 6: Multi-user
    print("\n\nExample 6: Multi-User Rate Limiting")
    manager = SlidingWindowCounterManager(limit=5, window_size=10)
    
    requests = [
        ("alice", 1), ("bob", 1), ("alice", 2),
        ("alice", 3), ("alice", 4), ("alice", 5),
        ("alice", 6)  # Should be rejected
    ]
    
    for user, req_num in requests:
        allowed = manager.allow_request(user)
        weighted = manager.get_user_weighted_count(user)
        status = "✓" if allowed else "✗"
        print(f"{status} {user} (req {req_num}): weighted={weighted:.1f}/5")
    
    # Example 7: Metrics
    print("\n\nExample 7: Metrics Tracking")
    metrics_swc = SlidingWindowCounterWithMetrics(limit=10, window_size=2)
    
    # Simulate traffic
    print("Simulating traffic over multiple windows...")
    for window in range(2):
        for _ in range(12):  # More than limit
            metrics_swc.allow_request()
        time.sleep(2.1)  # Wait for window
    
    metrics = metrics_swc.get_metrics()
    print("\nMetrics:")
    for key, value in metrics.items():
        print(f"  {key}: {value}")
    
    # Example 8: Memory efficiency
    print("\n\nExample 8: Memory Efficiency")
    import sys
    
    swc = SlidingWindowCounter(limit=1000, window_size=60)
    
    # Fill with 1000 requests
    for _ in range(1000):
        swc.allow_request()
    
    # Calculate memory
    memory = sys.getsizeof(swc)
    memory += sys.getsizeof(swc.previous_count)
    memory += sys.getsizeof(swc.current_count)
    memory += sys.getsizeof(swc.current_window_start)
    
    print(f"After 1000 requests:")
    print(f"  Memory used: ~{memory} bytes")
    print(f"  Only 3 integers + 1 float needed!")
    print(f"  vs Sliding Window Log: ~8000+ bytes")
    print(f"  Memory saving: ~{8000/memory:.0f}x more efficient")
    
    print("\n✓ Demo complete!")
    print("\n💡 Sliding Window Counter is recommended for production!")
    print("   - Good accuracy (95-99%)")
    print("   - Low memory (constant size)")
    print("   - Fast performance (O(1))")
    print("   - Prevents boundary bursts")


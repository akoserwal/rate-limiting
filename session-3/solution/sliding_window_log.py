"""
Sliding Window Log Rate Limiter Implementation

The sliding window log algorithm maintains a log of all request timestamps
and uses a rolling window to count requests. Provides 100% accurate rate limiting
but requires more memory to store all timestamps.
"""

import time
import bisect
from typing import List, Dict


class SlidingWindowLog:
    """
    Sliding window log rate limiter implementation.
    
    Maintains a log of request timestamps and counts requests
    within a sliding time window.
    
    Attributes:
        limit: Maximum requests allowed in window
        window_size: Window duration in seconds
        log: List of request timestamps
    """
    
    def __init__(self, limit: int, window_size: int):
        """
        Initialize a sliding window log.
        
        Args:
            limit: Maximum requests in window
            window_size: Window duration in seconds
        
        Example:
            >>> swl = SlidingWindowLog(limit=100, window_size=60)
            >>> # Allows 100 requests per minute with perfect accuracy
        """
        if limit <= 0:
            raise ValueError("Limit must be positive")
        if window_size <= 0:
            raise ValueError("Window size must be positive")
        
        self.limit = limit
        self.window_size = window_size
        self.log: List[float] = []  # Sorted list of timestamps
    
    def _remove_old_timestamps(self) -> None:
        """
        Remove timestamps that fall outside the current window.
        
        Filters out timestamps older than (current_time - window_size).
        """
        current_time = time.time()
        cutoff_time = current_time - self.window_size
        
        # Keep only timestamps within window
        self.log = [ts for ts in self.log if ts > cutoff_time]
    
    def allow_request(self) -> bool:
        """
        Check if a request should be allowed.
        
        Returns:
            True if request is allowed (added to log)
            False if request is rejected (limit exceeded)
        
        Example:
            >>> swl = SlidingWindowLog(limit=5, window_size=60)
            >>> swl.allow_request()
            True
            >>> # After 5 requests
            >>> swl.allow_request()
            False
        """
        # Remove old timestamps first
        self._remove_old_timestamps()
        
        # Check if under limit
        if len(self.log) < self.limit:
            self.log.append(time.time())
            return True
        
        return False
    
    def get_request_count(self) -> int:
        """
        Get current number of requests in the sliding window.
        
        Returns:
            Number of requests in window
        
        Example:
            >>> swl = SlidingWindowLog(limit=10, window_size=60)
            >>> swl.allow_request()
            >>> swl.get_request_count()
            1
        """
        self._remove_old_timestamps()
        return len(self.log)
    
    def get_oldest_timestamp(self) -> float:
        """
        Get the oldest timestamp in the log.
        
        Returns:
            Oldest timestamp or current time if log is empty
        """
        self._remove_old_timestamps()
        return self.log[0] if self.log else time.time()
    
    def get_time_until_available(self) -> float:
        """
        Get seconds until next request will be allowed.
        
        Returns:
            Seconds until a slot opens up (0 if currently available)
        """
        self._remove_old_timestamps()
        
        if len(self.log) < self.limit:
            return 0.0
        
        # Need to wait until oldest timestamp expires
        oldest = self.log[0]
        expiry = oldest + self.window_size
        return max(0.0, expiry - time.time())
    
    def __repr__(self) -> str:
        """String representation of the sliding window log."""
        self._remove_old_timestamps()
        return (f"SlidingWindowLog(limit={self.limit}, "
                f"window_size={self.window_size}s, "
                f"current_count={len(self.log)})")


class OptimizedSlidingWindowLog(SlidingWindowLog):
    """
    Optimized sliding window log using binary search for cleanup.
    
    More efficient for high-traffic scenarios.
    """
    
    def _remove_old_timestamps(self) -> None:
        """
        Remove old timestamps using binary search.
        
        O(log n) search instead of O(n) filter for large logs.
        """
        if not self.log:
            return
        
        current_time = time.time()
        cutoff_time = current_time - self.window_size
        
        # Binary search to find first valid timestamp
        idx = bisect.bisect_right(self.log, cutoff_time)
        
        # Remove all timestamps before idx
        if idx > 0:
            self.log = self.log[idx:]


class SlidingWindowLogManager:
    """
    Manages sliding window log rate limiters for multiple users.
    """
    
    def __init__(self, limit: int, window_size: int):
        """
        Initialize the sliding window log manager.
        
        Args:
            limit: Request limit for each user
            window_size: Window duration in seconds
        """
        self.limit = limit
        self.window_size = window_size
        self.logs: Dict[str, SlidingWindowLog] = {}
    
    def allow_request(self, user_id: str) -> bool:
        """
        Check if a request from the specified user should be allowed.
        
        Args:
            user_id: Unique identifier for the user/client
        
        Returns:
            True if request is allowed, False otherwise
        """
        if user_id not in self.logs:
            self.logs[user_id] = SlidingWindowLog(self.limit, self.window_size)
        
        return self.logs[user_id].allow_request()
    
    def get_user_count(self, user_id: str) -> int:
        """Get request count for a specific user."""
        if user_id not in self.logs:
            return 0
        return self.logs[user_id].get_request_count()
    
    def cleanup_empty_logs(self) -> int:
        """
        Remove empty logs to free memory.
        
        Returns:
            Number of users removed
        """
        users_to_remove = [
            user_id for user_id, log in self.logs.items()
            if log.get_request_count() == 0
        ]
        
        for user_id in users_to_remove:
            del self.logs[user_id]
        
        return len(users_to_remove)


class SlidingWindowLogWithMetrics(SlidingWindowLog):
    """
    Sliding window log with metrics tracking.
    """
    
    def __init__(self, limit: int, window_size: int):
        """Initialize sliding window log with metrics."""
        super().__init__(limit, window_size)
        self.total_requests = 0
        self.rejected_requests = 0
        self.allowed_requests = 0
    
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
        
        return {
            'total_requests': self.total_requests,
            'allowed_requests': self.allowed_requests,
            'rejected_requests': self.rejected_requests,
            'rejection_rate': f"{rejection_rate:.2f}%",
            'current_count': self.get_request_count(),
            'log_size': len(self.log),
            'time_until_available': f"{self.get_time_until_available():.2f}s",
            'limit': self.limit,
            'window_size': self.window_size
        }


# Example usage
if __name__ == "__main__":
    print("=== Sliding Window Log Rate Limiter Demo ===\n")
    
    # Example 1: Perfect accuracy
    print("Example 1: Perfect Accuracy")
    swl = SlidingWindowLog(limit=5, window_size=10)
    print(f"Created: {swl}")
    
    print("\nMaking requests:")
    for i in range(7):
        allowed = swl.allow_request()
        count = swl.get_request_count()
        status = "✓ ALLOWED" if allowed else "✗ REJECTED"
        print(f"Request {i+1}: {status} (count: {count})")
    
    # Example 2: No boundary burst
    print("\n\nExample 2: Boundary Burst Prevention")
    swl = SlidingWindowLog(limit=10, window_size=2)
    
    # Send 10 requests
    for _ in range(10):
        swl.allow_request()
    
    print(f"Sent 10 requests: count = {swl.get_request_count()}")
    
    # Try immediately (should reject)
    allowed = swl.allow_request()
    print(f"11th request immediately: {'✓' if allowed else '✗ REJECTED'}")
    
    # Wait 1 second
    time.sleep(1.1)
    print(f"\nAfter 1s: count = {swl.get_request_count()}")
    allowed = swl.allow_request()
    print(f"Next request: {'✓' if allowed else '✗ REJECTED (still in window)'}")
    
    # Wait another second
    time.sleep(1.1)
    print(f"\nAfter 2s total: count = {swl.get_request_count()}")
    allowed = swl.allow_request()
    print(f"Next request: {'✓ ALLOWED (window expired)' if allowed else '✗'}")
    
    # Example 3: Time until available
    print("\n\nExample 3: Time Until Available")
    swl = SlidingWindowLog(limit=5, window_size=10)
    
    for _ in range(5):
        swl.allow_request()
    
    print(f"Used all 5 requests")
    wait_time = swl.get_time_until_available()
    print(f"Time until next available: {wait_time:.1f}s")
    
    # Example 4: Comparison with fixed window
    print("\n\nExample 4: vs Fixed Window Boundary Burst")
    from sys import path
    
    print("Scenario: 10 requests, wait 1.9s, 10 more requests")
    print("Limit: 10 per 2 seconds")
    
    swl = SlidingWindowLog(limit=10, window_size=2)
    
    # First batch
    for _ in range(10):
        swl.allow_request()
    
    print(f"\nAfter first 10: count = {swl.get_request_count()}")
    
    # Wait 1.9 seconds
    time.sleep(1.9)
    
    print(f"After 1.9s wait: count = {swl.get_request_count()}")
    print("(Sliding window still remembers recent requests)")
    
    # Try second batch
    allowed = sum(1 for _ in range(10) if swl.allow_request())
    
    print(f"\nSecond batch: {allowed}/10 allowed")
    print("✓ Prevents boundary burst (vs Fixed Window which would allow all 10)")
    
    # Example 5: Optimized version
    print("\n\nExample 5: Optimized Binary Search Version")
    
    regular = SlidingWindowLog(limit=1000, window_size=60)
    optimized = OptimizedSlidingWindowLog(limit=1000, window_size=60)
    
    print("Adding 1000 requests...")
    
    import time as timing
    
    # Regular version
    start = timing.time()
    for _ in range(1000):
        regular.allow_request()
    regular_time = timing.time() - start
    
    # Optimized version
    start = timing.time()
    for _ in range(1000):
        optimized.allow_request()
    optimized_time = timing.time() - start
    
    print(f"Regular version: {regular_time:.4f}s")
    print(f"Optimized version: {optimized_time:.4f}s")
    print(f"Speedup: {regular_time / optimized_time:.2f}x")
    
    # Example 6: Multi-user management
    print("\n\nExample 6: Multi-User Rate Limiting")
    manager = SlidingWindowLogManager(limit=3, window_size=10)
    
    requests = [
        ("alice", 1), ("bob", 1), ("alice", 2),
        ("alice", 3), ("bob", 2), ("alice", 4)
    ]
    
    for user, req_num in requests:
        allowed = manager.allow_request(user)
        count = manager.get_user_count(user)
        status = "✓" if allowed else "✗"
        print(f"{status} {user} (req {req_num}): {count}/3 used")
    
    # Example 7: Metrics tracking
    print("\n\nExample 7: Metrics Tracking")
    metrics_swl = SlidingWindowLogWithMetrics(limit=5, window_size=10)
    
    # Simulate traffic
    for _ in range(10):
        metrics_swl.allow_request()
    
    metrics = metrics_swl.get_metrics()
    print("Metrics:")
    for key, value in metrics.items():
        print(f"  {key}: {value}")
    
    print("\n✓ Demo complete!")


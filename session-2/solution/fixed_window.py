"""
Fixed Window Counter Rate Limiter Implementation

The fixed window algorithm divides time into fixed windows and counts
requests in each window. Simple and efficient, but has boundary burst issues.
"""

import time
from typing import Dict
from datetime import datetime


class FixedWindowCounter:
    """
    Fixed window counter rate limiter implementation.
    
    Divides time into fixed windows and counts requests per window.
    Resets counter at window boundaries.
    
    Attributes:
        limit: Maximum requests allowed per window
        window_size: Duration of each window in seconds
        counter: Current request count in window
        window_start: Timestamp when current window started
    """
    
    def __init__(self, limit: int, window_size: int):
        """
        Initialize a fixed window counter.
        
        Args:
            limit: Maximum requests per window
            window_size: Window duration in seconds
        
        Example:
            >>> counter = FixedWindowCounter(limit=100, window_size=60)
            >>> # Allows 100 requests per minute
        """
        if limit <= 0:
            raise ValueError("Limit must be positive")
        if window_size <= 0:
            raise ValueError("Window size must be positive")
        
        self.limit = limit
        self.window_size = window_size
        self.counter = 0
        self.window_start = time.time()
    
    def _reset_if_needed(self) -> None:
        """
        Check if current window has expired and reset if needed.
        """
        current_time = time.time()
        elapsed = current_time - self.window_start
        
        if elapsed >= self.window_size:
            # New window - reset counter
            self.counter = 0
            self.window_start = current_time
    
    def allow_request(self) -> bool:
        """
        Check if a request should be allowed.
        
        Returns:
            True if request is allowed (under limit)
            False if request is rejected (limit exceeded)
        
        Example:
            >>> counter = FixedWindowCounter(limit=5, window_size=60)
            >>> counter.allow_request()
            True
            >>> # After 5 requests
            >>> counter.allow_request()
            False  # Rejected until window resets
        """
        # Reset window if needed
        self._reset_if_needed()
        
        # Check if under limit
        if self.counter < self.limit:
            self.counter += 1
            return True
        
        return False
    
    def get_current_count(self) -> int:
        """
        Get request count in current window.
        
        Returns:
            Number of requests in current window
        
        Example:
            >>> counter = FixedWindowCounter(limit=10, window_size=60)
            >>> counter.allow_request()
            >>> counter.get_current_count()
            1
        """
        self._reset_if_needed()
        return self.counter
    
    def get_remaining_requests(self) -> int:
        """
        Get number of requests remaining in current window.
        
        Returns:
            Number of requests that can still be made
        """
        self._reset_if_needed()
        return max(0, self.limit - self.counter)
    
    def time_until_reset(self) -> float:
        """
        Calculate seconds until window resets.
        
        Returns:
            Seconds remaining in current window
        
        Example:
            >>> counter = FixedWindowCounter(limit=10, window_size=60)
            >>> counter.time_until_reset()
            59.8  # Approximately 60 seconds
        """
        current_time = time.time()
        elapsed = current_time - self.window_start
        return max(0, self.window_size - elapsed)
    
    def get_reset_time(self) -> float:
        """
        Get Unix timestamp when window will reset.
        
        Returns:
            Unix timestamp of next window start
        """
        return self.window_start + self.window_size
    
    def get_rate_limit_headers(self) -> Dict[str, any]:
        """
        Get rate limit information in HTTP header format.
        
        Returns:
            Dictionary with rate limit headers
        """
        self._reset_if_needed()
        
        return {
            'X-RateLimit-Limit': self.limit,
            'X-RateLimit-Remaining': self.get_remaining_requests(),
            'X-RateLimit-Reset': int(self.get_reset_time()),
            'X-RateLimit-Window': self.window_size
        }
    
    def __repr__(self) -> str:
        """String representation of the fixed window counter."""
        self._reset_if_needed()
        return (f"FixedWindowCounter(limit={self.limit}, "
                f"window_size={self.window_size}s, "
                f"counter={self.counter})")


class FixedWindowManager:
    """
    Manages fixed window counters for multiple users.
    """
    
    def __init__(self, limit: int, window_size: int):
        """
        Initialize the fixed window manager.
        
        Args:
            limit: Request limit per window for each user
            window_size: Window duration in seconds
        """
        self.limit = limit
        self.window_size = window_size
        self.counters: Dict[str, FixedWindowCounter] = {}
    
    def allow_request(self, user_id: str) -> bool:
        """
        Check if a request from the specified user should be allowed.
        
        Args:
            user_id: Unique identifier for the user/client
        
        Returns:
            True if request is allowed, False otherwise
        """
        if user_id not in self.counters:
            self.counters[user_id] = FixedWindowCounter(self.limit, self.window_size)
        
        return self.counters[user_id].allow_request()
    
    def get_user_count(self, user_id: str) -> int:
        """Get current count for a specific user."""
        if user_id not in self.counters:
            return 0
        return self.counters[user_id].get_current_count()
    
    def get_user_remaining(self, user_id: str) -> int:
        """Get remaining requests for a specific user."""
        if user_id not in self.counters:
            return self.limit
        return self.counters[user_id].get_remaining_requests()
    
    def cleanup_expired_windows(self) -> int:
        """
        Remove counters for users whose windows have expired.
        
        Returns:
            Number of users removed
        """
        current_time = time.time()
        users_to_remove = []
        
        for user_id, counter in self.counters.items():
            # If window expired and counter is at 0, can remove
            if (current_time - counter.window_start >= counter.window_size * 2 and
                counter.counter == 0):
                users_to_remove.append(user_id)
        
        for user_id in users_to_remove:
            del self.counters[user_id]
        
        return len(users_to_remove)


class FixedWindowWithMetrics(FixedWindowCounter):
    """
    Fixed window counter with metrics tracking.
    """
    
    def __init__(self, limit: int, window_size: int):
        """Initialize fixed window with metrics."""
        super().__init__(limit, window_size)
        self.total_requests = 0
        self.rejected_requests = 0
        self.allowed_requests = 0
        self.windows_completed = 0
    
    def _reset_if_needed(self) -> None:
        """Reset window and track metrics."""
        current_time = time.time()
        elapsed = current_time - self.window_start
        
        if elapsed >= self.window_size:
            if self.counter > 0:
                self.windows_completed += 1
            super()._reset_if_needed()
    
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
        
        avg_requests_per_window = (
            self.allowed_requests / self.windows_completed
            if self.windows_completed > 0
            else self.counter
        )
        
        return {
            'total_requests': self.total_requests,
            'allowed_requests': self.allowed_requests,
            'rejected_requests': self.rejected_requests,
            'rejection_rate': f"{rejection_rate:.2f}%",
            'current_count': self.get_current_count(),
            'current_remaining': self.get_remaining_requests(),
            'windows_completed': self.windows_completed,
            'avg_requests_per_window': f"{avg_requests_per_window:.1f}",
            'time_until_reset': f"{self.time_until_reset():.1f}s",
            'limit': self.limit,
            'window_size': self.window_size
        }


def demonstrate_boundary_burst():
    """
    Demonstrate the boundary burst problem in Fixed Window.
    
    Shows how requests at window boundaries can exceed the intended rate.
    """
    print("\n=== Boundary Burst Demonstration ===\n")
    
    counter = FixedWindowCounter(limit=10, window_size=2)
    
    print(f"Configuration: {counter.limit} requests per {counter.window_size} seconds")
    print(f"Current window starts at: {datetime.fromtimestamp(counter.window_start).strftime('%H:%M:%S')}")
    
    # Send 10 requests at end of window
    print("\n--- Window 1 ---")
    for _ in range(10):
        counter.allow_request()
    
    print(f"Sent 10 requests")
    print(f"Counter: {counter.get_current_count()}/{counter.limit}")
    print(f"Time until reset: {counter.time_until_reset():.2f}s")
    
    # Wait for window to be almost over
    time.sleep(1.8)
    print(f"\nWaiting... Time until reset: {counter.time_until_reset():.2f}s")
    
    # Window resets
    time.sleep(0.3)
    
    print("\n--- Window 2 (New Window) ---")
    print(f"Window reset at: {datetime.fromtimestamp(counter.window_start).strftime('%H:%M:%S')}")
    
    # Send 10 more requests
    allowed = sum(1 for _ in range(10) if counter.allow_request())
    
    print(f"Sent {allowed} requests")
    print(f"Counter: {counter.get_current_count()}/{counter.limit}")
    
    print("\n⚠️  BOUNDARY BURST PROBLEM:")
    print(f"    Total: 20 requests in ~2 seconds")
    print(f"    Expected limit: 10 per 2 seconds")
    print(f"    Actual rate at boundary: 2x the intended limit!")
    print()


# Example usage
if __name__ == "__main__":
    print("=== Fixed Window Counter Rate Limiter Demo ===\n")
    
    # Example 1: Basic usage
    print("Example 1: Basic Window Behavior")
    counter = FixedWindowCounter(limit=5, window_size=10)
    print(f"Created: {counter}")
    
    print("\nMaking requests:")
    for i in range(7):
        allowed = counter.allow_request()
        status = "✓ ALLOWED" if allowed else "✗ REJECTED"
        remaining = counter.get_remaining_requests()
        print(f"Request {i+1}: {status} (remaining: {remaining})")
    
    # Example 2: Window reset
    print("\n\nExample 2: Window Reset")
    counter = FixedWindowCounter(limit=3, window_size=2)
    
    # Use all requests
    for _ in range(3):
        counter.allow_request()
    
    print(f"Used all {counter.get_current_count()} requests")
    print(f"Next request: {'✓' if counter.allow_request() else '✗ REJECTED'}")
    print(f"Time until reset: {counter.time_until_reset():.1f}s")
    
    print("\nWaiting for window reset...")
    time.sleep(2.1)
    
    print(f"After reset: {counter.get_current_count()} requests used")
    print(f"Next request: {'✓ ALLOWED' if counter.allow_request() else '✗'}")
    
    # Example 3: Rate limit headers
    print("\n\nExample 3: Rate Limit Headers")
    counter = FixedWindowCounter(limit=100, window_size=60)
    
    for _ in range(5):
        counter.allow_request()
    
    headers = counter.get_rate_limit_headers()
    print("HTTP Headers:")
    for key, value in headers.items():
        print(f"  {key}: {value}")
    
    # Example 4: Multi-user management
    print("\n\nExample 4: Multi-User Rate Limiting")
    manager = FixedWindowManager(limit=3, window_size=10)
    
    requests = [
        ("alice", 1), ("bob", 1), ("alice", 2),
        ("alice", 3), ("bob", 2), ("alice", 4)
    ]
    
    for user, req_num in requests:
        allowed = manager.allow_request(user)
        count = manager.get_user_count(user)
        remaining = manager.get_user_remaining(user)
        status = "✓" if allowed else "✗"
        print(f"{status} {user} (req {req_num}): {count}/3 used, {remaining} remaining")
    
    # Example 5: Metrics tracking
    print("\n\nExample 5: Metrics Tracking")
    metrics_counter = FixedWindowWithMetrics(limit=5, window_size=2)
    
    # Simulate traffic over multiple windows
    for window in range(2):
        print(f"\nWindow {window + 1}:")
        for _ in range(7):  # More than limit
            allowed = metrics_counter.allow_request()
            if not allowed:
                print("  (request rejected)")
        
        if window < 1:
            time.sleep(2.1)  # Wait for window reset
    
    print("\nFinal Metrics:")
    metrics = metrics_counter.get_metrics()
    for key, value in metrics.items():
        print(f"  {key}: {value}")
    
    # Example 6: Demonstrate boundary burst
    demonstrate_boundary_burst()
    
    # Example 7: Comparison with token bucket behavior
    print("\n\nExample 7: Traffic Pattern Comparison")
    
    print("Fixed Window handles bursts differently than Token Bucket:")
    print("\nScenario: 15 requests arrive instantly")
    
    fw = FixedWindowCounter(limit=10, window_size=60)
    
    allowed = sum(1 for _ in range(15) if fw.allow_request())
    rejected = 15 - allowed
    
    print(f"Fixed Window: {allowed} allowed, {rejected} rejected")
    print(f"Remaining in window: {fw.get_remaining_requests()}")
    print(f"Must wait {fw.time_until_reset():.0f}s for window reset")
    
    print("\nNote: Token Bucket would allow burst and gradually refill")
    print("      Fixed Window blocks until window boundary")
    
    print("\n✓ Demo complete!")


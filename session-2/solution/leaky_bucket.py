"""
Leaky Bucket Rate Limiter Implementation

The leaky bucket algorithm queues requests and processes them at a fixed rate.
Requests "leak" out of the bucket at a constant rate, providing smooth output.
"""

import time
from typing import Dict


class LeakyBucket:
    """
    Leaky bucket rate limiter implementation.
    
    Requests are added to a queue and processed (leaked) at a fixed rate.
    If the queue is full, new requests are rejected.
    
    Attributes:
        capacity: Maximum queue size
        leak_rate: Number of requests processed per second
        queue_size: Current number of requests in queue
        last_leak_time: Timestamp of last leak calculation
    """
    
    def __init__(self, capacity: int, leak_rate: float):
        """
        Initialize a leaky bucket.
        
        Args:
            capacity: Maximum number of requests that can be queued
            leak_rate: Requests processed per second
        
        Example:
            >>> bucket = LeakyBucket(capacity=10, leak_rate=2)
            >>> # Can queue up to 10 requests, processes 2 per second
        """
        if capacity <= 0:
            raise ValueError("Capacity must be positive")
        if leak_rate <= 0:
            raise ValueError("Leak rate must be positive")
        
        self.capacity = capacity
        self.leak_rate = leak_rate
        self.queue_size = 0.0  # Start with empty queue
        self.last_leak_time = time.time()
    
    def _leak(self) -> None:
        """
        Process (leak) requests based on elapsed time.
        
        Reduces queue size based on leak rate and time elapsed.
        """
        current_time = time.time()
        
        # Calculate elapsed time (handle clock adjustments)
        elapsed = max(0, current_time - self.last_leak_time)
        
        # Calculate how much to leak
        leaked = elapsed * self.leak_rate
        
        # Reduce queue size (don't go below 0)
        self.queue_size = max(0, self.queue_size - leaked)
        
        # Update last leak time
        self.last_leak_time = current_time
    
    def allow_request(self) -> bool:
        """
        Check if a request should be allowed (added to queue).
        
        Returns:
            True if request is allowed (queue not full)
            False if request is rejected (queue full)
        
        Example:
            >>> bucket = LeakyBucket(capacity=5, leak_rate=1)
            >>> bucket.allow_request()  # Add to queue
            True
            >>> # After 5 requests, queue is full
            >>> bucket.allow_request()
            False
        """
        # Leak first to update queue state
        self._leak()
        
        # Check if queue has space
        if self.queue_size < self.capacity:
            self.queue_size += 1
            return True
        
        return False
    
    def get_queue_size(self) -> float:
        """
        Get current queue size (after leaking).
        
        Returns:
            Number of requests currently in queue
        
        Example:
            >>> bucket = LeakyBucket(capacity=10, leak_rate=2)
            >>> bucket.allow_request()
            >>> bucket.get_queue_size()
            1.0
        """
        self._leak()
        return self.queue_size
    
    def get_expected_latency(self) -> float:
        """
        Calculate expected processing time for a new request.
        
        Returns:
            Seconds until a new request would be processed
        
        Example:
            >>> bucket = LeakyBucket(capacity=10, leak_rate=2)
            >>> # Fill queue with 4 requests
            >>> for _ in range(4):
            ...     bucket.allow_request()
            >>> bucket.get_expected_latency()
            2.0  # 4 requests / 2 per second = 2 seconds
        """
        self._leak()
        # Each request ahead adds 1/leak_rate seconds
        return self.queue_size / self.leak_rate if self.leak_rate > 0 else 0
    
    def get_remaining_capacity(self) -> float:
        """
        Get remaining queue capacity.
        
        Returns:
            Number of additional requests that can be queued
        """
        self._leak()
        return self.capacity - self.queue_size
    
    def __repr__(self) -> str:
        """String representation of the leaky bucket."""
        self._leak()
        return (f"LeakyBucket(capacity={self.capacity}, "
                f"leak_rate={self.leak_rate}, "
                f"queue_size={self.queue_size:.2f})")


class LeakyBucketManager:
    """
    Manages leaky bucket rate limiters for multiple users.
    """
    
    def __init__(self, capacity: int, leak_rate: float):
        """
        Initialize the leaky bucket manager.
        
        Args:
            capacity: Queue capacity for each user
            leak_rate: Leak rate for each user's bucket
        """
        self.capacity = capacity
        self.leak_rate = leak_rate
        self.buckets: Dict[str, LeakyBucket] = {}
    
    def allow_request(self, user_id: str) -> bool:
        """
        Check if a request from the specified user should be allowed.
        
        Args:
            user_id: Unique identifier for the user/client
        
        Returns:
            True if request is allowed, False otherwise
        """
        if user_id not in self.buckets:
            self.buckets[user_id] = LeakyBucket(self.capacity, self.leak_rate)
        
        return self.buckets[user_id].allow_request()
    
    def get_user_queue_size(self, user_id: str) -> float:
        """Get queue size for a specific user."""
        if user_id not in self.buckets:
            return 0.0
        return self.buckets[user_id].get_queue_size()
    
    def get_user_latency(self, user_id: str) -> float:
        """Get expected latency for a specific user."""
        if user_id not in self.buckets:
            return 0.0
        return self.buckets[user_id].get_expected_latency()


class LeakyBucketWithMetrics(LeakyBucket):
    """
    Leaky bucket with metrics tracking.
    """
    
    def __init__(self, capacity: int, leak_rate: float):
        """Initialize leaky bucket with metrics."""
        super().__init__(capacity, leak_rate)
        self.total_requests = 0
        self.rejected_requests = 0
        self.allowed_requests = 0
        self.total_latency = 0.0
    
    def allow_request(self) -> bool:
        """Allow request and track metrics."""
        self.total_requests += 1
        latency = self.get_expected_latency()
        
        allowed = super().allow_request()
        
        if allowed:
            self.allowed_requests += 1
            self.total_latency += latency
        else:
            self.rejected_requests += 1
        
        return allowed
    
    def get_metrics(self) -> Dict[str, any]:
        """
        Get rate limiter metrics.
        
        Returns:
            Dictionary with metrics including latency statistics
        """
        avg_latency = (
            self.total_latency / self.allowed_requests
            if self.allowed_requests > 0
            else 0
        )
        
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
            'current_queue_size': self.get_queue_size(),
            'average_latency': f"{avg_latency:.3f}s",
            'current_latency': f"{self.get_expected_latency():.3f}s",
            'capacity': self.capacity,
            'leak_rate': self.leak_rate
        }


# Example usage
if __name__ == "__main__":
    print("=== Leaky Bucket Rate Limiter Demo ===\n")
    
    # Example 1: Basic usage
    print("Example 1: Basic Queue Behavior")
    bucket = LeakyBucket(capacity=5, leak_rate=1)
    print(f"Created: {bucket}")
    
    print("\nFilling the bucket:")
    for i in range(7):
        allowed = bucket.allow_request()
        status = "✓ ALLOWED" if allowed else "✗ REJECTED"
        print(f"Request {i+1}: {status} (queue size: {bucket.get_queue_size():.2f})")
    
    # Example 2: Leaking demonstration
    print("\n\nExample 2: Leaking Over Time")
    bucket = LeakyBucket(capacity=10, leak_rate=2)
    
    # Fill the bucket
    for _ in range(10):
        bucket.allow_request()
    
    print(f"After filling: queue size = {bucket.get_queue_size():.2f}")
    
    print("Waiting 2 seconds...")
    time.sleep(2)
    
    print(f"After 2 seconds (should leak ~4): queue size = {bucket.get_queue_size():.2f}")
    
    # Can now add more requests
    added = sum(1 for _ in range(5) if bucket.allow_request())
    print(f"Could add {added} more requests")
    
    # Example 3: Latency calculation
    print("\n\nExample 3: Expected Latency")
    bucket = LeakyBucket(capacity=10, leak_rate=2)  # 2 req/sec
    
    for i in range(8):
        bucket.allow_request()
        latency = bucket.get_expected_latency()
        print(f"After {i+1} requests: expected latency = {latency:.2f}s")
    
    # Example 4: Comparison with Token Bucket
    print("\n\nExample 4: Burst Handling Comparison")
    print("Sending 15 instant requests:")
    
    leaky = LeakyBucket(capacity=10, leak_rate=10)
    
    allowed = 0
    rejected = 0
    
    for _ in range(15):
        if leaky.allow_request():
            allowed += 1
        else:
            rejected += 1
    
    print(f"Leaky Bucket: {allowed} allowed (queued), {rejected} rejected")
    print(f"Queue size: {leaky.get_queue_size():.0f} requests")
    print(f"Expected processing time: {leaky.get_expected_latency():.1f} seconds")
    print("(Requests will process at steady 10/sec rate)")
    
    # Example 5: Multi-user management
    print("\n\nExample 5: Multi-User Rate Limiting")
    manager = LeakyBucketManager(capacity=3, leak_rate=1)
    
    users = ["alice", "bob", "alice", "charlie", "alice"]
    for user in users:
        allowed = manager.allow_request(user)
        queue_size = manager.get_user_queue_size(user)
        latency = manager.get_user_latency(user)
        status = "✓" if allowed else "✗"
        print(f"{status} {user}: queue={queue_size:.0f}, latency={latency:.1f}s")
    
    # Example 6: Metrics tracking
    print("\n\nExample 6: Metrics Tracking")
    metrics_bucket = LeakyBucketWithMetrics(capacity=5, leak_rate=2)
    
    # Simulate traffic
    for i in range(10):
        metrics_bucket.allow_request()
        if i % 3 == 0:
            time.sleep(0.5)  # Occasional pause
    
    metrics = metrics_bucket.get_metrics()
    print("Metrics:")
    for key, value in metrics.items():
        print(f"  {key}: {value}")
    
    # Example 7: Steady output demonstration
    print("\n\nExample 7: Steady Output Rate")
    bucket = LeakyBucket(capacity=20, leak_rate=5)  # 5 req/sec
    
    # Burst of 15 requests
    print("Burst: Adding 15 requests instantly")
    for _ in range(15):
        bucket.allow_request()
    
    print(f"Queue size: {bucket.get_queue_size():.0f}")
    print("\nProcessing (leaking) over time:")
    
    for i in range(4):
        time.sleep(1)
        size = bucket.get_queue_size()
        processed = 15 - size
        print(f"After {i+1}s: {size:.0f} remaining, {processed:.0f} processed")
    
    print("\n✓ Demo complete!")


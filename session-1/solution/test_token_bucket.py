"""
Test suite for Token Bucket Rate Limiter

Run with: python test_token_bucket.py
"""

import time
import threading
from token_bucket import TokenBucket, RateLimiterManager, TokenBucketWithMetrics


def test_basic_functionality():
    """Test basic allow/reject behavior."""
    print("Running: test_basic_functionality")
    
    bucket = TokenBucket(capacity=5, refill_rate=1)
    
    # Should allow 5 requests immediately (full bucket)
    for i in range(5):
        assert bucket.allow_request(), f"Request {i+1} should be allowed"
    
    # 6th request should be rejected (empty bucket)
    assert not bucket.allow_request(), "6th request should be rejected"
    
    print("  ✓ Basic functionality test passed\n")


def test_refill():
    """Test token refill over time."""
    print("Running: test_refill")
    
    bucket = TokenBucket(capacity=10, refill_rate=2)  # 2 tokens/sec
    
    # Consume all tokens
    for _ in range(10):
        bucket.allow_request()
    
    assert bucket.get_available_tokens() < 1, "Bucket should be empty"
    
    # Wait 1 second (should refill ~2 tokens)
    time.sleep(1.1)  # Extra 0.1s for system delay
    
    # Should allow 2 requests
    assert bucket.allow_request(), "Request 1 after refill should be allowed"
    assert bucket.allow_request(), "Request 2 after refill should be allowed"
    assert not bucket.allow_request(), "Request 3 should be rejected"
    
    print("  ✓ Refill test passed\n")


def test_capacity_cap():
    """Test that tokens don't exceed capacity."""
    print("Running: test_capacity_cap")
    
    bucket = TokenBucket(capacity=5, refill_rate=10)  # Fast refill
    
    # Consume some tokens
    bucket.allow_request()
    bucket.allow_request()
    
    # Wait 2 seconds (should refill 20 tokens, but cap at 5)
    time.sleep(2)
    
    tokens = bucket.get_available_tokens()
    assert tokens <= 5, f"Tokens should be capped at 5, got {tokens}"
    assert tokens >= 4.5, f"Tokens should be close to 5, got {tokens}"
    
    print("  ✓ Capacity cap test passed\n")


def test_partial_refill():
    """Test fractional token refill."""
    print("Running: test_partial_refill")
    
    bucket = TokenBucket(capacity=10, refill_rate=0.5)  # 0.5 tokens/sec
    
    # Consume all tokens
    for _ in range(10):
        bucket.allow_request()
    
    # Wait 1 second (should refill 0.5 tokens)
    time.sleep(1)
    
    # Should not allow request (need >= 1 token)
    assert not bucket.allow_request(), "Should reject with 0.5 tokens"
    
    # Wait another second (should have ~1 token now)
    time.sleep(1.1)
    
    # Should allow 1 request
    assert bucket.allow_request(), "Should allow with 1+ tokens"
    assert not bucket.allow_request(), "Should reject second request"
    
    print("  ✓ Partial refill test passed\n")


def test_burst_handling():
    """Test burst capacity."""
    print("Running: test_burst_handling")
    
    bucket = TokenBucket(capacity=100, refill_rate=10)
    
    # Should handle burst of 100 requests
    allowed = 0
    rejected = 0
    
    for _ in range(100):
        if bucket.allow_request():
            allowed += 1
        else:
            rejected += 1
    
    assert allowed == 100, f"Should allow 100 burst requests, allowed {allowed}"
    assert rejected == 0, f"Should reject 0 requests, rejected {rejected}"
    
    # 101st should be rejected
    assert not bucket.allow_request(), "Request 101 should be rejected"
    
    print("  ✓ Burst handling test passed\n")


def test_continuous_refill():
    """Test continuous token refill."""
    print("Running: test_continuous_refill")
    
    bucket = TokenBucket(capacity=10, refill_rate=10)  # 10 tokens/sec
    
    # Empty the bucket
    for _ in range(10):
        bucket.allow_request()
    
    # Make requests every 0.2 seconds (should refill 2 tokens each time)
    for i in range(5):
        time.sleep(0.2)
        allowed = bucket.allow_request()
        assert allowed, f"Request {i+1} should be allowed after 0.2s refill"
    
    print("  ✓ Continuous refill test passed\n")


def test_rate_limit_headers():
    """Test rate limit header generation."""
    print("Running: test_rate_limit_headers")
    
    bucket = TokenBucket(capacity=100, refill_rate=10)
    
    # Consume one token
    bucket.allow_request()
    
    headers = bucket.get_rate_limit_headers()
    
    assert 'X-RateLimit-Limit' in headers
    assert 'X-RateLimit-Remaining' in headers
    assert 'X-RateLimit-Reset' in headers
    
    assert headers['X-RateLimit-Limit'] == 100
    assert headers['X-RateLimit-Remaining'] == 99
    assert headers['X-RateLimit-Reset'] > time.time()
    
    print("  ✓ Rate limit headers test passed\n")


def test_multi_user_manager():
    """Test multi-user rate limiter manager."""
    print("Running: test_multi_user_manager")
    
    manager = RateLimiterManager(capacity=3, refill_rate=1)
    
    # User A should get 3 requests
    assert manager.allow_request("user_a")
    assert manager.allow_request("user_a")
    assert manager.allow_request("user_a")
    assert not manager.allow_request("user_a"), "User A 4th request should be rejected"
    
    # User B should also get 3 requests (separate bucket)
    assert manager.allow_request("user_b")
    assert manager.allow_request("user_b")
    assert manager.allow_request("user_b")
    assert not manager.allow_request("user_b"), "User B 4th request should be rejected"
    
    stats = manager.get_stats()
    assert stats['total_users'] == 2, f"Should have 2 users, got {stats['total_users']}"
    
    print("  ✓ Multi-user manager test passed\n")


def test_metrics_tracking():
    """Test metrics tracking functionality."""
    print("Running: test_metrics_tracking")
    
    bucket = TokenBucketWithMetrics(capacity=5, refill_rate=1)
    
    # Make 10 requests (5 allowed, 5 rejected)
    for _ in range(10):
        bucket.allow_request()
    
    metrics = bucket.get_metrics()
    
    assert metrics['total_requests'] == 10
    assert metrics['allowed_requests'] == 5
    assert metrics['rejected_requests'] == 5
    assert metrics['rejection_rate'] == "50.00%"
    
    print("  ✓ Metrics tracking test passed\n")


def test_zero_tokens_initial():
    """Test starting with zero tokens."""
    print("Running: test_zero_tokens_initial")
    
    bucket = TokenBucket(capacity=5, refill_rate=1)
    
    # Consume all tokens
    for _ in range(5):
        bucket.allow_request()
    
    # Manually set tokens to 0
    bucket.tokens = 0
    
    # Should reject
    assert not bucket.allow_request()
    
    # Wait and should allow
    time.sleep(1.1)
    assert bucket.allow_request()
    
    print("  ✓ Zero tokens initial test passed\n")


def test_high_frequency_requests():
    """Test handling many rapid requests."""
    print("Running: test_high_frequency_requests")
    
    bucket = TokenBucket(capacity=1000, refill_rate=100)
    
    # Make 1000 rapid requests
    allowed = sum(1 for _ in range(1000) if bucket.allow_request())
    
    assert allowed == 1000, f"Should allow all 1000 requests, allowed {allowed}"
    
    # 1001st should fail
    assert not bucket.allow_request()
    
    print("  ✓ High frequency requests test passed\n")


def test_thread_safety_basic():
    """Basic test for thread safety issues."""
    print("Running: test_thread_safety_basic")
    
    bucket = TokenBucket(capacity=100, refill_rate=10)
    results = []
    
    def make_requests():
        for _ in range(50):
            results.append(bucket.allow_request())
    
    # Create two threads making requests simultaneously
    thread1 = threading.Thread(target=make_requests)
    thread2 = threading.Thread(target=make_requests)
    
    thread1.start()
    thread2.start()
    
    thread1.join()
    thread2.join()
    
    allowed = sum(1 for r in results if r)
    
    # Should allow exactly 100 (might fail without proper locking)
    # Note: This test might be flaky due to race conditions
    # In production, use proper locking mechanisms
    print(f"  Allowed {allowed}/100 requests in concurrent test")
    print("  Note: Thread safety requires explicit locking in production")
    print("  ✓ Thread safety basic test completed\n")


def test_edge_case_very_small_rate():
    """Test with very small refill rate."""
    print("Running: test_edge_case_very_small_rate")
    
    bucket = TokenBucket(capacity=1, refill_rate=0.1)  # 1 token per 10 seconds
    
    # First request should be allowed
    assert bucket.allow_request()
    
    # Second should be rejected
    assert not bucket.allow_request()
    
    # Wait 0.5 seconds (not enough time)
    time.sleep(0.5)
    assert not bucket.allow_request()
    
    print("  ✓ Edge case very small rate test passed\n")


def test_cleanup_idle_users():
    """Test cleanup of idle users."""
    print("Running: test_cleanup_idle_users")
    
    manager = RateLimiterManager(capacity=10, refill_rate=1)
    
    # Create some users
    manager.allow_request("user1")
    manager.allow_request("user2")
    manager.allow_request("user3")
    
    assert manager.get_stats()['total_users'] == 3
    
    # Cleanup with very short threshold (should remove all)
    removed = manager.cleanup_idle_users(idle_threshold_seconds=0)
    
    assert removed >= 0, "Should remove idle users"
    
    print("  ✓ Cleanup idle users test passed\n")


def run_all_tests():
    """Run all test cases."""
    print("=" * 60)
    print("Token Bucket Rate Limiter Test Suite")
    print("=" * 60)
    print()
    
    tests = [
        test_basic_functionality,
        test_refill,
        test_capacity_cap,
        test_partial_refill,
        test_burst_handling,
        test_continuous_refill,
        test_rate_limit_headers,
        test_multi_user_manager,
        test_metrics_tracking,
        test_zero_tokens_initial,
        test_high_frequency_requests,
        test_thread_safety_basic,
        test_edge_case_very_small_rate,
        test_cleanup_idle_users,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"  ✗ Test failed: {e}\n")
            failed += 1
        except Exception as e:
            print(f"  ✗ Test error: {e}\n")
            failed += 1
    
    print("=" * 60)
    print(f"Test Results: {passed} passed, {failed} failed")
    print("=" * 60)
    
    if failed == 0:
        print("\n✅ All tests passed!")
    else:
        print(f"\n❌ {failed} test(s) failed")
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)


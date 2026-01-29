#!/usr/bin/env python3
"""
Load testing script for semantic memory system.

Tests system performance under concurrent load.

Usage:
    python3 load_test.py --concurrent 10 --requests 100
    python3 load_test.py --store-only  # Only test store operations
    python3 load_test.py --recall-only # Only test recall operations
"""

import argparse
import concurrent.futures
import json
import time
import statistics
from typing import List, Dict, Any
import requests


DAEMON_URL = "http://localhost:8741"


def store_learning(index: int) -> Dict[str, Any]:
    """Store a learning and measure latency."""
    learning = {
        "type": "LOAD_TEST",
        "content": f"Load test learning number {index} with unique timestamp {time.time()}",
        "context": f"Load test batch {index // 10}",
        "confidence": 0.9,
        "session_source": "load-test"
    }

    start = time.time()
    try:
        response = requests.post(
            f"{DAEMON_URL}/store",
            json=learning,
            timeout=10
        )
        latency = time.time() - start

        return {
            "success": response.status_code == 200,
            "latency": latency,
            "status": response.json().get('status', 'unknown') if response.status_code == 200 else 'error',
            "operation": "store"
        }
    except Exception as e:
        return {
            "success": False,
            "latency": time.time() - start,
            "error": str(e),
            "operation": "store"
        }


def recall_memory(query_index: int) -> Dict[str, Any]:
    """Recall memories and measure latency."""
    queries = [
        "database optimization techniques",
        "testing best practices",
        "docker container management",
        "python programming patterns",
        "web security practices",
        "git workflow strategies",
        "API design principles",
        "performance monitoring",
        "deployment automation",
        "error handling patterns"
    ]

    query = queries[query_index % len(queries)]

    start = time.time()
    try:
        response = requests.post(
            f"{DAEMON_URL}/recall",
            json={"query": query, "minSimilarity": 0.3, "maxResults": 5},
            timeout=10
        )
        latency = time.time() - start

        data = response.json() if response.status_code == 200 else {}

        return {
            "success": response.status_code == 200,
            "latency": latency,
            "count": data.get('count', 0),
            "operation": "recall"
        }
    except Exception as e:
        return {
            "success": False,
            "latency": time.time() - start,
            "error": str(e),
            "operation": "recall"
        }


def run_load_test(
    concurrent: int,
    total_requests: int,
    store_only: bool = False,
    recall_only: bool = False
) -> Dict[str, Any]:
    """Run load test with specified parameters."""
    print(f"\n{'='*70}")
    print(f"  Load Test Configuration")
    print(f"{'='*70}")
    print(f"Concurrent workers: {concurrent}")
    print(f"Total requests: {total_requests}")
    print(f"Operation: {'Store only' if store_only else 'Recall only' if recall_only else 'Mixed'}")
    print(f"{'='*70}\n")

    # Check if daemon is running
    try:
        response = requests.get(f"{DAEMON_URL}/health", timeout=2)
        if response.status_code != 200:
            print("❌ Daemon not healthy")
            return None
    except:
        print("❌ Daemon not running")
        return None

    print("✅ Daemon is running")
    print(f"\nStarting load test...\n")

    results = []
    start_time = time.time()

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrent) as executor:
        futures = []

        for i in range(total_requests):
            if store_only:
                future = executor.submit(store_learning, i)
            elif recall_only:
                future = executor.submit(recall_memory, i)
            else:
                # Mix of operations
                if i % 2 == 0:
                    future = executor.submit(store_learning, i)
                else:
                    future = executor.submit(recall_memory, i)

            futures.append(future)

        # Collect results with progress
        completed = 0
        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            results.append(result)
            completed += 1

            if completed % 10 == 0 or completed == total_requests:
                print(f"Progress: {completed}/{total_requests} ({100*completed//total_requests}%)")

    total_time = time.time() - start_time

    return analyze_results(results, total_time)


def analyze_results(results: List[Dict[str, Any]], total_time: float) -> Dict[str, Any]:
    """Analyze load test results."""
    print(f"\n{'='*70}")
    print(f"  Load Test Results")
    print(f"{'='*70}\n")

    # Overall metrics
    total_requests = len(results)
    successful = sum(1 for r in results if r['success'])
    failed = total_requests - successful

    print(f"Total requests: {total_requests}")
    print(f"Successful: {successful} ({100*successful//total_requests}%)")
    print(f"Failed: {failed}")
    print(f"Total time: {total_time:.2f}s")
    print(f"Throughput: {total_requests/total_time:.2f} req/s\n")

    # Latency metrics
    latencies = [r['latency'] for r in results if r['success']]

    if latencies:
        print(f"Latency Statistics:")
        print(f"  Mean: {statistics.mean(latencies):.3f}s")
        print(f"  Median: {statistics.median(latencies):.3f}s")
        print(f"  Min: {min(latencies):.3f}s")
        print(f"  Max: {max(latencies):.3f}s")
        print(f"  StdDev: {statistics.stdev(latencies):.3f}s" if len(latencies) > 1 else "  StdDev: N/A")

        # Percentiles
        sorted_latencies = sorted(latencies)
        p50 = sorted_latencies[len(sorted_latencies) // 2]
        p90 = sorted_latencies[int(len(sorted_latencies) * 0.9)]
        p95 = sorted_latencies[int(len(sorted_latencies) * 0.95)]
        p99 = sorted_latencies[int(len(sorted_latencies) * 0.99)]

        print(f"\nPercentiles:")
        print(f"  P50: {p50:.3f}s")
        print(f"  P90: {p90:.3f}s")
        print(f"  P95: {p95:.3f}s")
        print(f"  P99: {p99:.3f}s")

    # Operation breakdown
    store_results = [r for r in results if r['operation'] == 'store']
    recall_results = [r for r in results if r['operation'] == 'recall']

    if store_results:
        print(f"\nStore Operations:")
        print(f"  Total: {len(store_results)}")
        print(f"  Successful: {sum(1 for r in store_results if r['success'])}")
        store_latencies = [r['latency'] for r in store_results if r['success']]
        if store_latencies:
            print(f"  Mean latency: {statistics.mean(store_latencies):.3f}s")

        # Store status breakdown
        statuses = {}
        for r in store_results:
            if r['success']:
                status = r.get('status', 'unknown')
                statuses[status] = statuses.get(status, 0) + 1

        if statuses:
            print(f"  Status breakdown:")
            for status, count in statuses.items():
                print(f"    {status}: {count}")

    if recall_results:
        print(f"\nRecall Operations:")
        print(f"  Total: {len(recall_results)}")
        print(f"  Successful: {sum(1 for r in recall_results if r['success'])}")
        recall_latencies = [r['latency'] for r in recall_results if r['success']]
        if recall_latencies:
            print(f"  Mean latency: {statistics.mean(recall_latencies):.3f}s")

        # Average results returned
        counts = [r.get('count', 0) for r in recall_results if r['success']]
        if counts:
            print(f"  Avg results returned: {statistics.mean(counts):.1f}")

    # Errors
    errors = [r for r in results if not r['success']]
    if errors:
        print(f"\nErrors:")
        error_types = {}
        for r in errors:
            error = r.get('error', 'unknown')
            error_types[error] = error_types.get(error, 0) + 1

        for error, count in sorted(error_types.items(), key=lambda x: x[1], reverse=True):
            print(f"  {error}: {count}")

    print(f"\n{'='*70}\n")

    # Assessment
    success_rate = 100 * successful / total_requests
    avg_latency = statistics.mean(latencies) if latencies else 0

    print("Assessment:")
    if success_rate == 100 and avg_latency < 2.0:
        print("  ✅ Excellent - System handles load well")
    elif success_rate >= 95 and avg_latency < 3.0:
        print("  ✅ Good - System performs adequately under load")
    elif success_rate >= 90 and avg_latency < 5.0:
        print("  ⚠️  Acceptable - Some performance degradation")
    else:
        print("  ❌ Poor - System struggles under load")
        print("\nRecommendations:")
        if success_rate < 90:
            print("  - Investigate error causes")
            print("  - Check daemon logs")
        if avg_latency > 3.0:
            print("  - Consider optimizing embedding operations")
            print("  - Check Ollama performance")
            print("  - Consider caching strategies")

    print()

    return {
        "total_requests": total_requests,
        "successful": successful,
        "failed": failed,
        "total_time": total_time,
        "throughput": total_requests / total_time,
        "latencies": latencies,
        "success_rate": success_rate
    }


def main():
    parser = argparse.ArgumentParser(description="Load test semantic memory system")
    parser.add_argument(
        "--concurrent",
        type=int,
        default=5,
        help="Number of concurrent workers (default: 5)"
    )
    parser.add_argument(
        "--requests",
        type=int,
        default=50,
        help="Total number of requests (default: 50)"
    )
    parser.add_argument(
        "--store-only",
        action="store_true",
        help="Only test store operations"
    )
    parser.add_argument(
        "--recall-only",
        action="store_true",
        help="Only test recall operations"
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Quick test (10 concurrent, 20 requests)"
    )

    args = parser.parse_args()

    if args.quick:
        concurrent = 10
        requests = 20
    else:
        concurrent = args.concurrent
        requests = args.requests

    if args.store_only and args.recall_only:
        print("Error: Cannot specify both --store-only and --recall-only")
        return

    run_load_test(
        concurrent=concurrent,
        total_requests=requests,
        store_only=args.store_only,
        recall_only=args.recall_only
    )


if __name__ == '__main__':
    main()

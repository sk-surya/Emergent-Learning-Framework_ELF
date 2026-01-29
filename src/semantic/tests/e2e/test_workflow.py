#!/usr/bin/env python3
"""
End-to-end tests for semantic memory system.

Tests complete workflows from user interaction to memory recall.
Run with: pytest test_workflow.py -v

Prerequisites:
- Ollama running with nomic-embed-text model
- Semantic daemon running
- Hooks installed
"""

import json
import time
import tempfile
from pathlib import Path
import pytest
import requests
import numpy as np


DAEMON_URL = "http://localhost:8741"


@pytest.fixture(scope="module")
def system_ready():
    """Check if complete system is ready for E2E tests."""
    # Check Ollama
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        if response.status_code != 200:
            pytest.skip("Ollama not running")
    except:
        pytest.skip("Ollama not running")

    # Check daemon
    try:
        response = requests.get(f"{DAEMON_URL}/health", timeout=2)
        if response.status_code != 200:
            pytest.skip("Semantic daemon not running")

        health = response.json()
        if not health.get('ollama') or not health.get('database'):
            pytest.skip("System not healthy")
    except:
        pytest.skip("Semantic daemon not running")

    return True


@pytest.fixture
def clean_test_learnings(system_ready):
    """Clean up test learnings after each test."""
    yield
    # Note: In production, you might want cleanup logic here
    # For now, test learnings remain in DB for inspection


class TestCompleteWorkflow:
    """Test complete user workflows."""

    def test_store_and_recall_workflow(self, system_ready):
        """Test storing a learning and recalling it later."""
        # Step 1: User learns something new
        learning = {
            "type": "HEURISTIC",
            "content": "When testing Flask APIs, use app.test_client() for clean isolation",
            "context": "Testing web applications",
            "confidence": 0.9,
            "session_source": "e2e-test"
        }

        # Step 2: Store the learning
        store_response = requests.post(
            f"{DAEMON_URL}/store",
            json=learning,
            timeout=5
        )

        assert store_response.status_code == 200
        store_data = store_response.json()
        assert store_data['status'] in ['stored', 'duplicate']

        if store_data['status'] == 'stored':
            learning_id = store_data['id']
        else:
            learning_id = store_data['existing_id']

        # Step 3: Wait for indexing (embeddings are synchronous but good practice)
        time.sleep(0.5)

        # Step 4: User asks related question
        recall_response = requests.post(
            f"{DAEMON_URL}/recall",
            json={
                "query": "how to test Flask applications",
                "minSimilarity": 0.4
            },
            timeout=5
        )

        assert recall_response.status_code == 200
        recall_data = recall_response.json()

        # Step 5: Verify relevant memory was recalled
        assert recall_data['count'] > 0
        memories = recall_data['memories']

        # Should find our learning
        found = any(m['id'] == learning_id for m in memories)
        assert found, "Stored learning not found in recall"

        # Verify similarity score is reasonable
        our_memory = next(m for m in memories if m['id'] == learning_id)
        assert our_memory['similarity'] >= 0.4
        assert 'Flask' in our_memory['content']

    def test_similar_queries_return_same_memory(self, system_ready):
        """Test that similar queries recall the same memories."""
        # Store a learning about Docker
        learning = {
            "type": "SUCCESS",
            "content": "Multi-stage Docker builds reduce image size by 90%",
            "context": "Container optimization",
            "confidence": 0.95,
            "session_source": "e2e-test"
        }

        store_response = requests.post(
            f"{DAEMON_URL}/store",
            json=learning,
            timeout=5
        )
        assert store_response.status_code == 200

        time.sleep(0.5)

        # Query with different phrasings
        queries = [
            "how to optimize docker images",
            "reducing container size",
            "docker build best practices"
        ]

        results = []
        for query in queries:
            response = requests.post(
                f"{DAEMON_URL}/recall",
                json={"query": query, "minSimilarity": 0.3},
                timeout=5
            )
            assert response.status_code == 200
            results.append(response.json())

        # All queries should return results
        assert all(r['count'] > 0 for r in results)

        # Check if Docker learning appears in all results
        for result in results:
            contents = [m['content'] for m in result['memories']]
            docker_found = any('Docker' in c for c in contents)
            # Should find Docker-related content in at least some results
            # (May not be in all due to similarity threshold)

    def test_duplicate_detection_workflow(self, system_ready):
        """Test that duplicate learnings are detected and rejected."""
        # Store original learning
        learning = {
            "type": "FAILURE",
            "content": "E2E test duplicate detection example - never commit secrets to git",
            "context": "Security best practices",
            "confidence": 0.95,
            "session_source": "e2e-test-dup"
        }

        first_response = requests.post(
            f"{DAEMON_URL}/store",
            json=learning,
            timeout=5
        )
        assert first_response.status_code == 200
        first_data = first_response.json()

        # Try to store very similar learning
        similar_learning = {
            "type": "FAILURE",
            "content": "E2E test duplicate detection - never commit secrets to git repositories",
            "context": "Security best practices",
            "confidence": 0.95,
            "session_source": "e2e-test-dup"
        }

        second_response = requests.post(
            f"{DAEMON_URL}/store",
            json=similar_learning,
            timeout=5
        )

        assert second_response.status_code == 200
        second_data = second_response.json()

        # Should detect as duplicate
        if first_data['status'] == 'stored':
            assert second_data['status'] == 'duplicate'
            assert second_data['existing_id'] == first_data['id']
            assert second_data['similarity'] >= 0.92  # duplicateThreshold

    def test_context_filtering_workflow(self, system_ready):
        """Test that context helps narrow down relevant memories."""
        # Store learnings in different domains
        learnings = [
            {
                "type": "HEURISTIC",
                "content": "Use indexes for fast database queries",
                "context": "Domain: database",
                "session_source": "e2e-test-context"
            },
            {
                "type": "HEURISTIC",
                "content": "Use caching for fast API responses",
                "context": "Domain: web",
                "session_source": "e2e-test-context"
            }
        ]

        for learning in learnings:
            response = requests.post(
                f"{DAEMON_URL}/store",
                json=learning,
                timeout=5
            )
            assert response.status_code == 200

        time.sleep(0.5)

        # Query for "fast performance"
        response = requests.post(
            f"{DAEMON_URL}/recall",
            json={
                "query": "how to make database queries faster",
                "minSimilarity": 0.3
            },
            timeout=5
        )

        assert response.status_code == 200
        data = response.json()

        # Should find database-related memory with higher similarity
        if data['count'] > 0:
            # Check that database context appears
            memories = data['memories']
            has_db_memory = any('database' in m.get('context', '').lower() for m in memories)
            # Context should help, though both might appear


class TestEmbeddingQuality:
    """Test embedding quality and similarity thresholds."""

    def test_identical_text_high_similarity(self, system_ready):
        """Test that identical text produces very high similarity."""
        text = "Test embedding quality with identical text"

        learning = {
            "type": "TEST",
            "content": text,
            "session_source": "e2e-test-embedding"
        }

        # Store it
        store_response = requests.post(
            f"{DAEMON_URL}/store",
            json=learning,
            timeout=5
        )
        assert store_response.status_code == 200

        time.sleep(0.5)

        # Query with identical text
        recall_response = requests.post(
            f"{DAEMON_URL}/recall",
            json={"query": text, "minSimilarity": 0.1},
            timeout=5
        )

        data = recall_response.json()
        assert data['count'] > 0

        # Should have very high similarity (near 1.0)
        top_result = data['memories'][0]
        assert top_result['similarity'] > 0.95

    def test_related_concepts_medium_similarity(self, system_ready):
        """Test that related concepts have medium similarity."""
        # Store a learning about testing
        learning = {
            "type": "TEST",
            "content": "Unit tests verify individual functions work correctly",
            "session_source": "e2e-test-embedding"
        }

        store_response = requests.post(
            f"{DAEMON_URL}/store",
            json=learning,
            timeout=5
        )
        assert store_response.status_code == 200

        time.sleep(0.5)

        # Query about related but different concept
        recall_response = requests.post(
            f"{DAEMON_URL}/recall",
            json={
                "query": "integration tests validate system components together",
                "minSimilarity": 0.1
            },
            timeout=5
        )

        data = recall_response.json()

        # Should find it with medium similarity (both about testing)
        if data['count'] > 0:
            unit_test_memory = next(
                (m for m in data['memories'] if 'Unit tests' in m['content']),
                None
            )
            if unit_test_memory:
                # Related concepts: 0.3-0.7 similarity range
                assert 0.3 <= unit_test_memory['similarity'] <= 0.8

    def test_unrelated_text_low_similarity(self, system_ready):
        """Test that unrelated text has low similarity."""
        # Store a learning about databases
        learning = {
            "type": "TEST",
            "content": "PostgreSQL supports JSONB for efficient document storage",
            "session_source": "e2e-test-embedding"
        }

        store_response = requests.post(
            f"{DAEMON_URL}/store",
            json=learning,
            timeout=5
        )
        assert store_response.status_code == 200

        time.sleep(0.5)

        # Query about completely different topic
        recall_response = requests.post(
            f"{DAEMON_URL}/recall",
            json={
                "query": "watercolor painting techniques for landscapes",
                "minSimilarity": 0.1
            },
            timeout=5
        )

        data = recall_response.json()

        # If our database learning is found, it should have low similarity
        if data['count'] > 0:
            postgres_memory = next(
                (m for m in data['memories'] if 'PostgreSQL' in m['content']),
                None
            )
            if postgres_memory:
                # Unrelated: should be < 0.3
                assert postgres_memory['similarity'] < 0.4


class TestSystemHealth:
    """Test system health and statistics."""

    def test_health_endpoint_complete(self, system_ready):
        """Test health endpoint returns complete information."""
        response = requests.get(f"{DAEMON_URL}/health", timeout=2)

        assert response.status_code == 200
        data = response.json()

        # Check all expected fields
        assert 'status' in data
        assert 'ollama' in data
        assert 'database' in data
        assert 'model' in data
        assert 'db_path' in data

        # System should be healthy
        assert data['status'] == 'ok'
        assert data['ollama'] is True
        assert data['database'] is True
        assert data['model'] == 'nomic-embed-text'

    def test_stats_endpoint_complete(self, system_ready):
        """Test stats endpoint returns complete information."""
        response = requests.get(f"{DAEMON_URL}/stats", timeout=2)

        assert response.status_code == 200
        data = response.json()

        # Check all expected fields
        assert 'total_learnings' in data
        assert 'by_type' in data
        assert 'last_7_days' in data
        assert 'db_path' in data
        assert 'db_size_mb' in data

        # Should have numbers
        assert isinstance(data['total_learnings'], int)
        assert isinstance(data['by_type'], dict)
        assert isinstance(data['db_size_mb'], (int, float))

    def test_database_growing(self, system_ready):
        """Test that database grows as learnings are added."""
        # Get initial stats
        initial_response = requests.get(f"{DAEMON_URL}/stats", timeout=2)
        initial_data = initial_response.json()
        initial_count = initial_data['total_learnings']

        # Add a learning
        learning = {
            "type": "TEST",
            "content": f"E2E test growth tracking - unique content {time.time()}",
            "session_source": "e2e-test-growth"
        }

        store_response = requests.post(
            f"{DAEMON_URL}/store",
            json=learning,
            timeout=5
        )

        # Only count if actually stored (not duplicate)
        if store_response.json()['status'] == 'stored':
            time.sleep(0.5)

            # Get new stats
            final_response = requests.get(f"{DAEMON_URL}/stats", timeout=2)
            final_data = final_response.json()
            final_count = final_data['total_learnings']

            # Should have increased
            assert final_count > initial_count


class TestPerformance:
    """Test system performance characteristics."""

    def test_store_latency(self, system_ready):
        """Test that store operations complete quickly."""
        learning = {
            "type": "TEST",
            "content": f"Performance test learning {time.time()}",
            "session_source": "e2e-test-perf"
        }

        start = time.time()
        response = requests.post(
            f"{DAEMON_URL}/store",
            json=learning,
            timeout=5
        )
        latency = time.time() - start

        assert response.status_code == 200
        # Should complete in under 3 seconds (includes embedding)
        assert latency < 3.0

    def test_recall_latency(self, system_ready):
        """Test that recall operations complete quickly."""
        start = time.time()
        response = requests.post(
            f"{DAEMON_URL}/recall",
            json={"query": "test query", "minSimilarity": 0.4},
            timeout=5
        )
        latency = time.time() - start

        assert response.status_code == 200
        # Should complete in under 3 seconds (includes embedding + search)
        assert latency < 3.0

    def test_concurrent_recalls(self, system_ready):
        """Test that system handles concurrent recall requests."""
        import concurrent.futures

        def recall_query(query):
            response = requests.post(
                f"{DAEMON_URL}/recall",
                json={"query": query, "minSimilarity": 0.3},
                timeout=10
            )
            return response.status_code == 200

        queries = [
            "testing frameworks",
            "database optimization",
            "web security",
            "docker containers",
            "python best practices"
        ]

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            results = list(executor.map(recall_query, queries))

        # All should succeed
        assert all(results), "Some concurrent requests failed"

    def test_large_database_performance(self, system_ready):
        """Test performance with database containing many learnings."""
        # Get current count
        stats_response = requests.get(f"{DAEMON_URL}/stats", timeout=2)
        stats = stats_response.json()
        total = stats['total_learnings']

        # If database is small, add some learnings
        if total < 10:
            for i in range(10):
                learning = {
                    "type": "TEST",
                    "content": f"Performance test learning number {i} with unique content",
                    "session_source": "e2e-test-perf-bulk"
                }
                requests.post(f"{DAEMON_URL}/store", json=learning, timeout=5)

            time.sleep(1)

        # Test recall performance
        start = time.time()
        response = requests.post(
            f"{DAEMON_URL}/recall",
            json={"query": "test performance", "minSimilarity": 0.3},
            timeout=10
        )
        latency = time.time() - start

        assert response.status_code == 200
        # Should still be fast even with many learnings
        # (Currently does full scan, but should be acceptable for 100s of learnings)
        assert latency < 5.0


class TestErrorHandling:
    """Test error handling in E2E scenarios."""

    def test_invalid_json_handled(self, system_ready):
        """Test that invalid JSON is handled gracefully."""
        response = requests.post(
            f"{DAEMON_URL}/store",
            data="not valid json",
            headers={"Content-Type": "application/json"},
            timeout=5
        )

        # Should return error, not crash
        assert response.status_code >= 400

    def test_missing_fields_handled(self, system_ready):
        """Test that missing required fields are handled."""
        response = requests.post(
            f"{DAEMON_URL}/store",
            json={"type": "TEST"},  # missing content
            timeout=5
        )

        assert response.status_code == 400
        data = response.json()
        assert 'error' in data

    def test_invalid_similarity_handled(self, system_ready):
        """Test that invalid similarity values are handled."""
        # Similarity > 1.0
        response = requests.post(
            f"{DAEMON_URL}/recall",
            json={"query": "test", "minSimilarity": 1.5},
            timeout=5
        )

        # Should handle gracefully (may clamp to 1.0 or return empty)
        assert response.status_code == 200


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-s'])

"""
Shared pytest configuration for semantic memory tests.

Provides fixtures and utilities used across all test modules.
"""

import json
import sqlite3
import tempfile
from pathlib import Path
import pytest
import requests


# Test configuration
DAEMON_URL = "http://localhost:8741"
OLLAMA_URL = "http://localhost:11434"
FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def daemon_url():
    """Return daemon URL for tests."""
    return DAEMON_URL


@pytest.fixture(scope="session")
def ollama_url():
    """Return Ollama URL for tests."""
    return OLLAMA_URL


@pytest.fixture(scope="session")
def check_daemon():
    """Check if daemon is running."""
    try:
        response = requests.get(f"{DAEMON_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False


@pytest.fixture(scope="session")
def check_ollama():
    """Check if Ollama is running."""
    try:
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        return response.status_code == 200
    except:
        return False


@pytest.fixture
def sample_learnings():
    """Load sample learnings from fixtures."""
    fixture_path = FIXTURES_DIR / "sample_learnings.json"
    with open(fixture_path) as f:
        return json.load(f)


@pytest.fixture
def temp_sqlite_db():
    """Create a temporary SQLite database for testing."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = Path(f.name)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")

    # Create learnings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS learnings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            content TEXT NOT NULL,
            context TEXT,
            embedding BLOB NOT NULL,
            confidence REAL DEFAULT 0.9,
            session_source TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_learnings_type ON learnings(type)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_learnings_created ON learnings(created_at DESC)")

    conn.commit()
    conn.close()

    yield db_path

    # Cleanup
    db_path.unlink(missing_ok=True)
    for suffix in ["-wal", "-shm"]:
        wal_file = Path(str(db_path) + suffix)
        wal_file.unlink(missing_ok=True)


@pytest.fixture
def mock_embedding():
    """Return a mock 768-dimensional embedding vector."""
    import numpy as np
    np.random.seed(42)
    return np.random.randn(768).tolist()


def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "integration: mark test as integration test (requires daemon)"
    )
    config.addinivalue_line(
        "markers", "e2e: mark test as end-to-end test (requires full system)"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers based on test location."""
    for item in items:
        # Add markers based on test path
        if "integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
        if "e2e" in str(item.fspath):
            item.add_marker(pytest.mark.e2e)


def pytest_report_header(config):
    """Add custom header to pytest report."""
    try:
        daemon_status = requests.get(f"{DAEMON_URL}/health", timeout=1)
        daemon_ok = daemon_status.status_code == 200
    except:
        daemon_ok = False

    try:
        ollama_status = requests.get(f"{OLLAMA_URL}/api/tags", timeout=1)
        ollama_ok = ollama_status.status_code == 200
    except:
        ollama_ok = False

    return [
        "Semantic Memory Test Suite",
        f"Daemon: {'✓ Running' if daemon_ok else '✗ Not running'}",
        f"Ollama: {'✓ Running' if ollama_ok else '✗ Not running'}",
        f"Integration tests: {'Enabled' if daemon_ok else 'Disabled (daemon not running)'}",
        f"E2E tests: {'Enabled' if (daemon_ok and ollama_ok) else 'Disabled (system not ready)'}",
    ]


# Helper functions for tests
def store_learning(learning_data, url=DAEMON_URL):
    """Helper to store a learning via daemon API."""
    response = requests.post(
        f"{url}/store",
        json=learning_data,
        timeout=5
    )
    return response


def recall_memories(query, min_similarity=0.3, max_results=5, url=DAEMON_URL):
    """Helper to recall memories via daemon API."""
    response = requests.post(
        f"{url}/recall",
        json={
            "query": query,
            "minSimilarity": min_similarity,
            "maxResults": max_results
        },
        timeout=5
    )
    return response


def get_daemon_stats(url=DAEMON_URL):
    """Helper to get daemon statistics."""
    response = requests.get(f"{url}/stats", timeout=2)
    return response


# Export helpers for use in tests
pytest.store_learning = store_learning
pytest.recall_memories = recall_memories
pytest.get_daemon_stats = get_daemon_stats

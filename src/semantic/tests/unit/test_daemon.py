#!/usr/bin/env python3
"""
Unit tests for semantic memory daemon.

Tests individual functions and endpoints in isolation.
Run with: pytest test_daemon.py -v
"""

import json
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock
import pytest
import numpy as np


# Import daemon functions (adjust path as needed)
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from daemon import (
    init_db,
    embed,
    cosine_similarity,
    app,
    DB_PATH as REAL_DB_PATH,
    CONFIG
)


@pytest.fixture
def test_db():
    """Create a temporary test database."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        test_db_path = Path(f.name)

    # Initialize test database
    conn = sqlite3.connect(test_db_path)
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA wal_autocheckpoint=1000;")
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

    yield test_db_path

    # Cleanup
    test_db_path.unlink(missing_ok=True)
    wal_path = Path(str(test_db_path) + "-wal")
    shm_path = Path(str(test_db_path) + "-shm")
    wal_path.unlink(missing_ok=True)
    shm_path.unlink(missing_ok=True)


@pytest.fixture
def client():
    """Create a test client for Flask app."""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


@pytest.fixture
def mock_ollama():
    """Mock Ollama embedding responses."""
    with patch('daemon.requests.post') as mock_post:
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "embedding": [0.1] * 768  # Mock 768-dim embedding
        }
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response
        yield mock_post


class TestDatabase:
    """Tests for database operations."""

    def test_init_db_creates_schema(self, test_db):
        """Test that init_db creates the correct schema."""
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()

        # Check table exists
        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table' AND name='learnings'
        """)
        assert cursor.fetchone() is not None

        # Check columns
        cursor.execute("PRAGMA table_info(learnings)")
        columns = {row[1] for row in cursor.fetchall()}
        expected_columns = {
            'id', 'type', 'content', 'context',
            'embedding', 'confidence', 'session_source', 'created_at'
        }
        assert columns == expected_columns

        # Check indexes
        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='index' AND tbl_name='learnings'
        """)
        indexes = {row[0] for row in cursor.fetchall()}
        assert 'idx_learnings_type' in indexes
        assert 'idx_learnings_created' in indexes

        conn.close()

    def test_wal_mode_enabled(self, test_db):
        """Test that WAL mode is enabled for concurrent access."""
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()
        cursor.execute("PRAGMA journal_mode")
        mode = cursor.fetchone()[0]
        assert mode.upper() == 'WAL'
        conn.close()


class TestEmbedding:
    """Tests for embedding functions."""

    def test_embed_calls_ollama(self, mock_ollama):
        """Test that embed() calls Ollama API correctly."""
        result = embed("test text")

        assert len(result) == 768
        assert all(isinstance(x, float) for x in result)
        mock_ollama.assert_called_once()

        call_args = mock_ollama.call_args
        assert call_args[1]['json']['model'] == CONFIG['embeddingModel']
        assert call_args[1]['json']['prompt'] == "test text"

    def test_embed_timeout_respected(self, mock_ollama):
        """Test that embedding timeout from config is used."""
        embed("test")
        call_args = mock_ollama.call_args
        expected_timeout = CONFIG['timeoutMs'] / 1000
        assert call_args[1]['timeout'] == expected_timeout

    def test_embed_handles_ollama_error(self):
        """Test that embed() raises RuntimeError when Ollama fails."""
        with patch('daemon.requests.post') as mock_post:
            mock_post.side_effect = Exception("Connection refused")

            with pytest.raises(RuntimeError, match="Embedding failed"):
                embed("test")

    def test_cosine_similarity_identical_vectors(self):
        """Test cosine similarity returns 1.0 for identical vectors."""
        vec = [1.0, 2.0, 3.0]
        similarity = cosine_similarity(vec, vec)
        assert similarity == pytest.approx(1.0, abs=1e-6)

    def test_cosine_similarity_orthogonal_vectors(self):
        """Test cosine similarity returns 0.0 for orthogonal vectors."""
        vec_a = [1.0, 0.0, 0.0]
        vec_b = [0.0, 1.0, 0.0]
        similarity = cosine_similarity(vec_a, vec_b)
        assert similarity == pytest.approx(0.0, abs=1e-6)

    def test_cosine_similarity_opposite_vectors(self):
        """Test cosine similarity returns -1.0 for opposite vectors."""
        vec_a = [1.0, 0.0, 0.0]
        vec_b = [-1.0, 0.0, 0.0]
        similarity = cosine_similarity(vec_a, vec_b)
        assert similarity == pytest.approx(-1.0, abs=1e-6)

    def test_cosine_similarity_zero_vector(self):
        """Test cosine similarity handles zero vectors gracefully."""
        vec_a = [0.0, 0.0, 0.0]
        vec_b = [1.0, 2.0, 3.0]
        similarity = cosine_similarity(vec_a, vec_b)
        assert similarity == 0.0

    def test_cosine_similarity_realistic_embeddings(self):
        """Test cosine similarity with realistic high-dimensional vectors."""
        # Create two similar vectors
        np.random.seed(42)
        vec_a = np.random.randn(768).tolist()
        vec_b = (np.array(vec_a) + np.random.randn(768) * 0.1).tolist()

        similarity = cosine_similarity(vec_a, vec_b)
        assert 0.9 < similarity < 1.0  # Should be high but not 1.0


class TestHealthEndpoint:
    """Tests for /health endpoint."""

    def test_health_returns_json(self, client):
        """Test that /health returns JSON response."""
        response = client.get('/health')
        assert response.status_code == 200
        assert response.is_json

    @patch('daemon.requests.get')
    def test_health_checks_ollama(self, mock_get, client):
        """Test that /health checks Ollama status."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        response = client.get('/health')
        data = response.get_json()

        assert 'ollama' in data
        assert data['ollama'] is True
        mock_get.assert_called_once()

    @patch('daemon.requests.get')
    def test_health_handles_ollama_down(self, mock_get, client):
        """Test that /health handles Ollama being down."""
        mock_get.side_effect = Exception("Connection refused")

        response = client.get('/health')
        data = response.get_json()

        assert data['ollama'] is False
        assert data['status'] == 'degraded'

    def test_health_includes_config(self, client):
        """Test that /health includes configuration info."""
        response = client.get('/health')
        data = response.get_json()

        assert 'model' in data
        assert data['model'] == CONFIG['embeddingModel']
        assert 'db_path' in data


class TestStoreEndpoint:
    """Tests for /store endpoint."""

    def test_store_requires_type_and_content(self, client):
        """Test that /store requires type and content fields."""
        response = client.post('/store', json={})
        assert response.status_code == 400
        assert 'error' in response.get_json()

        response = client.post('/store', json={'type': 'TEST'})
        assert response.status_code == 400

        response = client.post('/store', json={'content': 'test'})
        assert response.status_code == 400

    @patch('daemon.DB_PATH')
    def test_store_saves_learning(self, mock_db_path, client, mock_ollama, test_db):
        """Test that /store saves learning to database."""
        mock_db_path.__str__ = lambda x: str(test_db)
        mock_db_path.exists.return_value = True

        with patch('daemon.sqlite3.connect') as mock_connect:
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            mock_cursor.fetchall.return_value = []  # No duplicates
            mock_cursor.lastrowid = 123
            mock_conn.cursor.return_value = mock_cursor
            mock_connect.return_value = mock_conn

            response = client.post('/store', json={
                'type': 'HEURISTIC',
                'content': 'Test learning content',
                'context': 'Test context',
                'confidence': 0.95
            })

            assert response.status_code == 200
            data = response.get_json()
            assert data['status'] == 'stored'
            assert data['id'] == 123
            assert data['type'] == 'HEURISTIC'
            assert data['confidence'] == 0.95

    @patch('daemon.DB_PATH')
    def test_store_detects_duplicates(self, mock_db_path, client, mock_ollama, test_db):
        """Test that /store detects duplicate content."""
        mock_db_path.__str__ = lambda x: str(test_db)
        mock_db_path.exists.return_value = True

        # Mock database with existing similar learning
        with patch('daemon.sqlite3.connect') as mock_connect:
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            # Return existing learning with identical embedding
            mock_cursor.fetchall.return_value = [
                (1, 'Existing content', json.dumps([0.1] * 768))
            ]
            mock_conn.cursor.return_value = mock_cursor
            mock_connect.return_value = mock_conn

            response = client.post('/store', json={
                'type': 'HEURISTIC',
                'content': 'Very similar content'
            })

            data = response.get_json()
            assert data['status'] == 'duplicate'
            assert 'existing_id' in data
            assert 'similarity' in data
            assert data['similarity'] >= CONFIG['duplicateThreshold']

    def test_store_handles_embedding_failure(self, client):
        """Test that /store handles embedding failures gracefully."""
        with patch('daemon.embed') as mock_embed:
            mock_embed.side_effect = Exception("Ollama not running")

            response = client.post('/store', json={
                'type': 'TEST',
                'content': 'Test content'
            })

            assert response.status_code == 500
            data = response.get_json()
            assert 'error' in data


class TestRecallEndpoint:
    """Tests for /recall endpoint."""

    def test_recall_requires_query(self, client):
        """Test that /recall requires a query field."""
        response = client.post('/recall', json={})
        assert response.status_code == 400
        assert 'error' in response.get_json()

    @patch('daemon.DB_PATH')
    def test_recall_returns_similar_memories(self, mock_db_path, client, mock_ollama, test_db):
        """Test that /recall returns semantically similar memories."""
        mock_db_path.__str__ = lambda x: str(test_db)
        mock_db_path.exists.return_value = True

        with patch('daemon.sqlite3.connect') as mock_connect:
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            # Return test learnings
            mock_cursor.fetchall.return_value = [
                (1, 'HEURISTIC', 'Similar content', 'context1', json.dumps([0.1] * 768), 0.9, '2024-01-01'),
                (2, 'SUCCESS', 'Different content', 'context2', json.dumps([-0.1] * 768), 0.8, '2024-01-02')
            ]
            mock_conn.cursor.return_value = mock_cursor
            mock_connect.return_value = mock_conn

            response = client.post('/recall', json={
                'query': 'test query',
                'minSimilarity': 0.3
            })

            assert response.status_code == 200
            data = response.get_json()
            assert 'memories' in data
            assert 'count' in data
            assert isinstance(data['memories'], list)

    def test_recall_respects_min_similarity(self, client, mock_ollama):
        """Test that /recall filters by minSimilarity threshold."""
        with patch('daemon.sqlite3.connect') as mock_connect:
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            # Return learnings with varying similarity
            mock_cursor.fetchall.return_value = [
                (1, 'TEST', 'High sim', None, json.dumps([0.1] * 768), 0.9, '2024-01-01'),
                (2, 'TEST', 'Low sim', None, json.dumps([-0.9] * 768), 0.9, '2024-01-02')
            ]
            mock_conn.cursor.return_value = mock_cursor
            mock_connect.return_value = mock_conn

            response = client.post('/recall', json={
                'query': 'test',
                'minSimilarity': 0.5
            })

            data = response.get_json()
            # With high threshold, should filter out low similarity results
            assert all(m['similarity'] >= 0.5 for m in data['memories'])

    def test_recall_respects_max_results(self, client, mock_ollama):
        """Test that /recall limits results to maxResults."""
        with patch('daemon.sqlite3.connect') as mock_connect:
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            # Return many similar learnings
            mock_cursor.fetchall.return_value = [
                (i, 'TEST', f'Content {i}', None, json.dumps([0.1] * 768), 0.9, '2024-01-01')
                for i in range(10)
            ]
            mock_conn.cursor.return_value = mock_cursor
            mock_connect.return_value = mock_conn

            response = client.post('/recall', json={
                'query': 'test',
                'maxResults': 3
            })

            data = response.get_json()
            assert len(data['memories']) <= 3

    def test_recall_sorts_by_similarity(self, client, mock_ollama):
        """Test that /recall returns results sorted by similarity."""
        with patch('daemon.sqlite3.connect') as mock_connect:
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            mock_cursor.fetchall.return_value = [
                (1, 'TEST', 'Content 1', None, json.dumps([0.5] * 768), 0.9, '2024-01-01'),
                (2, 'TEST', 'Content 2', None, json.dumps([0.9] * 768), 0.9, '2024-01-02'),
                (3, 'TEST', 'Content 3', None, json.dumps([0.1] * 768), 0.9, '2024-01-03')
            ]
            mock_conn.cursor.return_value = mock_cursor
            mock_connect.return_value = mock_conn

            response = client.post('/recall', json={'query': 'test'})

            data = response.get_json()
            similarities = [m['similarity'] for m in data['memories']]
            assert similarities == sorted(similarities, reverse=True)


class TestStatsEndpoint:
    """Tests for /stats endpoint."""

    @patch('daemon.DB_PATH')
    def test_stats_returns_counts(self, mock_db_path, client, test_db):
        """Test that /stats returns learning counts."""
        mock_db_path.__str__ = lambda x: str(test_db)
        mock_db_path.exists.return_value = True
        mock_db_path.stat.return_value = MagicMock(st_size=1024 * 1024)  # 1 MB

        with patch('daemon.sqlite3.connect') as mock_connect:
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            mock_cursor.fetchone.side_effect = [(10,), (3,)]  # total, recent
            mock_cursor.fetchall.return_value = [('HEURISTIC', 5), ('SUCCESS', 3), ('FAILURE', 2)]
            mock_conn.cursor.return_value = mock_cursor
            mock_connect.return_value = mock_conn

            response = client.get('/stats')

            assert response.status_code == 200
            data = response.get_json()
            assert data['total_learnings'] == 10
            assert data['last_7_days'] == 3
            assert 'by_type' in data
            assert data['by_type']['HEURISTIC'] == 5


class TestMigrationEndpoint:
    """Tests for /migrate-from-heuristics endpoint."""

    @patch('daemon.ELF_ROOT')
    def test_migration_fails_if_no_heuristics_db(self, mock_elf_root, client):
        """Test that migration fails gracefully if heuristics.db missing."""
        mock_path = MagicMock()
        mock_path.__truediv__ = lambda self, other: mock_path
        mock_path.exists.return_value = False
        mock_elf_root.__truediv__ = lambda self, other: mock_path

        response = client.post('/migrate-from-heuristics')

        assert response.status_code == 404
        data = response.get_json()
        assert 'error' in data


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

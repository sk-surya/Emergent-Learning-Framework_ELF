#!/usr/bin/env python3
"""
Semantic Memory Daemon for ELF (Emergent Learning Framework)

A Flask server that provides semantic memory capabilities:
- POST /store - Embed and store a learning
- POST /recall - Query for relevant memories by cosine similarity
- GET /health - Health check
- GET /stats - Database statistics

Integrates with ELF's heuristics.db or creates semantic-memory.db.
Requires Ollama running with nomic-embed-text model.
"""

import json
import sqlite3
import sys
from pathlib import Path
from flask import Flask, request, jsonify
import numpy as np
import requests

app = Flask(__name__)

# Configuration
ELF_ROOT = Path.home() / ".claude" / "emergent-learning"
SEMANTIC_DIR = ELF_ROOT / "semantic"
CONFIG_PATH = SEMANTIC_DIR / "config.json"
DB_PATH = SEMANTIC_DIR / "semantic-memory.db"
OLLAMA_URL = "http://localhost:11434/api/embeddings"

# Load config
try:
    with open(CONFIG_PATH) as f:
        CONFIG = json.load(f)
except FileNotFoundError:
    print(f"ERROR: Config not found at {CONFIG_PATH}", file=sys.stderr)
    sys.exit(1)

def init_db():
    """Initialize the database schema with WAL mode."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Enable WAL mode for concurrent access (ELF standard)
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA wal_autocheckpoint=1000;")

    # Learnings table - semantic embeddings for rapid recall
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

def embed(text: str) -> list[float]:
    """Generate embedding using Ollama."""
    try:
        resp = requests.post(
            OLLAMA_URL,
            json={"model": CONFIG["embeddingModel"], "prompt": text},
            timeout=CONFIG["timeoutMs"] / 1000
        )
        resp.raise_for_status()
        return resp.json()["embedding"]
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Embedding failed (is Ollama running?): {e}")

def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Calculate cosine similarity between two vectors."""
    a_np = np.array(a)
    b_np = np.array(b)
    dot_product = np.dot(a_np, b_np)
    norm_a = np.linalg.norm(a_np)
    norm_b = np.linalg.norm(b_np)

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return float(dot_product / (norm_a * norm_b))

@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    try:
        # Check Ollama is running
        resp = requests.get("http://localhost:11434/api/tags", timeout=2)
        ollama_ok = resp.status_code == 200
    except:
        ollama_ok = False

    # Check database exists
    db_ok = DB_PATH.exists()

    return jsonify({
        "status": "ok" if (ollama_ok and db_ok) else "degraded",
        "ollama": ollama_ok,
        "database": db_ok,
        "model": CONFIG["embeddingModel"],
        "db_path": str(DB_PATH)
    })

@app.route("/store", methods=["POST"])
def store():
    """Store a new learning with its embedding."""
    data = request.json

    required = ["type", "content"]
    if not all(k in data for k in required):
        return jsonify({"error": f"Missing required fields: {required}"}), 400

    try:
        embedding = embed(data["content"])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Check for duplicates by similarity
    cursor.execute("SELECT id, content, embedding FROM learnings")
    for row in cursor.fetchall():
        existing_embedding = json.loads(row[2])
        sim = cosine_similarity(embedding, existing_embedding)
        if sim >= CONFIG["duplicateThreshold"]:
            conn.close()
            return jsonify({
                "status": "duplicate",
                "existing_id": row[0],
                "existing_content": row[1],
                "similarity": round(sim, 4)
            })

    # Store new learning
    cursor.execute("""
        INSERT INTO learnings (type, content, context, embedding, confidence, session_source)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        data["type"],
        data["content"],
        data.get("context"),
        json.dumps(embedding),
        data.get("confidence", 0.9),
        data.get("session_source")
    ))

    learning_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return jsonify({
        "status": "stored",
        "id": learning_id,
        "type": data["type"],
        "confidence": data.get("confidence", 0.9)
    })

@app.route("/recall", methods=["POST"])
def recall():
    """Query for relevant memories by semantic similarity."""
    data = request.json

    if "query" not in data:
        return jsonify({"error": "Missing 'query' field"}), 400

    try:
        query_embedding = embed(data["query"])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    min_similarity = data.get("minSimilarity", CONFIG["minSimilarity"])
    max_results = data.get("maxResults", CONFIG["maxResults"])

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, type, content, context, embedding, confidence, created_at FROM learnings")

    results = []
    for row in cursor.fetchall():
        stored_embedding = json.loads(row[4])
        sim = cosine_similarity(query_embedding, stored_embedding)

        if sim >= min_similarity:
            results.append({
                "id": row[0],
                "type": row[1],
                "content": row[2],
                "context": row[3],
                "confidence": row[5],
                "created_at": row[6],
                "similarity": round(sim, 4)
            })

    conn.close()

    # Sort by similarity and limit
    results.sort(key=lambda x: x["similarity"], reverse=True)
    results = results[:max_results]

    return jsonify({
        "memories": results,
        "count": len(results),
        "query": data["query"]
    })

@app.route("/stats", methods=["GET"])
def stats():
    """Get database statistics."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM learnings")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT type, COUNT(*) FROM learnings GROUP BY type")
    by_type = dict(cursor.fetchall())

    cursor.execute("SELECT COUNT(*) FROM learnings WHERE created_at >= datetime('now', '-7 days')")
    recent = cursor.fetchone()[0]

    conn.close()

    return jsonify({
        "total_learnings": total,
        "by_type": by_type,
        "last_7_days": recent,
        "db_path": str(DB_PATH),
        "db_size_mb": round(DB_PATH.stat().st_size / 1024 / 1024, 2) if DB_PATH.exists() else 0
    })

@app.route("/migrate-from-heuristics", methods=["POST"])
def migrate_from_heuristics():
    """
    Migrate existing ELF heuristics to semantic memory.
    This is a one-time operation to bootstrap the semantic database.
    """
    heuristics_db = ELF_ROOT / "memory" / "heuristics.db"

    if not heuristics_db.exists():
        return jsonify({"error": f"Heuristics database not found at {heuristics_db}"}), 404

    # Read from heuristics.db
    source_conn = sqlite3.connect(heuristics_db)
    source_cursor = source_conn.cursor()

    try:
        source_cursor.execute("SELECT content, domain, confidence, created_at FROM heuristics ORDER BY created_at DESC LIMIT 100")
        heuristics = source_cursor.fetchall()
    except sqlite3.OperationalError as e:
        source_conn.close()
        return jsonify({"error": f"Failed to read heuristics: {e}"}), 500

    source_conn.close()

    # Store in semantic memory
    migrated = 0
    duplicates = 0
    errors = 0

    for content, domain, confidence, created_at in heuristics:
        try:
            # Prepare for embedding with context
            full_text = f"[{domain}] {content}"
            embedding = embed(full_text)

            # Check for duplicates
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("SELECT id, embedding FROM learnings")
            is_duplicate = False

            for row in cursor.fetchall():
                existing_embedding = json.loads(row[1])
                sim = cosine_similarity(embedding, existing_embedding)
                if sim >= CONFIG["duplicateThreshold"]:
                    is_duplicate = True
                    duplicates += 1
                    break

            if not is_duplicate:
                cursor.execute("""
                    INSERT INTO learnings (type, content, context, embedding, confidence, session_source)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    "HEURISTIC",
                    content,
                    f"Domain: {domain}",
                    json.dumps(embedding),
                    confidence or 0.85,
                    "migrated_from_heuristics"
                ))
                conn.commit()
                migrated += 1

            conn.close()

        except Exception as e:
            print(f"Migration error for '{content[:50]}...': {e}", file=sys.stderr)
            errors += 1

    return jsonify({
        "status": "migration_complete",
        "migrated": migrated,
        "duplicates": duplicates,
        "errors": errors,
        "source": str(heuristics_db)
    })

if __name__ == "__main__":
    # Initialize database
    init_db()

    print("\n" + "="*60)
    print("  ELF Semantic Memory Daemon")
    print("="*60)
    print(f"Port:     {CONFIG['port']}")
    print(f"Database: {DB_PATH}")
    print(f"Model:    {CONFIG['embeddingModel']}")
    print(f"Min Sim:  {CONFIG['minSimilarity']}")
    print("="*60 + "\n")

    # Check Ollama
    try:
        resp = requests.get("http://localhost:11434/api/tags", timeout=2)
        if resp.status_code == 200:
            print("✓ Ollama is running")
        else:
            print("⚠ Ollama API returned non-200 status")
    except:
        print("✗ Ollama is not running - start with: ollama serve")
        print("  And pull the model: ollama pull nomic-embed-text")

    print("\nStarting server...\n")
    app.run(host="0.0.0.0", port=CONFIG["port"])

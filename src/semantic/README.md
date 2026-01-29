# ELF Semantic Memory System

Semantic memory layer for the Emergent Learning Framework that enables Claude Code to recall relevant learnings based on semantic similarity, not just keyword matching.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Claude Code Session                       │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ 1. User asks question about X                         │  │
│  │ 2. UserPromptSubmit hook queries semantic daemon      │  │
│  │ 3. Daemon returns similar learnings via embeddings    │  │
│  │ 4. Learnings injected as XML context                  │  │
│  │ 5. Claude responds with institutional knowledge       │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              ↓ ↑
                    ┌─────────────────────┐
                    │  Semantic Daemon    │
                    │  (Flask @ :8741)    │
                    │                     │
                    │  POST /recall       │
                    │  POST /store        │
                    │  GET  /health       │
                    │  GET  /stats        │
                    └─────────────────────┘
                              ↓ ↑
                    ┌─────────────────────┐
                    │  Ollama             │
                    │  nomic-embed-text   │
                    │  (embeddings API)   │
                    └─────────────────────┘
                              ↓ ↑
                    ┌─────────────────────┐
                    │  semantic-memory.db │
                    │  (SQLite + vectors) │
                    └─────────────────────┘
```

## Components

### 1. Semantic Daemon (`daemon.py`)
Flask server providing semantic memory operations:
- **POST /store** - Store a learning with embedding
- **POST /recall** - Query for similar learnings
- **GET /health** - Health check
- **GET /stats** - Database statistics
- **POST /migrate-from-heuristics** - One-time migration from existing ELF heuristics

### 2. Hooks

#### `UserPromptSubmit.sh`
Fires on every user message:
1. Extracts user prompt
2. Queries daemon for semantically similar learnings
3. Injects top matches as XML into Claude's context

#### `PreCompact.sh`
Fires when context window fills:
1. Exports full JSONL transcript
2. Converts to readable markdown
3. Outputs instructions for Claude to extract learnings
4. Stores learnings via daemon API

#### `Stop.sh`
Fires on clean session exit:
1. Exports transcript
2. Saves for later extraction
3. Silent background capture

## Installation

### 1. Install Dependencies

```bash
# Install Python dependencies
pip install flask numpy requests

# Install Ollama (if not already installed)
curl https://ollama.ai/install.sh | sh

# Pull embedding model
ollama pull nomic-embed-text
```

### 2. Start Ollama

```bash
ollama serve
```

Keep this running in a separate terminal or use a service manager.

### 3. Start Semantic Daemon

```bash
# Foreground (for testing)
~/.claude/emergent-learning/semantic/start-daemon.sh

# Background (for normal use)
~/.claude/emergent-learning/semantic/start-daemon.sh --bg
```

### 4. Install Hooks

```bash
# Install all hooks
ln -sf ~/.claude/emergent-learning/hooks/semantic-hooks/UserPromptSubmit.sh \
       ~/.claude/hooks/UserPromptSubmit.sh

ln -sf ~/.claude/emergent-learning/hooks/semantic-hooks/PreCompact.sh \
       ~/.claude/hooks/PreCompact.sh

ln -sf ~/.claude/emergent-learning/hooks/semantic-hooks/Stop.sh \
       ~/.claude/hooks/Stop.sh

# Verify installation
ls -la ~/.claude/hooks/
```

### 5. Test Installation

```bash
# Check daemon health
curl http://localhost:8741/health

# Check stats
curl http://localhost:8741/stats

# Test recall (should return empty initially)
curl -X POST http://localhost:8741/recall \
  -H "Content-Type: application/json" \
  -d '{"query": "how to debug python"}'
```

## Usage

### Automatic Memory Recall

Once installed, the system works automatically:

1. **Start Claude Code** - Hooks are active
2. **Ask a question** - UserPromptSubmit queries semantic memory
3. **Relevant learnings injected** - Claude sees past learnings in context
4. **Respond with knowledge** - Claude applies institutional memory

### Manual Learning Storage

Store a learning directly:

```bash
curl -X POST http://localhost:8741/store \
  -H "Content-Type: application/json" \
  -d '{
    "type": "WORKING_SOLUTION",
    "content": "Use bun instead of npm for faster package management",
    "context": "JavaScript/TypeScript projects",
    "confidence": 0.95,
    "session_source": "manual-entry"
  }'
```

### Query for Learnings

```bash
curl -X POST http://localhost:8741/recall \
  -H "Content-Type: application/json" \
  -d '{
    "query": "javascript package manager performance",
    "minSimilarity": 0.4,
    "maxResults": 5
  }'
```

### Migrate Existing Heuristics

One-time operation to import existing ELF heuristics:

```bash
curl -X POST http://localhost:8741/migrate-from-heuristics
```

## Learning Types

The system recognizes these learning types:

- **WORKING_SOLUTION** - Commands, code, or approaches that worked
- **GOTCHA** - Traps, counterintuitive behaviors, "watch out for this"
- **PATTERN** - Recurring architectural decisions or workflows
- **DECISION** - Explicit design choices with reasoning
- **FAILURE** - What didn't work and why
- **PREFERENCE** - User's stated preferences about tools, style, workflow
- **HEURISTIC** - General principles learned from interactions

## Configuration

Edit `~/.claude/emergent-learning/semantic/config.json`:

```json
{
  "embeddingModel": "nomic-embed-text",
  "minSimilarity": 0.45,
  "maxResults": 3,
  "duplicateThreshold": 0.92,
  "timeoutMs": 2500,
  "port": 8741
}
```

## Troubleshooting

### Daemon won't start

```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Check if model is available
ollama list | grep nomic-embed-text

# View daemon logs (if running in background)
tail -f ~/.claude/emergent-learning/semantic/daemon.log
```

### Hooks not triggering

```bash
# Verify hooks are installed
ls -la ~/.claude/hooks/

# Check hook permissions
chmod +x ~/.claude/hooks/*.sh

# Test hook manually (UserPromptSubmit)
echo '{"hookInput":{"userPrompt":"test query"}}' | \
  ~/.claude/hooks/UserPromptSubmit.sh
```

### No memories returned

```bash
# Check if database has learnings
curl http://localhost:8741/stats

# Try lower similarity threshold
curl -X POST http://localhost:8741/recall \
  -H "Content-Type: application/json" \
  -d '{"query": "your query", "minSimilarity": 0.3}'
```

### Daemon running but not responding

```bash
# Check process
ps aux | grep daemon.py

# Kill and restart
pkill -f 'python.*semantic/daemon.py'
~/.claude/emergent-learning/semantic/start-daemon.sh --bg
```

## How It Works

### Embedding Process

1. **Text → Vector**: Learning content is converted to a 768-dimensional vector using `nomic-embed-text`
2. **Storage**: Vector stored as JSON blob in SQLite
3. **Query**: User prompt converted to vector
4. **Similarity**: Cosine similarity computed between query and all stored vectors
5. **Ranking**: Top N results above threshold returned

### Context Injection

When UserPromptSubmit finds relevant memories, they're injected as:

```xml
<recalled-learnings>
  <summary>Found 2 relevant memories from ELF semantic database</summary>
  <memory type="WORKING_SOLUTION" similarity="0.847" confidence="0.95">
    <content>Use bun instead of npm for faster installs</content>
    <context>JavaScript/TypeScript projects</context>
  </memory>
  <memory type="GOTCHA" similarity="0.782" confidence="0.90">
    <content>Docker buildx requires --load flag to use locally</content>
    <context>Building multi-arch images</context>
  </memory>
</recalled-learnings>
```

Claude sees this in the context and can apply the learnings.

## Performance

- **Recall latency**: ~50-200ms depending on database size
- **Storage overhead**: ~3KB per learning (content + 768-dim vector)
- **Concurrent access**: Safe via SQLite WAL mode
- **Scale**: Tested with 1000+ learnings, sub-second queries

## Integration with ELF

Semantic memory complements existing ELF systems:

- **Heuristics**: Can be migrated to semantic memory for better recall
- **Query system**: `query.py` can leverage semantic search
- **Dashboard**: Could show semantic clusters, related learnings
- **Skills**: Skills can store learnings via daemon API

## Roadmap

Future enhancements:

- [ ] Background learning extraction worker
- [ ] Semantic clustering for related learnings
- [ ] Time-decay for confidence scores
- [ ] User feedback loop (thumbs up/down on recalled memories)
- [ ] Integration with ELF dashboard
- [ ] Multi-model support (different embeddings)
- [ ] Learning deduplication and merging

## Credits

Reference implementation: Zac's claude-code-semantic-memory
Adapted for: Emergent Learning Framework (ELF)

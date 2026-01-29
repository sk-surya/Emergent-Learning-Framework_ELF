# ELF Semantic Memory - Quick Start

Get up and running in 5 minutes.

## 1. Install

```bash
cd ~/.claude/emergent-learning/semantic
./install.sh
```

This will:
- Install Python dependencies (flask, numpy, requests)
- Pull the nomic-embed-text model
- Install Claude Code hooks

## 2. Start Ollama

```bash
ollama serve
```

Keep this running in a separate terminal.

## 3. Start Semantic Daemon

```bash
~/.claude/emergent-learning/semantic/start-daemon.sh --bg
```

This starts the Flask server on port 8741.

## 4. Verify Installation

```bash
~/.claude/emergent-learning/semantic/test-semantic.sh
```

Should show all tests passing.

## 5. Use with Claude Code

Just start a normal Claude Code session. The semantic memory system works automatically:

1. **On every prompt** - UserPromptSubmit hook queries for relevant learnings
2. **Relevant memories injected** - Top matches added to context
3. **Claude responds** - With institutional knowledge applied

## Example Session

```bash
$ claude

You: How do I speed up npm install?

# Behind the scenes:
# - UserPromptSubmit queries semantic memory
# - Finds: "Use bun instead of npm for faster installs"
# - Injects as XML context
# - Claude sees it and applies the knowledge

Claude: Based on previous learnings in this system, I recommend using
bun instead of npm for faster package installs. It's significantly
faster for this project...
```

## Adding Learnings

Learnings are extracted automatically when context compacts, but you can also add them manually:

```bash
curl -X POST http://localhost:8741/store \
  -H "Content-Type: application/json" \
  -d '{
    "type": "WORKING_SOLUTION",
    "content": "Use docker buildx --load to make images available locally",
    "context": "Building multi-architecture Docker images",
    "confidence": 0.95
  }'
```

## Checking Stats

```bash
curl http://localhost:8741/stats
```

## Troubleshooting

### Daemon not responding?

```bash
# Check status
curl http://localhost:8741/health

# View logs
tail -f ~/.claude/emergent-learning/semantic/daemon.log

# Restart
pkill -f 'python.*semantic/daemon.py'
~/.claude/emergent-learning/semantic/start-daemon.sh --bg
```

### No memories being recalled?

- Check daemon is running: `curl http://localhost:8741/health`
- Check you have learnings: `curl http://localhost:8741/stats`
- Try lower similarity threshold in config.json

### Hooks not working?

```bash
# Verify installation
ls -la ~/.claude/hooks/

# Check they're executable
chmod +x ~/.claude/hooks/*.sh

# Test manually
echo '{"hookInput":{"userPrompt":"test"}}' | ~/.claude/hooks/UserPromptSubmit.sh
```

## What's Next?

- Read full [README.md](README.md) for architecture details
- Check [reference implementation](/tmp/claude-code-semantic-memory/)
- Integrate with existing ELF heuristics via `/migrate-from-heuristics`

## Stopping the System

```bash
# Stop daemon
pkill -f 'python.*semantic/daemon.py'

# Stop Ollama
pkill ollama

# Uninstall hooks (optional)
rm ~/.claude/hooks/UserPromptSubmit.sh
rm ~/.claude/hooks/PreCompact.sh
rm ~/.claude/hooks/Stop.sh
```

## Getting Help

- Issues with Ollama: https://ollama.ai/
- Issues with Claude Code hooks: Check ~/.claude/hooks/
- Issues with semantic memory: Check daemon logs and test-semantic.sh output

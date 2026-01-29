# ELF Semantic Memory - Deployment Checklist

Use this checklist to deploy and verify the semantic memory system.

## Pre-Deployment

### System Requirements
- [ ] Python 3.8+ installed
- [ ] pip3 available
- [ ] curl available
- [ ] SQLite3 available
- [ ] At least 500 MB free disk space (for model)

### Install Ollama
- [ ] Download from https://ollama.ai/
- [ ] Run `ollama serve` in separate terminal
- [ ] Verify: `curl http://localhost:11434/api/tags`

## Installation

### 1. Run Install Script
```bash
cd ~/.claude/emergent-learning/semantic
./install.sh
```

- [ ] Python dependencies installed (flask, numpy, requests)
- [ ] nomic-embed-text model pulled (~274 MB)
- [ ] Hooks linked to `~/.claude/hooks/`
- [ ] Directories created

### 2. Verify Installation
```bash
ls -la ~/.claude/hooks/
```

Should show:
- [ ] `UserPromptSubmit.sh` -> semantic-hooks version
- [ ] `PreCompact.sh` -> semantic-hooks version
- [ ] `Stop.sh` -> semantic-hooks version

## Start Services

### 1. Start Ollama (if not running)
```bash
ollama serve
```
- [ ] Ollama running on port 11434

### 2. Start Semantic Daemon
```bash
~/.claude/emergent-learning/semantic/start-daemon.sh --bg
```
- [ ] Daemon started successfully
- [ ] PID file created
- [ ] Log file created

## Verification

### 1. Run Test Suite
```bash
~/.claude/emergent-learning/semantic/test-semantic.sh
```

Expected results:
- [ ] Ollama is running
- [ ] nomic-embed-text model available
- [ ] Daemon is healthy
- [ ] Database accessible
- [ ] Store operation works
- [ ] Recall operation works
- [ ] Hooks installed correctly
- [ ] Hooks are executable

### 2. Manual API Tests

**Health Check**:
```bash
curl http://localhost:8741/health
```
- [ ] Returns `{"status": "ok", "ollama": true, "database": true}`

**Stats**:
```bash
curl http://localhost:8741/stats
```
- [ ] Returns stats object

**Store Test**:
```bash
curl -X POST http://localhost:8741/store \
  -H "Content-Type: application/json" \
  -d '{
    "type": "TEST",
    "content": "Test learning for deployment verification",
    "confidence": 0.99
  }'
```
- [ ] Returns `{"status": "stored", "id": <number>}`

**Recall Test**:
```bash
curl -X POST http://localhost:8741/recall \
  -H "Content-Type: application/json" \
  -d '{"query": "deployment test", "minSimilarity": 0.3}'
```
- [ ] Returns memories array with test learning

### 3. Hook Tests

**UserPromptSubmit**:
```bash
echo '{"hookInput":{"userPrompt":"how to test python code"}}' | \
  ~/.claude/hooks/UserPromptSubmit.sh
```
- [ ] No errors (may return empty if no relevant memories)

## Integration Testing

### 1. Claude Code Session
```bash
claude
```

- [ ] Session starts normally
- [ ] No hook errors visible

### 2. Test Recall
In Claude Code:
1. Store a test learning manually or via curl
2. Ask a question related to that learning
3. Check if learning is mentioned in response

- [ ] Learning was recalled
- [ ] Claude applied the knowledge

### 3. Test Compaction
In a long Claude Code session:
1. Fill up context window
2. Observe PreCompact hook firing
3. Check transcript exported

- [ ] PreCompact hook fired
- [ ] Transcript saved to `~/.claude/transcripts/`
- [ ] Markdown conversion succeeded

## Optional: Migrate Existing Data

If you have existing ELF heuristics:
```bash
~/.claude/emergent-learning/semantic/migrate-heuristics.sh
```

- [ ] Migration completed successfully
- [ ] Stats show imported learnings

## Optional: Systemd Service

For auto-start on boot:
```bash
systemctl --user enable elf-semantic-daemon.service
systemctl --user start elf-semantic-daemon.service
systemctl --user status elf-semantic-daemon.service
```

- [ ] Service enabled
- [ ] Service running
- [ ] No errors in status

## Post-Deployment

### Monitoring

**Check daemon logs**:
```bash
tail -f ~/.claude/emergent-learning/semantic/daemon.log
```

**Check stats periodically**:
```bash
curl http://localhost:8741/stats
```

**Watch for learning accumulation**:
- Initial: 0-10 learnings
- After 1 week: 50-100 learnings
- After 1 month: 200-500 learnings

### Performance

Monitor these metrics:
- [ ] Recall latency < 500ms
- [ ] Database size < 100 MB
- [ ] Daemon memory < 200 MB

## Troubleshooting

### Daemon Won't Start
1. Check Ollama: `curl http://localhost:11434/api/tags`
2. Check model: `ollama list | grep nomic-embed-text`
3. Check logs: `tail -f ~/.claude/emergent-learning/semantic/daemon.log`
4. Check port: `lsof -i :8741`

### Hooks Not Working
1. Check links: `ls -la ~/.claude/hooks/`
2. Check permissions: `ls -l ~/.claude/emergent-learning/hooks/semantic-hooks/`
3. Test manually: See "Hook Tests" above

### No Memories Recalled
1. Check database: `curl http://localhost:8741/stats`
2. Try lower threshold: Edit `config.json`, set `minSimilarity: 0.3`
3. Add test learnings: See "Store Test" above

### Poor Recall Quality
1. Review stored learnings: Query with low threshold
2. Adjust `minSimilarity` in config.json
3. Check embedding model: `ollama list`

## Rollback

If you need to uninstall:

```bash
# Stop daemon
pkill -f 'python.*semantic/daemon.py'

# Remove hooks
rm ~/.claude/hooks/UserPromptSubmit.sh
rm ~/.claude/hooks/PreCompact.sh
rm ~/.claude/hooks/Stop.sh

# (Optional) Remove database
rm ~/.claude/emergent-learning/semantic/semantic-memory.db

# (Optional) Disable systemd service
systemctl --user disable elf-semantic-daemon.service
```

## Success Criteria

The deployment is successful when:

- [ ] All tests pass
- [ ] Daemon runs without errors for 24 hours
- [ ] At least one learning is successfully stored and recalled
- [ ] Claude Code sessions work normally with hooks active
- [ ] Context compaction exports transcripts correctly

## Maintenance

### Weekly
- [ ] Check daemon logs for errors
- [ ] Review database stats
- [ ] Verify Ollama is running

### Monthly
- [ ] Review stored learnings for quality
- [ ] Check database size and performance
- [ ] Update Ollama model if needed

### As Needed
- [ ] Restart daemon after crashes
- [ ] Adjust similarity thresholds
- [ ] Migrate new heuristics

---

**Deployment Status**: Not Yet Started
**Last Updated**: 2026-01-29
**Deployed By**: _______________
**Deployment Date**: _______________

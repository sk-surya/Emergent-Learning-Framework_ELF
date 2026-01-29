#!/bin/bash
#
# Test script for ELF Semantic Memory System
#
# Verifies:
# 1. Ollama is running
# 2. Embedding model is available
# 3. Daemon is running and healthy
# 4. Store/recall operations work
# 5. Hooks are installed correctly

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

DAEMON_URL="http://localhost:8741"
PASSED=0
FAILED=0

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  ELF Semantic Memory - System Test"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Helper functions
pass() {
    echo -e "${GREEN}✓${NC} $1"
    ((PASSED++))
}

fail() {
    echo -e "${RED}✗${NC} $1"
    ((FAILED++))
}

warn() {
    echo -e "${YELLOW}⚠${NC} $1"
}

section() {
    echo ""
    echo -e "${BLUE}▶ $1${NC}"
}

# Test 1: Ollama
section "Testing Ollama"
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    pass "Ollama is running"
else
    fail "Ollama is not running (start with: ollama serve)"
fi

# Test 2: Embedding model
section "Testing Embedding Model"
if ollama list | grep -q "nomic-embed-text"; then
    pass "nomic-embed-text model is available"
else
    fail "nomic-embed-text not found (install with: ollama pull nomic-embed-text)"
fi

# Test 3: Daemon health
section "Testing Daemon"
HEALTH=$(curl -s "$DAEMON_URL/health" 2>/dev/null || echo '{}')
if echo "$HEALTH" | grep -q '"status"'; then
    STATUS=$(echo "$HEALTH" | python3 -c "import sys,json; print(json.load(sys.stdin).get('status','unknown'))" 2>/dev/null || echo "unknown")
    if [ "$STATUS" = "ok" ]; then
        pass "Daemon is healthy"
    else
        warn "Daemon status: $STATUS"
    fi
else
    fail "Daemon not responding (start with: ~/.claude/emergent-learning/semantic/start-daemon.sh --bg)"
fi

# Test 4: Database stats
section "Testing Database"
STATS=$(curl -s "$DAEMON_URL/stats" 2>/dev/null || echo '{}')
if echo "$STATS" | grep -q '"total_learnings"'; then
    TOTAL=$(echo "$STATS" | python3 -c "import sys,json; print(json.load(sys.stdin).get('total_learnings',0))" 2>/dev/null || echo "0")
    pass "Database accessible ($TOTAL learnings stored)"
else
    fail "Cannot read database stats"
fi

# Test 5: Store operation
section "Testing Store Operation"
TEST_LEARNING='{
  "type": "TEST",
  "content": "This is a test learning for semantic memory verification",
  "context": "Test context",
  "confidence": 0.99,
  "session_source": "test-script"
}'

STORE_RESULT=$(curl -s -X POST "$DAEMON_URL/store" \
    -H "Content-Type: application/json" \
    -d "$TEST_LEARNING" 2>/dev/null || echo '{}')

if echo "$STORE_RESULT" | grep -q '"status"'; then
    STORE_STATUS=$(echo "$STORE_RESULT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('status','unknown'))" 2>/dev/null || echo "unknown")
    if [ "$STORE_STATUS" = "stored" ] || [ "$STORE_STATUS" = "duplicate" ]; then
        pass "Store operation works (status: $STORE_STATUS)"
        TEST_STORED=true
    else
        fail "Store operation failed: $STORE_STATUS"
        TEST_STORED=false
    fi
else
    fail "Store endpoint not responding"
    TEST_STORED=false
fi

# Test 6: Recall operation
section "Testing Recall Operation"
if [ "$TEST_STORED" = true ]; then
    RECALL_RESULT=$(curl -s -X POST "$DAEMON_URL/recall" \
        -H "Content-Type: application/json" \
        -d '{"query": "test semantic memory", "minSimilarity": 0.3}' 2>/dev/null || echo '{}')

    if echo "$RECALL_RESULT" | grep -q '"memories"'; then
        COUNT=$(echo "$RECALL_RESULT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('count',0))" 2>/dev/null || echo "0")
        pass "Recall operation works ($COUNT results)"
    else
        fail "Recall endpoint not responding"
    fi
else
    warn "Skipping recall test (store failed)"
fi

# Test 7: Hook installation
section "Testing Hook Installation"

HOOKS_DIR="$HOME/.claude/hooks"
if [ -L "$HOOKS_DIR/UserPromptSubmit.sh" ]; then
    pass "UserPromptSubmit.sh is installed"
else
    fail "UserPromptSubmit.sh not installed"
fi

if [ -L "$HOOKS_DIR/PreCompact.sh" ]; then
    pass "PreCompact.sh is installed"
else
    fail "PreCompact.sh not installed"
fi

if [ -L "$HOOKS_DIR/Stop.sh" ]; then
    pass "Stop.sh is installed"
else
    fail "Stop.sh not installed"
fi

# Test 8: Hook execution
section "Testing Hook Execution"
if [ -x "$HOOKS_DIR/UserPromptSubmit.sh" ]; then
    # Test hook with sample input
    TEST_INPUT='{"hookInput":{"userPrompt":"how do I test python code"}}'
    HOOK_OUTPUT=$(echo "$TEST_INPUT" | "$HOOKS_DIR/UserPromptSubmit.sh" 2>/dev/null || echo "")

    if [ -n "$HOOK_OUTPUT" ]; then
        pass "UserPromptSubmit.sh is executable and runs"
    else
        # Empty output is OK if daemon has no memories
        pass "UserPromptSubmit.sh is executable"
    fi
else
    fail "UserPromptSubmit.sh is not executable"
fi

# Summary
echo ""
echo "════════════════════════════════════════════════════════════════"
echo -e "  Results: ${GREEN}$PASSED passed${NC}, ${RED}$FAILED failed${NC}"
echo "════════════════════════════════════════════════════════════════"
echo ""

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed! Semantic memory system is ready.${NC}"
    echo ""
    echo "Next steps:"
    echo "  1. Start a Claude Code session"
    echo "  2. Ask questions - relevant memories will be injected automatically"
    echo "  3. Check stats: curl $DAEMON_URL/stats"
    echo ""
    exit 0
else
    echo -e "${RED}✗ Some tests failed. Please review the output above.${NC}"
    echo ""
    echo "Common fixes:"
    echo "  - Start Ollama: ollama serve"
    echo "  - Install model: ollama pull nomic-embed-text"
    echo "  - Start daemon: ~/.claude/emergent-learning/semantic/start-daemon.sh --bg"
    echo "  - Install hooks: see README.md installation section"
    echo ""
    exit 1
fi

#!/bin/bash
#
# Start the ELF Semantic Memory Daemon
#
# This script:
# 1. Checks if Ollama is running
# 2. Verifies the embedding model is available
# 3. Starts the Flask daemon
#
# Usage:
#   ./start-daemon.sh           # Start in foreground
#   ./start-daemon.sh --bg      # Start in background

set -euo pipefail

DAEMON_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="${DAEMON_DIR}/daemon.log"
PID_FILE="${DAEMON_DIR}/daemon.pid"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo ""
echo "═══════════════════════════════════════════════════════════════"
echo "  ELF Semantic Memory Daemon - Starting"
echo "═══════════════════════════════════════════════════════════════"
echo ""

# Check if already running
if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if ps -p "$PID" > /dev/null 2>&1; then
        echo -e "${YELLOW}⚠ Daemon already running (PID: $PID)${NC}"
        echo ""
        echo "To stop: kill $PID && rm $PID_FILE"
        echo "Or use: pkill -f 'python.*semantic/daemon.py'"
        exit 1
    else
        # Stale PID file
        rm "$PID_FILE"
    fi
fi

# Check Ollama
echo -n "Checking Ollama... "
if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo -e "${RED}✗ Not running${NC}"
    echo ""
    echo "Start Ollama first:"
    echo "  ollama serve"
    echo ""
    exit 1
fi
echo -e "${GREEN}✓ Running${NC}"

# Check for nomic-embed-text model
echo -n "Checking embedding model... "
if ! ollama list | grep -q "nomic-embed-text"; then
    echo -e "${RED}✗ Not found${NC}"
    echo ""
    echo "Pull the embedding model first:"
    echo "  ollama pull nomic-embed-text"
    echo ""
    exit 1
fi
echo -e "${GREEN}✓ Available${NC}"

echo ""

# Start daemon
if [ "${1:-}" = "--bg" ] || [ "${1:-}" = "-d" ]; then
    # Background mode
    echo "Starting daemon in background..."
    nohup python3 "${DAEMON_DIR}/daemon.py" > "$LOG_FILE" 2>&1 &
    DAEMON_PID=$!
    echo "$DAEMON_PID" > "$PID_FILE"

    # Wait a moment and check if it started
    sleep 2
    if ps -p "$DAEMON_PID" > /dev/null 2>&1; then
        echo -e "${GREEN}✓ Daemon started (PID: $DAEMON_PID)${NC}"
        echo ""
        echo "Log file: $LOG_FILE"
        echo "PID file: $PID_FILE"
        echo ""
        echo "To stop: kill $DAEMON_PID"
        echo "Or use:  pkill -f 'python.*semantic/daemon.py'"
        echo ""
        echo "Check health: curl http://localhost:8741/health"
    else
        echo -e "${RED}✗ Failed to start${NC}"
        echo "Check log: $LOG_FILE"
        exit 1
    fi
else
    # Foreground mode
    echo "Starting daemon in foreground (Ctrl+C to stop)..."
    echo ""
    exec python3 "${DAEMON_DIR}/daemon.py"
fi

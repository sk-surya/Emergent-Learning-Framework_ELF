#!/bin/bash
#
# Migrate existing ELF heuristics to semantic memory
#
# This is a one-time operation to bootstrap the semantic database
# with existing institutional knowledge from heuristics.db

set -euo pipefail

DAEMON_URL="${CLAUDE_DAEMON_URL:-http://localhost:8741}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Migrate ELF Heuristics to Semantic Memory"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Check daemon is running
echo -n "Checking daemon... "
if curl -s "${DAEMON_URL}/health" > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Running${NC}"
else
    echo -e "${RED}✗ Not responding${NC}"
    echo ""
    echo "Start the daemon first:"
    echo "  ~/.claude/emergent-learning/semantic/start-daemon.sh --bg"
    exit 1
fi

# Check heuristics database exists
HEURISTICS_DB="${HOME}/.claude/emergent-learning/memory/heuristics.db"
if [ ! -f "$HEURISTICS_DB" ]; then
    echo -e "${RED}✗ Heuristics database not found at: $HEURISTICS_DB${NC}"
    echo ""
    echo "This script migrates existing heuristics to semantic memory."
    echo "If you don't have any heuristics yet, you can skip this step."
    exit 1
fi

# Count existing heuristics
HEURISTIC_COUNT=$(sqlite3 "$HEURISTICS_DB" "SELECT COUNT(*) FROM heuristics" 2>/dev/null || echo "0")
echo ""
echo "Found $HEURISTIC_COUNT heuristics in database"
echo ""

if [ "$HEURISTIC_COUNT" -eq 0 ]; then
    echo "No heuristics to migrate."
    exit 0
fi

read -p "Proceed with migration? [y/N] " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Migration cancelled."
    exit 0
fi

echo ""
echo "Starting migration..."
echo ""

# Call migration endpoint
RESULT=$(curl -s -X POST "${DAEMON_URL}/migrate-from-heuristics")

# Parse result
if echo "$RESULT" | python3 -c "import sys,json; data=json.load(sys.stdin); print(f\"✓ Migration complete\nMigrated: {data.get('migrated', 0)}\nDuplicates: {data.get('duplicates', 0)}\nErrors: {data.get('errors', 0)}\")" 2>/dev/null; then
    echo ""
    echo -e "${GREEN}✓ Migration successful${NC}"
else
    echo -e "${RED}✗ Migration failed${NC}"
    echo "$RESULT"
    exit 1
fi

# Show new stats
echo ""
echo "New semantic memory stats:"
curl -s "${DAEMON_URL}/stats" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(f\"  Total learnings: {data.get('total_learnings', 0)}\")
print(f\"  By type: {data.get('by_type', {})}\")
print(f\"  Recent (7 days): {data.get('last_7_days', 0)}\")
" 2>/dev/null || echo "Could not fetch stats"

echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""

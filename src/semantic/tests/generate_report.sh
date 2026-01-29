#!/bin/bash
#
# Generate comprehensive test report for semantic memory system
#
# Runs all test categories and generates a detailed report
#

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPORT_DIR="$SCRIPT_DIR/reports"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
REPORT_FILE="$REPORT_DIR/test_report_$TIMESTAMP.txt"

# Create reports directory
mkdir -p "$REPORT_DIR"

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Semantic Memory Test Report Generator"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Report will be saved to: $REPORT_FILE"
echo ""

# Start report
{
    echo "════════════════════════════════════════════════════════════════"
    echo "  SEMANTIC MEMORY SYSTEM - TEST REPORT"
    echo "════════════════════════════════════════════════════════════════"
    echo ""
    echo "Generated: $(date)"
    echo "System: $(uname -a)"
    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo ""
} > "$REPORT_FILE"

# System status check
echo -e "${CYAN}Checking system status...${NC}"
{
    echo "SYSTEM STATUS"
    echo "─────────────────────────────────────────────────────────────"
    echo ""

    # Check Ollama
    if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo "✓ Ollama: Running"
        echo "  Models:"
        curl -s http://localhost:11434/api/tags | python3 -c "import sys,json; [print(f\"    - {m['name']}\") for m in json.load(sys.stdin).get('models', [])]" 2>/dev/null || echo "    (could not list)"
    else
        echo "✗ Ollama: Not running"
    fi

    echo ""

    # Check daemon
    if curl -s http://localhost:8741/health > /dev/null 2>&1; then
        echo "✓ Semantic Daemon: Running"
        HEALTH=$(curl -s http://localhost:8741/health)
        echo "  Status: $(echo $HEALTH | python3 -c "import sys,json; print(json.load(sys.stdin).get('status','unknown'))" 2>/dev/null)"
        echo "  Database: $(echo $HEALTH | python3 -c "import sys,json; print(json.load(sys.stdin).get('database','unknown'))" 2>/dev/null)"
    else
        echo "✗ Semantic Daemon: Not running"
    fi

    echo ""

    # Check hooks
    echo "Hooks:"
    if [ -e ~/.claude/hooks/UserPromptSubmit.sh ]; then
        echo "  ✓ UserPromptSubmit.sh"
    else
        echo "  ✗ UserPromptSubmit.sh"
    fi

    if [ -e ~/.claude/hooks/PreCompact.sh ]; then
        echo "  ✓ PreCompact.sh"
    else
        echo "  ✗ PreCompact.sh"
    fi

    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo ""
} >> "$REPORT_FILE"

# Run unit tests
echo -e "${CYAN}Running unit tests...${NC}"
{
    echo "UNIT TESTS"
    echo "─────────────────────────────────────────────────────────────"
    echo ""
} >> "$REPORT_FILE"

cd "$SCRIPT_DIR"
pytest unit/ -v --tb=short 2>&1 | tee -a "$REPORT_FILE" || true

{
    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo ""
} >> "$REPORT_FILE"

# Run integration tests (if daemon running)
if curl -s http://localhost:8741/health > /dev/null 2>&1; then
    echo -e "${CYAN}Running integration tests...${NC}"
    {
        echo "INTEGRATION TESTS"
        echo "─────────────────────────────────────────────────────────────"
        echo ""
    } >> "$REPORT_FILE"

    pytest integration/ -v --tb=short 2>&1 | tee -a "$REPORT_FILE" || true

    {
        echo ""
        echo "════════════════════════════════════════════════════════════════"
        echo ""
    } >> "$REPORT_FILE"
else
    echo -e "${YELLOW}Skipping integration tests (daemon not running)${NC}"
    {
        echo "INTEGRATION TESTS"
        echo "─────────────────────────────────────────────────────────────"
        echo ""
        echo "SKIPPED - Daemon not running"
        echo ""
        echo "════════════════════════════════════════════════════════════════"
        echo ""
    } >> "$REPORT_FILE"
fi

# Run E2E tests (if system ready)
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1 && curl -s http://localhost:8741/health > /dev/null 2>&1; then
    echo -e "${CYAN}Running E2E tests...${NC}"
    {
        echo "END-TO-END TESTS"
        echo "─────────────────────────────────────────────────────────────"
        echo ""
    } >> "$REPORT_FILE"

    pytest e2e/ -v --tb=short 2>&1 | tee -a "$REPORT_FILE" || true

    {
        echo ""
        echo "════════════════════════════════════════════════════════════════"
        echo ""
    } >> "$REPORT_FILE"
else
    echo -e "${YELLOW}Skipping E2E tests (system not ready)${NC}"
    {
        echo "END-TO-END TESTS"
        echo "─────────────────────────────────────────────────────────────"
        echo ""
        echo "SKIPPED - System not ready (Ollama or Daemon not running)"
        echo ""
        echo "════════════════════════════════════════════════════════════════"
        echo ""
    } >> "$REPORT_FILE"
fi

# Database statistics
echo -e "${CYAN}Gathering database statistics...${NC}"
if curl -s http://localhost:8741/stats > /dev/null 2>&1; then
    {
        echo "DATABASE STATISTICS"
        echo "─────────────────────────────────────────────────────────────"
        echo ""
        STATS=$(curl -s http://localhost:8741/stats)
        echo "Total learnings: $(echo $STATS | python3 -c "import sys,json; print(json.load(sys.stdin).get('total_learnings',0))" 2>/dev/null)"
        echo "Last 7 days: $(echo $STATS | python3 -c "import sys,json; print(json.load(sys.stdin).get('last_7_days',0))" 2>/dev/null)"
        echo "Database size: $(echo $STATS | python3 -c "import sys,json; print(json.load(sys.stdin).get('db_size_mb',0))" 2>/dev/null) MB"
        echo ""
        echo "By type:"
        echo "$STATS" | python3 -c "import sys,json; [print(f\"  {k}: {v}\") for k,v in json.load(sys.stdin).get('by_type',{}).items()]" 2>/dev/null || echo "  (could not list)"
        echo ""
        echo "════════════════════════════════════════════════════════════════"
        echo ""
    } >> "$REPORT_FILE"
fi

# Coverage summary (if available)
if [ -f "$SCRIPT_DIR/htmlcov/index.html" ]; then
    echo -e "${CYAN}Coverage report available${NC}"
    {
        echo "COVERAGE SUMMARY"
        echo "─────────────────────────────────────────────────────────────"
        echo ""
        echo "HTML report available at: $SCRIPT_DIR/htmlcov/index.html"
        echo ""
        echo "════════════════════════════════════════════════════════════════"
        echo ""
    } >> "$REPORT_FILE"
fi

# Summary
{
    echo "SUMMARY"
    echo "─────────────────────────────────────────────────────────────"
    echo ""
    echo "Report generated: $(date)"
    echo "Report location: $REPORT_FILE"
    echo ""
    echo "To view report:"
    echo "  cat $REPORT_FILE"
    echo "  less $REPORT_FILE"
    echo ""
    echo "To run specific tests:"
    echo "  ./run_tests.sh unit"
    echo "  ./run_tests.sh integration"
    echo "  ./run_tests.sh e2e"
    echo ""
    echo "To generate coverage:"
    echo "  ./run_tests.sh --coverage"
    echo ""
    echo "════════════════════════════════════════════════════════════════"
} >> "$REPORT_FILE"

echo ""
echo -e "${GREEN}✓ Report generated successfully${NC}"
echo ""
echo "Report location: $REPORT_FILE"
echo ""
echo "To view:"
echo "  cat $REPORT_FILE"
echo "  less $REPORT_FILE"
echo ""

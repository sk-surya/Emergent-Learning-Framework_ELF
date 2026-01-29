#!/bin/bash
#
# Comprehensive test runner for semantic memory system
#
# Usage:
#   ./run_tests.sh              # Run all tests
#   ./run_tests.sh unit         # Run only unit tests
#   ./run_tests.sh integration  # Run only integration tests
#   ./run_tests.sh e2e          # Run only E2E tests
#   ./run_tests.sh --coverage   # Run with coverage report
#   ./run_tests.sh --verbose    # Run with verbose output
#

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TESTS_DIR="$SCRIPT_DIR"
DAEMON_URL="http://localhost:8741"
OLLAMA_URL="http://localhost:11434"

# Parse arguments
TEST_TYPE="all"
COVERAGE=false
VERBOSE=false
PARALLEL=false

while [[ $# -gt 0 ]]; do
    case $1 in
        unit|integration|e2e)
            TEST_TYPE="$1"
            shift
            ;;
        --coverage|-c)
            COVERAGE=true
            shift
            ;;
        --verbose|-v)
            VERBOSE=true
            shift
            ;;
        --parallel|-p)
            PARALLEL=true
            shift
            ;;
        --help|-h)
            echo "Usage: $0 [unit|integration|e2e] [--coverage] [--verbose] [--parallel]"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Semantic Memory Test Suite"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Check prerequisites
check_prereq() {
    local name=$1
    local url=$2
    local required=$3

    if curl -s "$url" > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC} $name is running"
        return 0
    else
        echo -e "${RED}✗${NC} $name is not running"
        if [ "$required" = "true" ]; then
            return 1
        fi
        return 0
    fi
}

echo "Checking prerequisites..."
DAEMON_OK=true
OLLAMA_OK=true

check_prereq "Ollama" "$OLLAMA_URL/api/tags" "false" || OLLAMA_OK=false
check_prereq "Semantic Daemon" "$DAEMON_URL/health" "false" || DAEMON_OK=false

echo ""

# Check Python dependencies
echo "Checking Python dependencies..."
if python3 -c "import pytest" 2>/dev/null; then
    echo -e "${GREEN}✓${NC} pytest installed"
else
    echo -e "${YELLOW}⚠${NC} pytest not found. Installing test dependencies..."
    pip3 install -r "$TESTS_DIR/requirements.txt" --quiet
fi

if python3 -c "import numpy" 2>/dev/null; then
    echo -e "${GREEN}✓${NC} numpy installed"
fi

if python3 -c "import flask" 2>/dev/null; then
    echo -e "${GREEN}✓${NC} flask installed"
fi

echo ""

# Determine what tests can run
SKIP_INTEGRATION=false
SKIP_E2E=false

if [ "$DAEMON_OK" = false ]; then
    SKIP_INTEGRATION=true
    SKIP_E2E=true
    echo -e "${YELLOW}⚠${NC} Daemon not running - integration and E2E tests will be skipped"
    echo "  Start with: ~/.claude/emergent-learning/semantic/start-daemon.sh --bg"
fi

if [ "$OLLAMA_OK" = false ]; then
    SKIP_E2E=true
    echo -e "${YELLOW}⚠${NC} Ollama not running - E2E tests will be skipped"
    echo "  Start with: ollama serve"
fi

echo ""

# Build pytest command
PYTEST_CMD="python3 -m pytest"
PYTEST_ARGS=()

# Add test directory based on type
case $TEST_TYPE in
    unit)
        PYTEST_ARGS+=("$TESTS_DIR/unit")
        echo -e "${BLUE}Running unit tests...${NC}"
        ;;
    integration)
        if [ "$SKIP_INTEGRATION" = true ]; then
            echo -e "${RED}Cannot run integration tests - daemon not running${NC}"
            exit 1
        fi
        PYTEST_ARGS+=("$TESTS_DIR/integration")
        echo -e "${BLUE}Running integration tests...${NC}"
        ;;
    e2e)
        if [ "$SKIP_E2E" = true ]; then
            echo -e "${RED}Cannot run E2E tests - system not ready${NC}"
            exit 1
        fi
        PYTEST_ARGS+=("$TESTS_DIR/e2e")
        echo -e "${BLUE}Running E2E tests...${NC}"
        ;;
    all)
        PYTEST_ARGS+=("$TESTS_DIR")
        echo -e "${BLUE}Running all tests...${NC}"

        # Add markers to skip unavailable tests
        if [ "$SKIP_INTEGRATION" = true ]; then
            PYTEST_ARGS+=("-m" "not integration and not e2e")
        elif [ "$SKIP_E2E" = true ]; then
            PYTEST_ARGS+=("-m" "not e2e")
        fi
        ;;
esac

# Add coverage if requested
if [ "$COVERAGE" = true ]; then
    PYTEST_ARGS+=("--cov=daemon" "--cov-report=term-missing" "--cov-report=html")
    echo "Coverage report will be generated"
fi

# Add verbosity
if [ "$VERBOSE" = true ]; then
    PYTEST_ARGS+=("-v" "-s")
else
    PYTEST_ARGS+=("-v")
fi

# Add parallel execution if requested
if [ "$PARALLEL" = true ]; then
    if python3 -c "import xdist" 2>/dev/null; then
        PYTEST_ARGS+=("-n" "auto")
        echo "Running tests in parallel"
    else
        echo -e "${YELLOW}⚠${NC} pytest-xdist not installed, running sequentially"
    fi
fi

# Add timeout
PYTEST_ARGS+=("--timeout=30")

echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""

# Run tests
cd "$TESTS_DIR"
$PYTEST_CMD "${PYTEST_ARGS[@]}"
TEST_EXIT_CODE=$?

echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""

# Report results
if [ $TEST_EXIT_CODE -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed!${NC}"

    if [ "$COVERAGE" = true ]; then
        echo ""
        echo "Coverage report generated:"
        echo "  HTML: $TESTS_DIR/htmlcov/index.html"
    fi

    echo ""
    echo "Test artifacts:"
    echo "  Test directory: $TESTS_DIR"
    echo "  Unit tests: $TESTS_DIR/unit/"
    echo "  Integration tests: $TESTS_DIR/integration/"
    echo "  E2E tests: $TESTS_DIR/e2e/"

    exit 0
else
    echo -e "${RED}✗ Some tests failed${NC}"

    echo ""
    echo "Troubleshooting:"
    echo "  - Check daemon logs: ~/.claude/emergent-learning/semantic/semantic-daemon.log"
    echo "  - Verify Ollama model: ollama list | grep nomic-embed-text"
    echo "  - Check daemon health: curl $DAEMON_URL/health"
    echo "  - Run with verbose output: $0 --verbose"

    exit $TEST_EXIT_CODE
fi

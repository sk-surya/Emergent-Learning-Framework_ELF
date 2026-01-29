#!/bin/bash
#
# Verify test setup for semantic memory system
#
# Checks that all prerequisites are in place for running tests
#

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

PASSED=0
FAILED=0
WARNINGS=0

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Test Setup Verification"
echo "════════════════════════════════════════════════════════════════"
echo ""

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
    ((WARNINGS++))
}

section() {
    echo ""
    echo -e "${BLUE}▶ $1${NC}"
}

# Check test structure
section "Test Structure"

if [ -d "unit" ]; then
    pass "unit/ directory exists"
else
    fail "unit/ directory missing"
fi

if [ -d "integration" ]; then
    pass "integration/ directory exists"
else
    fail "integration/ directory missing"
fi

if [ -d "e2e" ]; then
    pass "e2e/ directory exists"
else
    fail "e2e/ directory missing"
fi

if [ -d "fixtures" ]; then
    pass "fixtures/ directory exists"
else
    fail "fixtures/ directory missing"
fi

# Check test files
section "Test Files"

if [ -f "unit/test_daemon.py" ]; then
    pass "unit/test_daemon.py exists"
else
    fail "unit/test_daemon.py missing"
fi

if [ -f "integration/test_hooks.py" ]; then
    pass "integration/test_hooks.py exists"
else
    fail "integration/test_hooks.py missing"
fi

if [ -f "e2e/test_workflow.py" ]; then
    pass "e2e/test_workflow.py exists"
else
    fail "e2e/test_workflow.py missing"
fi

# Check configuration files
section "Configuration Files"

if [ -f "conftest.py" ]; then
    pass "conftest.py exists"
else
    fail "conftest.py missing"
fi

if [ -f "pytest.ini" ]; then
    pass "pytest.ini exists"
else
    fail "pytest.ini missing"
fi

if [ -f "requirements.txt" ]; then
    pass "requirements.txt exists"
else
    fail "requirements.txt missing"
fi

# Check scripts
section "Test Scripts"

if [ -x "run_tests.sh" ]; then
    pass "run_tests.sh is executable"
else
    fail "run_tests.sh missing or not executable"
fi

if [ -x "load_test.py" ]; then
    pass "load_test.py is executable"
else
    warn "load_test.py missing or not executable"
fi

if [ -x "generate_report.sh" ]; then
    pass "generate_report.sh is executable"
else
    warn "generate_report.sh missing or not executable"
fi

# Check Python dependencies
section "Python Dependencies"

check_python_module() {
    local module=$1
    local package=${2:-$1}

    if python3 -c "import $module" 2>/dev/null; then
        pass "$package installed"
        return 0
    else
        fail "$package not installed (pip3 install $package)"
        return 1
    fi
}

check_python_module "pytest" "pytest"
check_python_module "pytest_cov" "pytest-cov"
check_python_module "numpy" "numpy"
check_python_module "flask" "flask"
check_python_module "requests" "requests"

# Check optional dependencies
section "Optional Dependencies"

if python3 -c "import pytest_xdist" 2>/dev/null; then
    pass "pytest-xdist installed (parallel execution)"
else
    warn "pytest-xdist not installed (parallel execution unavailable)"
fi

if python3 -c "import pytest_benchmark" 2>/dev/null; then
    pass "pytest-benchmark installed"
else
    warn "pytest-benchmark not installed (benchmarking unavailable)"
fi

# Check system prerequisites
section "System Prerequisites"

# Check daemon module
DAEMON_PATH="../daemon.py"
if [ -f "$DAEMON_PATH" ]; then
    pass "daemon.py found"
else
    fail "daemon.py not found at $DAEMON_PATH"
fi

# Check Ollama
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    pass "Ollama is running"
else
    warn "Ollama not running (required for E2E tests)"
    echo "     Start with: ollama serve"
fi

# Check daemon
if curl -s http://localhost:8741/health > /dev/null 2>&1; then
    pass "Semantic daemon is running"
else
    warn "Semantic daemon not running (required for integration/E2E tests)"
    echo "     Start with: ~/.claude/emergent-learning/semantic/start-daemon.sh --bg"
fi

# Check hooks
section "Hook Installation"

if [ -e ~/.claude/hooks/UserPromptSubmit.sh ]; then
    pass "UserPromptSubmit.sh hook installed"
else
    warn "UserPromptSubmit.sh hook not installed (required for integration tests)"
fi

if [ -e ~/.claude/hooks/PreCompact.sh ]; then
    pass "PreCompact.sh hook installed"
else
    warn "PreCompact.sh hook not installed (required for integration tests)"
fi

# Check fixtures
section "Test Fixtures"

if [ -f "fixtures/sample_learnings.json" ]; then
    pass "sample_learnings.json exists"
else
    fail "sample_learnings.json missing"
fi

# Summary
echo ""
echo "════════════════════════════════════════════════════════════════"
echo -e "  Results: ${GREEN}$PASSED passed${NC}, ${RED}$FAILED failed${NC}, ${YELLOW}$WARNINGS warnings${NC}"
echo "════════════════════════════════════════════════════════════════"
echo ""

if [ $FAILED -eq 0 ]; then
    if [ $WARNINGS -eq 0 ]; then
        echo -e "${GREEN}✓ Test setup is complete!${NC}"
        echo ""
        echo "You can now run:"
        echo "  ./run_tests.sh              # All tests"
        echo "  ./run_tests.sh unit         # Unit tests only"
        echo "  ./run_tests.sh integration  # Integration tests"
        echo "  ./run_tests.sh e2e          # E2E tests"
        echo ""
    else
        echo -e "${YELLOW}⚠ Test setup is mostly complete with some warnings${NC}"
        echo ""
        echo "You can run unit tests:"
        echo "  ./run_tests.sh unit"
        echo ""
        if curl -s http://localhost:8741/health > /dev/null 2>&1 && curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
            echo "Integration and E2E tests should work:"
            echo "  ./run_tests.sh integration"
            echo "  ./run_tests.sh e2e"
        else
            echo "To run integration/E2E tests, start the required services:"
            echo "  ollama serve"
            echo "  ~/.claude/emergent-learning/semantic/start-daemon.sh --bg"
        fi
        echo ""
    fi
    exit 0
else
    echo -e "${RED}✗ Test setup is incomplete${NC}"
    echo ""
    echo "To complete setup:"
    echo "  1. Install missing Python packages: pip3 install -r requirements.txt"
    echo "  2. Ensure daemon.py exists in parent directory"
    echo "  3. Fix any missing test files"
    echo ""
    exit 1
fi

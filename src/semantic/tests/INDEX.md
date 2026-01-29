# Semantic Memory Test Suite - Index

Complete index of test files, utilities, and documentation.

## Quick Start

```bash
# Verify setup
./verify_setup.sh

# Run all tests
./run_tests.sh

# Run specific test type
./run_tests.sh unit|integration|e2e

# Generate report
./generate_report.sh
```

## Directory Structure

```
tests/
├── unit/                          # Unit tests (fast, isolated)
│   ├── __init__.py
│   └── test_daemon.py            # Daemon component tests
├── integration/                   # Integration tests (require daemon)
│   ├── __init__.py
│   └── test_hooks.py             # Hook chain tests
├── e2e/                          # End-to-end tests (full system)
│   ├── __init__.py
│   └── test_workflow.py          # Complete workflow tests
├── fixtures/                      # Test data and fixtures
│   └── sample_learnings.json     # Sample learning data
├── conftest.py                   # Shared pytest configuration
├── pytest.ini                    # Pytest settings
├── requirements.txt              # Test dependencies
├── __init__.py                   # Package init
├── run_tests.sh                  # Main test runner
├── verify_setup.sh               # Setup verification
├── generate_report.sh            # Report generator
├── load_test.py                  # Load testing utility
├── README.md                     # Comprehensive guide
├── TEST_COVERAGE.md              # Coverage report
└── INDEX.md                      # This file
```

## Test Files

### Unit Tests (tests/unit/)

**test_daemon.py** (50+ tests)
- Location: `tests/unit/test_daemon.py`
- Purpose: Test daemon functions in isolation
- Dependencies: None (uses mocking)
- Run: `pytest tests/unit/test_daemon.py -v`

Test classes:
- `TestDatabase` - Database schema and initialization
- `TestEmbedding` - Embedding functions and cosine similarity
- `TestHealthEndpoint` - Health check endpoint
- `TestStoreEndpoint` - Learning storage endpoint
- `TestRecallEndpoint` - Memory recall endpoint
- `TestStatsEndpoint` - Statistics endpoint
- `TestMigrationEndpoint` - Migration endpoint

### Integration Tests (tests/integration/)

**test_hooks.py** (25+ tests)
- Location: `tests/integration/test_hooks.py`
- Purpose: Test hook chain and daemon interaction
- Dependencies: Daemon running
- Run: `pytest tests/integration/test_hooks.py -v`

Test classes:
- `TestUserPromptSubmitHook` - User prompt hook behavior
- `TestPreCompactHook` - Pre-compact hook behavior
- `TestStopHook` - Stop hook and session capture
- `TestHookIntegration` - End-to-end hook flow
- `TestHookErrorHandling` - Error handling and edge cases

### E2E Tests (tests/e2e/)

**test_workflow.py** (30+ tests)
- Location: `tests/e2e/test_workflow.py`
- Purpose: Test complete user workflows
- Dependencies: Full system (Ollama + Daemon)
- Run: `pytest tests/e2e/test_workflow.py -v`

Test classes:
- `TestCompleteWorkflow` - End-to-end user flows
- `TestEmbeddingQuality` - Embedding quality validation
- `TestSystemHealth` - System health monitoring
- `TestPerformance` - Performance benchmarks
- `TestErrorHandling` - Error recovery

## Utilities

### run_tests.sh
**Main test runner script**

Usage:
```bash
./run_tests.sh [unit|integration|e2e] [--coverage] [--verbose] [--parallel]
```

Features:
- Automatic prerequisite checking
- Test type selection
- Coverage generation
- Parallel execution
- Detailed reporting

Examples:
```bash
./run_tests.sh                    # Run all tests
./run_tests.sh unit              # Unit tests only
./run_tests.sh --coverage        # With coverage
./run_tests.sh e2e --verbose     # E2E with verbose output
```

### verify_setup.sh
**Setup verification script**

Usage:
```bash
./verify_setup.sh
```

Checks:
- Test structure (directories, files)
- Python dependencies
- System prerequisites (Ollama, daemon)
- Hook installation
- Test fixtures

### generate_report.sh
**Comprehensive report generator**

Usage:
```bash
./generate_report.sh
```

Generates:
- System status check
- All test results
- Database statistics
- Coverage summary
- Timestamped report file

Output: `reports/test_report_YYYYMMDD_HHMMSS.txt`

### load_test.py
**Load testing utility**

Usage:
```bash
python3 load_test.py [options]

Options:
  --concurrent N     Number of concurrent workers (default: 5)
  --requests N       Total number of requests (default: 50)
  --store-only       Only test store operations
  --recall-only      Only test recall operations
  --quick            Quick test (10 concurrent, 20 requests)
```

Features:
- Concurrent request testing
- Latency measurement
- Throughput calculation
- Performance assessment
- Detailed statistics (mean, median, percentiles)

Examples:
```bash
./load_test.py --quick
./load_test.py --concurrent 10 --requests 100
./load_test.py --store-only --concurrent 20 --requests 200
```

## Configuration Files

### conftest.py
**Shared pytest configuration**

Provides:
- Fixtures for all tests
- Helper functions
- Custom pytest markers
- Report header customization
- Session-scoped setup

Key fixtures:
- `daemon_url` - Daemon URL
- `ollama_url` - Ollama URL
- `temp_sqlite_db` - Temporary test database
- `sample_learnings` - Sample test data
- `mock_embedding` - Mock embedding vector

### pytest.ini
**Pytest configuration**

Settings:
- Test discovery patterns
- Output options
- Test markers
- Timeout settings
- Coverage settings

Markers:
- `unit` - Fast, isolated tests
- `integration` - Requires daemon
- `e2e` - Requires full system
- `slow` - Long-running tests

### requirements.txt
**Python dependencies**

Required:
- pytest>=7.4.0
- pytest-cov>=4.1.0
- pytest-timeout>=2.1.0
- pytest-mock>=3.11.1
- requests>=2.31.0
- numpy>=1.24.0
- Flask>=2.3.0

Optional:
- pytest-xdist>=3.3.0 (parallel execution)
- pytest-benchmark>=4.0.0 (benchmarking)

Install:
```bash
pip3 install -r requirements.txt
```

## Test Data

### fixtures/sample_learnings.json
**Sample test data**

Contains: 10 diverse learnings covering:
- Heuristics (4)
- Successes (3)
- Failures (2)
- Various domains (database, testing, devops, ml, etc.)

Usage:
```python
@pytest.fixture
def sample_learnings():
    with open("fixtures/sample_learnings.json") as f:
        return json.load(f)
```

## Documentation

### README.md
**Comprehensive test guide**

Sections:
- Quick start
- Test structure
- Prerequisites
- Test categories
- Running tests
- Test markers
- Coverage
- Troubleshooting
- Performance benchmarks

### TEST_COVERAGE.md
**Coverage report**

Includes:
- Test statistics (105+ test cases)
- Component coverage breakdown
- Coverage by test type
- Coverage gaps analysis
- Test quality metrics
- Future improvements

### INDEX.md
**This file**

Purpose: Central index and reference for all test files

## Running Tests

### By Type
```bash
# Unit tests (fast, no dependencies)
pytest tests/unit/ -v

# Integration tests (requires daemon)
pytest tests/integration/ -v

# E2E tests (requires full system)
pytest tests/e2e/ -v
```

### By File
```bash
pytest tests/unit/test_daemon.py -v
pytest tests/integration/test_hooks.py -v
pytest tests/e2e/test_workflow.py -v
```

### By Class
```bash
pytest tests/unit/test_daemon.py::TestEmbedding -v
pytest tests/integration/test_hooks.py::TestUserPromptSubmitHook -v
pytest tests/e2e/test_workflow.py::TestCompleteWorkflow -v
```

### By Test Name
```bash
pytest tests/unit/test_daemon.py::TestEmbedding::test_cosine_similarity_identical_vectors -v
pytest -k "similarity" -v  # Run all tests matching "similarity"
```

### By Marker
```bash
pytest -m unit -v           # Only unit tests
pytest -m "not e2e" -v      # Skip E2E tests
pytest -m "not slow" -v     # Skip slow tests
```

### With Options
```bash
pytest -v                   # Verbose output
pytest -v -s                # Show print statements
pytest --tb=short           # Short traceback
pytest --tb=no              # No traceback
pytest --maxfail=1          # Stop after first failure
pytest -x                   # Stop on first failure
pytest --lf                 # Run last failed tests
pytest --ff                 # Run failed tests first
```

### With Coverage
```bash
pytest --cov=daemon                          # Coverage for daemon
pytest --cov=daemon --cov-report=html        # HTML report
pytest --cov=daemon --cov-report=term-missing # Show missing lines
```

### Parallel Execution
```bash
pytest -n auto              # Use all CPUs
pytest -n 4                 # Use 4 workers
```

## Test Output

### Standard Output
- Green ✓ for passed tests
- Red ✗ for failed tests
- Yellow SKIPPED for skipped tests
- Test name and status
- Execution time

### Coverage Report
- HTML: `htmlcov/index.html`
- Terminal: Shows line coverage percentage
- Missing: Shows uncovered lines

### Generated Reports
- Location: `tests/reports/`
- Format: `test_report_YYYYMMDD_HHMMSS.txt`
- Contains: Complete test run with system status

## Troubleshooting

### Tests Skipped
**Issue**: Integration/E2E tests skipped

**Solution**:
```bash
# Check system status
./verify_setup.sh

# Start Ollama
ollama serve

# Start daemon
~/.claude/emergent-learning/semantic/start-daemon.sh --bg
```

### Import Errors
**Issue**: Cannot import daemon module

**Solution**: Run from tests directory
```bash
cd ~/.claude/emergent-learning/semantic/tests
pytest -v
```

### Slow Tests
**Issue**: Tests running slowly

**Solution**:
```bash
# Run only fast tests
pytest -m "not slow" -v

# Run in parallel
pytest -n auto -v

# Skip E2E tests
pytest -m "not e2e" -v
```

### Database Locked
**Issue**: Database locked errors

**Solution**:
```bash
# Stop daemon
pkill -f "semantic.*daemon"

# Clean locks
rm -f ~/.claude/emergent-learning/semantic/*.db-*

# Restart
~/.claude/emergent-learning/semantic/start-daemon.sh --bg
```

## Performance Expectations

### Test Execution Time
- Unit tests: <10s
- Integration tests: <30s
- E2E tests: <60s
- Full suite: <2min

### Load Test Performance
- Store latency: <3s (p95)
- Recall latency: <3s (p95)
- Throughput: >5 req/s
- Success rate: >95%

## Best Practices

### Before Committing
```bash
# Verify setup
./verify_setup.sh

# Run relevant tests
./run_tests.sh unit

# Check coverage
./run_tests.sh --coverage
```

### Before Deploying
```bash
# Run full suite
./run_tests.sh

# Generate report
./generate_report.sh

# Load test
./load_test.py --concurrent 10 --requests 100
```

### When Adding Features
1. Write unit tests first
2. Add integration tests for interactions
3. Add E2E tests for workflows
4. Update documentation
5. Run full suite

### When Debugging
```bash
# Run specific test with output
pytest tests/path/to/test.py::test_name -v -s

# Show full traceback
pytest tests/path/to/test.py::test_name -v --tb=long

# Drop into debugger on failure
pytest tests/path/to/test.py::test_name -v --pdb
```

## CI/CD Integration

### GitHub Actions Example
```yaml
- name: Install dependencies
  run: pip install -r tests/requirements.txt

- name: Run tests
  run: |
    cd tests
    pytest -v -m "not e2e" --cov=daemon --cov-report=xml

- name: Upload coverage
  uses: codecov/codecov-action@v3
```

### GitLab CI Example
```yaml
test:
  script:
    - pip install -r tests/requirements.txt
    - cd tests
    - pytest -v --cov=daemon --cov-report=term
```

## Support

### Getting Help
1. Read README.md for detailed guide
2. Run verify_setup.sh for diagnostics
3. Check TEST_COVERAGE.md for coverage info
4. Review test files for examples

### Reporting Issues
Include:
- Test output with `-v` flag
- System info from verify_setup.sh
- Daemon logs if relevant
- Steps to reproduce

## Version History

- **v1.0.0** (2024-01-29)
  - Initial test suite
  - 105+ test cases
  - ~94% code coverage
  - Complete documentation
  - Load testing utility
  - Report generation

## Future Plans

- Add performance regression tests
- Add property-based testing
- Add mutation testing
- Add security testing
- Add chaos engineering tests

---

**Last Updated**: 2024-01-29
**Maintainer**: ELF Test Automator
**Status**: Production Ready

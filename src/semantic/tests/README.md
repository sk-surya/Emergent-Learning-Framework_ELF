# Semantic Memory Test Suite

Comprehensive test suite for the ELF Semantic Memory System.

## Overview

This test suite provides complete coverage of the semantic memory system:

- **Unit tests** - Test individual functions in isolation
- **Integration tests** - Test hook chain and daemon interaction
- **E2E tests** - Test complete workflows from user interaction to recall

## Quick Start

```bash
# Install test dependencies
pip3 install -r requirements.txt

# Run all tests
./run_tests.sh

# Run specific test types
./run_tests.sh unit
./run_tests.sh integration
./run_tests.sh e2e

# Run with coverage
./run_tests.sh --coverage

# Run with verbose output
./run_tests.sh --verbose
```

## Test Structure

```
tests/
├── unit/                   # Unit tests (fast, isolated)
│   └── test_daemon.py     # Daemon function tests
├── integration/            # Integration tests (require daemon)
│   └── test_hooks.py      # Hook chain tests
├── e2e/                    # End-to-end tests (full system)
│   └── test_workflow.py   # Complete workflow tests
├── fixtures/               # Test data
│   └── sample_learnings.json
├── conftest.py            # Shared pytest configuration
├── pytest.ini             # Pytest settings
├── requirements.txt       # Test dependencies
├── run_tests.sh          # Test runner script
└── README.md             # This file
```

## Prerequisites

### For Unit Tests
- Python 3.8+
- pytest
- numpy
- flask

### For Integration Tests
- Semantic daemon running (`start-daemon.sh --bg`)
- Hooks installed

### For E2E Tests
- Ollama running with nomic-embed-text model
- Semantic daemon running
- Complete ELF setup

## Test Categories

### Unit Tests (`tests/unit/`)

Test individual components in isolation:

**TestDatabase**
- Schema creation and validation
- WAL mode configuration
- Index creation

**TestEmbedding**
- Ollama API calls
- Cosine similarity calculations
- Error handling

**TestHealthEndpoint**
- Health check functionality
- Ollama status detection
- Configuration info

**TestStoreEndpoint**
- Learning storage
- Duplicate detection
- Input validation

**TestRecallEndpoint**
- Semantic search
- Similarity filtering
- Result sorting

**TestStatsEndpoint**
- Database statistics
- Learning counts by type
- Recent activity tracking

Run with:
```bash
pytest unit/ -v
```

### Integration Tests (`tests/integration/`)

Test interactions between components:

**TestUserPromptSubmitHook**
- Hook execution
- Keyword extraction
- Daemon communication
- Error handling

**TestPreCompactHook**
- Hook execution
- Message output

**TestStopHook**
- Session capture
- Transcript conversion
- Directory structure creation

**TestHookIntegration**
- End-to-end memory flow
- Health check integration

Run with:
```bash
# Requires daemon running
pytest integration/ -v
```

### E2E Tests (`tests/e2e/`)

Test complete workflows:

**TestCompleteWorkflow**
- Store and recall workflow
- Similar query handling
- Duplicate detection
- Context filtering

**TestEmbeddingQuality**
- Identical text similarity (>0.95)
- Related concepts similarity (0.3-0.8)
- Unrelated text similarity (<0.4)

**TestSystemHealth**
- Health endpoint completeness
- Stats endpoint completeness
- Database growth tracking

**TestPerformance**
- Store latency (<3s)
- Recall latency (<3s)
- Concurrent requests
- Large database performance

**TestErrorHandling**
- Invalid JSON
- Missing fields
- Invalid parameters

Run with:
```bash
# Requires full system running
pytest e2e/ -v
```

## Running Tests

### Basic Usage

```bash
# All tests
./run_tests.sh

# Specific type
./run_tests.sh unit
./run_tests.sh integration
./run_tests.sh e2e
```

### Advanced Options

```bash
# With coverage report
./run_tests.sh --coverage

# Verbose output
./run_tests.sh --verbose

# Parallel execution (requires pytest-xdist)
./run_tests.sh --parallel

# Combine options
./run_tests.sh integration --verbose --coverage
```

### Direct pytest Usage

```bash
# Run all tests
pytest -v

# Run specific test file
pytest tests/unit/test_daemon.py -v

# Run specific test class
pytest tests/unit/test_daemon.py::TestEmbedding -v

# Run specific test
pytest tests/unit/test_daemon.py::TestEmbedding::test_cosine_similarity_identical_vectors -v

# Run with markers
pytest -m "not e2e"  # Skip E2E tests
pytest -m "unit"     # Only unit tests

# Run with coverage
pytest --cov=daemon --cov-report=html

# Run in parallel
pytest -n auto
```

## Test Markers

Tests are marked with pytest markers:

- `@pytest.mark.unit` - Fast, isolated tests
- `@pytest.mark.integration` - Requires daemon
- `@pytest.mark.e2e` - Requires full system
- `@pytest.mark.slow` - Long-running tests

Use markers to control test execution:
```bash
pytest -m "not slow"          # Skip slow tests
pytest -m "unit or integration" # Only unit and integration
pytest -m "not e2e"            # Skip E2E tests
```

## Coverage

Generate coverage reports:

```bash
# Run with coverage
./run_tests.sh --coverage

# View HTML report
open htmlcov/index.html

# Terminal report
pytest --cov=daemon --cov-report=term-missing
```

## Fixtures

### Sample Data
- `sample_learnings.json` - 10 example learnings for testing

### Pytest Fixtures
- `daemon_url` - Daemon URL configuration
- `ollama_url` - Ollama URL configuration
- `temp_sqlite_db` - Temporary test database
- `sample_learnings` - Load sample learning data
- `mock_embedding` - Mock embedding vector

## Troubleshooting

### Tests Skipped

**Problem**: Integration/E2E tests skipped

**Solution**: Ensure prerequisites are running
```bash
# Start Ollama
ollama serve

# Pull embedding model
ollama pull nomic-embed-text

# Start daemon
~/.claude/emergent-learning/semantic/start-daemon.sh --bg

# Verify system
curl http://localhost:8741/health
```

### Import Errors

**Problem**: Cannot import daemon module

**Solution**: Run tests from tests directory
```bash
cd ~/.claude/emergent-learning/semantic/tests
pytest -v
```

### Timeout Errors

**Problem**: Tests timing out

**Solution**: Check system performance
```bash
# Increase timeout
pytest --timeout=60

# Check daemon logs
tail -f ~/.claude/emergent-learning/semantic/semantic-daemon.log

# Check Ollama
curl http://localhost:11434/api/tags
```

### Database Locked

**Problem**: Database locked errors

**Solution**: Stop conflicting processes
```bash
# Stop daemon
pkill -f "semantic.*daemon"

# Clean up locks
rm -f ~/.claude/emergent-learning/semantic/*.db-*

# Restart daemon
~/.claude/emergent-learning/semantic/start-daemon.sh --bg
```

## Test Coverage Goals

| Component | Goal | Current |
|-----------|------|---------|
| Daemon endpoints | 90%+ | TBD |
| Hook scripts | 80%+ | TBD |
| Embedding functions | 95%+ | TBD |
| Error handling | 85%+ | TBD |

Run coverage to see current status:
```bash
./run_tests.sh --coverage
```

## Continuous Integration

For CI/CD integration:

```yaml
# Example GitHub Actions workflow
- name: Run tests
  run: |
    cd tests
    pip install -r requirements.txt
    pytest -v -m "not e2e" --cov=daemon --cov-report=xml
```

## Contributing

When adding new features:

1. Write unit tests first
2. Add integration tests for interactions
3. Add E2E tests for user-facing workflows
4. Update this README with new test coverage
5. Ensure all tests pass before committing

## Performance Benchmarks

Expected performance (on typical hardware):

- Unit tests: <10s total
- Integration tests: <30s total
- E2E tests: <60s total
- Full suite: <2min total

If tests are slower, investigate:
- Ollama performance
- Database size (use test database)
- Network timeouts

## Further Reading

- [pytest documentation](https://docs.pytest.org/)
- [Semantic Memory Architecture](../ARCHITECTURE.txt)
- [Implementation Guide](../IMPLEMENTATION.md)
- [Deployment Checklist](../DEPLOYMENT_CHECKLIST.md)

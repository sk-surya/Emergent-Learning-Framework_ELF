# Quick Reference - Semantic Memory Tests

## One-Liners

```bash
# Verify setup
./verify_setup.sh

# Run all tests
./run_tests.sh

# Unit tests only (fast)
./run_tests.sh unit

# With coverage
./run_tests.sh --coverage

# Load test
./load_test.py --quick

# Generate report
./generate_report.sh
```

## Test Commands

```bash
# By type
pytest unit/ -v                          # Unit tests
pytest integration/ -v                   # Integration tests
pytest e2e/ -v                          # E2E tests

# By marker
pytest -m "not e2e" -v                  # Skip E2E
pytest -m unit -v                       # Unit only

# Specific file
pytest unit/test_daemon.py -v

# Specific test
pytest unit/test_daemon.py::TestEmbedding::test_cosine_similarity -v

# With coverage
pytest --cov=daemon --cov-report=html

# Parallel
pytest -n auto
```

## Test Structure

```
tests/
├── unit/test_daemon.py           # 50+ tests, daemon functions
├── integration/test_hooks.py     # 25+ tests, hook chain
├── e2e/test_workflow.py          # 30+ tests, complete flows
├── fixtures/sample_learnings.json # Test data
├── conftest.py                   # Shared fixtures
└── [scripts]                     # Utilities
```

## Coverage

| Component | Coverage | Tests |
|-----------|----------|-------|
| Database | 100% | 3 |
| Embeddings | 100% | 8 |
| Endpoints | 95%+ | 15 |
| Hooks | 90%+ | 14 |
| Workflows | 100% | 18 |
| **Total** | **~94%** | **105+** |

## Prerequisites

**Unit tests**: None (mocked)
**Integration tests**: Daemon running
**E2E tests**: Ollama + Daemon running

Start services:
```bash
ollama serve
~/.claude/emergent-learning/semantic/start-daemon.sh --bg
```

## Performance Targets

- Store latency: <3s
- Recall latency: <3s
- Throughput: >5 req/s
- Success rate: >95%

## Common Issues

**Tests skipped**: Start Ollama and daemon
**Import errors**: Run from tests/ directory
**Database locked**: Stop daemon, remove locks
**Slow tests**: Use `-m "not slow"`

## Files

- `README.md` - Full guide
- `INDEX.md` - File reference
- `TEST_COVERAGE.md` - Coverage details
- `QUICKREF.md` - This file

## Help

```bash
./verify_setup.sh       # Check what's missing
pytest --help           # Pytest options
./run_tests.sh --help   # Runner options
```

# Development Setup

## Prerequisites

- Python 3.12+
- UV package manager

## Installation

```bash
# Clone the repository
cd cache-sdk

# Create virtual environment and install dependencies
uv venv
uv sync --all-extras

# Activate virtual environment
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_analyzer.py -v

# Run with coverage
pytest tests/ --cov=src/cache_sdk
```

## Code Quality

```bash
# Format code
black src/ tests/ examples/

# Lint
ruff check src/ tests/ examples/

# Type check
mypy src/cache_sdk
```

## Building & Publishing

```bash
# Build distribution
python -m build

# Upload to PyPI (requires credentials)
twine upload dist/*
```

## Project Structure

```
cache-sdk/
├── src/cache_sdk/          # Main package
│   ├── core/               # Core analysis, config, structures
│   ├── clients/            # Provider client wrappers
│   ├── strategies/         # Provider-specific caching strategies
│   ├── metrics/            # Metrics collection
│   └── utils/              # Utility functions
├── tests/                  # Test suite (23 tests)
├── examples/               # Usage examples
├── docs/                   # Documentation
├── pyproject.toml          # Project config (using hatchling)
└── README.md               # Main README
```

## Key Files

- **pyproject.toml**: Project metadata, dependencies, build config
- **src/cache_sdk/__init__.py**: Main public API
- **src/cache_sdk/core/analyzer.py**: Cache analysis logic
- **src/cache_sdk/strategies/**: Provider-specific strategies
- **src/cache_sdk/clients/**: Provider client wrappers

## Adding New Providers

1. Create `src/cache_sdk/strategies/{provider}_strategy.py` implementing `CacheStrategy`
2. Create `src/cache_sdk/clients/{provider}.py` implementing client wrapper
3. Add tests for strategy and client
4. Update `src/cache_sdk/clients/__init__.py` to export new client
5. Add example in `examples/`

## Documentation

- **docs/getting_started.md**: Quick start guide
- **docs/api_reference.md**: API documentation
- **examples/**: Working code examples

## CI/CD

The project is configured for:
- Automated testing with pytest
- Code formatting with black
- Linting with ruff
- Type checking with mypy

Future: GitHub Actions for automated CI/CD

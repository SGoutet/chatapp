#!/bin/bash
# Run all tests with uv

echo "Running pytest with coverage using uv..."
uv run pytest tests/ -v --cov=. --cov-report=term-missing --cov-report=html

echo "Done! Check htmlcov/index.html for coverage report"

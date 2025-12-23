#!/bin/bash
# Run all checks: format, lint, test with uv

echo "=== Running All Checks ==="
echo ""

echo "1. Formatting code..."
uv run black . --line-length 88
echo ""

echo "2. Running linters..."
uv run bandit -r . -f json -o bandit-report.json || true
uv run flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics || true
echo ""

echo "3. Running tests..."
uv run pytest tests/ -v --cov=. --cov-report=term-missing
echo ""

echo "=== All checks complete! ==="

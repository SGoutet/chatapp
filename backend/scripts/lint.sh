#!/bin/bash
# Run all linters with uv

echo "Running Bandit security linter..."
uv run bandit -r . -f json -o bandit-report.json || true
echo "Bandit report saved to bandit-report.json"

echo "Running Flake8 linter..."
uv run flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics || true

echo "Done!"

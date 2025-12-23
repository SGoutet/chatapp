#!/bin/bash
# Format code with Black using uv

echo "Formatting Python code with Black using uv..."
uv run black . --line-length 88

echo "Done!"

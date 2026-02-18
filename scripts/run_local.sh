#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "==> Creating virtual environment with uv..."
uv venv

echo "==> Installing project dependencies..."
uv pip install -e ".[dev]"

echo "==> Creating data directory..."
mkdir -p data

echo "==> Starting Dagster dev server..."
echo "    Open http://localhost:3000 in your browser"
uv run dagster dev -f definitions.py

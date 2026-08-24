#!/usr/bin/env bash
# Idempotent macOS bootstrap for Authorship Engine.
set -euo pipefail

say() { printf '\n==> %s\n' "$1"; }

say "Xcode command line tools"
xcode-select -p >/dev/null 2>&1 || xcode-select --install || true

have() { command -v "$1" >/dev/null 2>&1; }

if ! have brew; then
  say "Homebrew missing — install from https://brew.sh then re-run"
  exit 1
fi

for pkg in git python node; do
  have "${pkg}" || brew install "${pkg}"
done

if ! have ollama; then
  say "Installing Ollama"
  brew install ollama
fi

say "Ollama service"
pgrep -x ollama >/dev/null 2>&1 || { ollama serve >/dev/null 2>&1 & sleep 3; }

say "Models"
ollama list | grep -q "llama3.2:3b" || ollama pull llama3.2:3b
# optional better quality on 16GB+:
# ollama pull qwen3:8b

say "Python venv + deps"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt

say "Web deps"
(cd web && [ -d node_modules ] || npm install)

say "Database"
mkdir -p data   # created automatically on first API start too

say "Done. Run: make dev"

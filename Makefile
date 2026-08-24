API_PORT ?= 8000
WEB_PORT ?= 3000
PY := .venv/bin/python

.PHONY: setup dev api web test lint typecheck benchmark clean

setup:
	python3 -m venv .venv
	$(PY) -m pip install -q -r requirements.txt
	cd web && npm install

api:
	$(PY) -m uvicorn app.main:app --app-dir apps/api --port $(API_PORT)

web:
	cd web && npm run dev

dev:
	$(MAKE) -j2 api web

test:
	$(PY) -m pytest apps/api/tests -q

lint:
	$(PY) -m ruff check apps/api

typecheck:
	$(PY) -m mypy apps/api/app --ignore-missing-imports
	cd web && npm run typecheck

benchmark:
	$(PY) scripts/bench.py

clean:
	rm -rf .pytest_cache .ruff_cache .mypy_cache web/.next
	find . -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true

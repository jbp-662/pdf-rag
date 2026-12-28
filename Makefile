.PHONY: install lint format test licenses check split qdrant-up qdrant-down

install:        ## create .venv and install all dependencies from uv.lock
	uv sync

lint:           ## check style and common bugs
	uv run ruff check .
	uv run ruff format --check .

format:         ## auto-fix style
	uv run ruff check --fix .
	uv run ruff format .

test:
	uv run pytest

licenses:       ## fail if any runtime dependency has a license that conflicts with MIT
	./scripts/check_licenses.sh

check: lint test licenses   ## everything CI runs

split:          ## split source PDFs into one PDF per document (see data/README.md)
	uv run pdf-rag-split

qdrant-up:
	docker compose up -d qdrant

qdrant-down:
	docker compose down

.PHONY: install test lint docs check demo
# Use the project venv when it exists, so `make check` works without activating it.
PY ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
install: ; $(PY) -m pip install -e ".[dev]"
test: ; $(PY) -m pytest -q
lint: ; $(PY) -m ruff check src tests
docs: ; $(PY) -m pytest -q -m docs
check: lint test docs
demo: ; $(PY) -m copilot.cli samples/rfp-retail-analytics.md -o out/sample-proposal.md

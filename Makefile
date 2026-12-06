.PHONY: install test lint docs check demo
install: ; pip install -e ".[dev]"
test: ; pytest -q
lint: ; ruff check src tests
docs: ; pytest -q -m docs
check: lint test docs
demo: ; copilot samples/rfp-retail-analytics.md -o out/sample-proposal.md

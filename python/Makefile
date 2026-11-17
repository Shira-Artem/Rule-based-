PYTHON ?= python

.PHONY: install run scenarios test lint check
install:
	$(PYTHON) -m pip install -r requirements.txt
run:
	$(PYTHON) -m game.main
scenarios:
	$(PYTHON) -m game.scenarios_run --all
test:
	$(PYTHON) -m pytest
test-lint:
	$(PYTHON) -m ruff check src tests
check: test
	$(PYTHON) -m ruff check src tests

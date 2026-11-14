.PHONY: install test run clean

install:
	pip install -e ".[dev]"

test:
	pytest -v

run:
	python3 -m klause.main

clean:
	rm -rf build dist *.egg-info .pytest_cache
	find . -type d -name "__pycache__" -exec rm -rf {} +
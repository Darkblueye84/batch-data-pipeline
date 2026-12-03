.PHONY: run test lint

VENV ?= .venv
PY := $(VENV)/bin/python

$(VENV)/bin/activate:
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install -U pip
	$(VENV)/bin/pip install -r requirements.txt

run: $(VENV)/bin/activate
	$(PY) -m pipeline.run --input samples/events.csv --output /tmp/batch-out --report /tmp/batch-report.json

test: $(VENV)/bin/activate
	$(PY) -m pytest -q tests

lint: $(VENV)/bin/activate
	$(PY) -m compileall pipeline tests
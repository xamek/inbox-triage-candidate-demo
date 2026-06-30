.PHONY: install run eval test

install:
	pip install -r requirements.txt

run:
	uvicorn api:app --port 8000

eval:
	python eval.py

test:
	python -m pytest -q

.PHONY: install init test lint chat rapport clean

install:
	pip install -r requirements.txt

init:
	python main.py init

test:
	pytest -q

lint:
	ruff check .

chat:
	python main.py chat

rapport:
	python main.py rapport --sortie data/rapport.md

clean:
	rm -rf __pycache__ */__pycache__ .pytest_cache .ruff_cache

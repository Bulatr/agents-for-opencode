.PHONY: install test lint typecheck run docker-build docker-run api

install:
	pip install -r requirements.txt

test:
	pytest -v

lint:
	ruff check agents/

typecheck:
	mypy agents/

run:
	python -m agents run

api:
	python -m agents api

docker-build:
	docker build -t agents .

docker-run:
	docker run -it agents
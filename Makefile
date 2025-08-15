venv:
	python -m venv .venv

activate:
	source .venv/bin/activate

install:
	pip install -r requirements.txt

run:
	python run_server.py

run_agent:
	adk run customer_service
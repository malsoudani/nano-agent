SHELL := /bin/bash
VENV_DIR := .venv
PYTHON := python3

.PHONY: venv activate clean


# Create virtual environment
venv:
	@echo "Creating virtual environment in $(VENV_DIR)..."
	$(PYTHON) -m venv $(VENV_DIR)
	@echo "Virtual environment created."	

# Database functions
setup-db:
	./backend/scripts/setup_db.sh

migrate:
	python3 manage.py migrate

migrations:
	python3 manage.py makemigrations

reset-db:
	python3 manage.py reset_db --noinput
	echo "database has been reset"

backup-db:
	python3 manage.py upload_demo_data

restore-db:
	python3 manage.py load_demo_data

shell:
	python3 manage.py shell_plus

dbshell:
	python3 manage.py dbshell

# App functions
dev: activate
	python3 manage.py runserver

dev-celery:
	cd backend && celery -A backend.celery worker -E -Q user_waiting -l DEBUG -Ofair --concurrency=2 --max-tasks-per-child=10

dev-celery-beat:
	cd backend && celery -A backend.celery beat -l DEBUG --max-interval 10

# Test functions
test-unit:
	pytest tests/unit

test-api:
	pytest tests/api

test-api-fast:
	pytest tests/api --reuse-db

test-backend:
	pytest tests/backend

test-backend-fast:
	pytest tests/backend --reuse-db

# Utility functions
deploy-backend:
	python3 -m infra.tools.ops deploy backend

deploy-backend-full:
	python3 -m infra.tools.ops deploy backend_full

deploy-frontend:
	python3 -m infra.tools.ops deploy frontend

deploy-landing-page:
	python3 landing-page/deploy.py
	echo "landing page has been deployed"

ssh:
	python3 -m infra.tools.ops utils ssh


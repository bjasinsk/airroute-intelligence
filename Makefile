#################################################################################
# GLOBALS                                                                       #
#################################################################################

PROJECT_NAME = tass
PYTHON_VERSION = 3.11
PYTHON_INTERPRETER = uv run python

#################################################################################
# COMMANDS                                                                      #
#################################################################################


## Install Python dependencies
.PHONY: requirements
requirements:
	uv sync --frozen
	uv tool install pre-commit
	uv run pre-commit install
	uv tool install ruff


## Run tests
.PHONY: test
test:
	uv run pytest tests

## Start frontend locally
.PHONY: start-frontend
start-frontend:
	uv run streamlit run tass/app/frontend/SkyFinder.py

## Start backend locally
.PHONY: start-backend
start-backend:
	uv run uvicorn tass.app.backend.main:app --reload

## Delete all compiled Python files
.PHONY: clean
clean:
	find . -type f -name "*.py[co]" -delete
	find . -type d -name "__pycache__" -delete

## Delete all zip files
.PHONY: clean-zip
clean-zip:
	find . -type f -name "*.zip" -delete

## Lint using ruff (use `make format` to do formatting)
.PHONY: lint
lint:
	ruff format --check
	ruff check

## Format source code with ruff
.PHONY: format
format:
	ruff check --fix
	ruff format

## Copy .env.example to .env if .env does not exist
.PHONY: setup-env
setup-env:
	@if [ ! -f .env ]; then \
		cp .env.example .env && \
		echo ".env file created from .env.example."; \
	else \
		echo ".env file already exists."; \
	fi

## Set up Python interpreter environment
.PHONY: create_environment
create_environment:
	uv venv --python $(PYTHON_VERSION)
	@echo ">>> New uv virtual environment created. Activate with:"
	@echo ">>> Windows: .\\\\.venv\\\\Scripts\\\\activate"
	@echo ">>> Unix/macOS: source ./.venv/bin/activate"

#################################################################################
# DOCKER COMMANDS                                                               #
#################################################################################

## Build all Docker images
.PHONY: docker-build
docker-build:
	@echo "Building Docker images..."
	docker-compose build

## Build Docker images without cache
.PHONY: docker-build-no-cache
docker-build-no-cache:
	@echo "Building Docker images (no cache)..."
	docker-compose build --no-cache

## Start all Docker services
.PHONY: docker-up
docker-up:
	@echo "Starting services..."
	docker-compose up -d
	@echo ""
	@echo "Services started!"
	@echo "Frontend: http://localhost:8501"
	@echo "Backend API: http://localhost:8000/docs"


#################################################################################
# PROJECT RULES                                                                 #
#################################################################################



#################################################################################
# Self Documenting Commands                                                     #
#################################################################################

.DEFAULT_GOAL := help

define PRINT_HELP_PYSCRIPT
import re, sys; \
lines = '\n'.join([line for line in sys.stdin]); \
matches = re.findall(r'\n## (.*)\n[\s\S]+?\n([a-zA-Z_-]+):', lines); \
print('Available rules:\n'); \
print('\n'.join(['{:25}{}'.format(*reversed(match)) for match in matches]))
endef
export PRINT_HELP_PYSCRIPT

help:
	@$(PYTHON_INTERPRETER) -c "${PRINT_HELP_PYSCRIPT}" < $(MAKEFILE_LIST)

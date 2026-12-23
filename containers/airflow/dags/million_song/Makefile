.PHONY: help install install-dev test lint typecheck format clean run-tests coverage pre-commit

# Default target
.DEFAULT_GOAL := help

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
RED := \033[0;31m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)Million Song Project - Makefile Commands$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(GREEN)%-20s$(NC) %s\n", $$1, $$2}'

install: ## Install production dependencies
	@echo "$(BLUE)Installing production dependencies...$(NC)"
	pip install -r requirements.txt
	@echo "$(GREEN)✓ Production dependencies installed$(NC)"

install-dev: ## Install development dependencies
	@echo "$(BLUE)Installing development dependencies...$(NC)"
	pip install -r requirements-dev.txt
	@echo "$(GREEN)✓ Development dependencies installed$(NC)"

install-test: ## Install testing dependencies
	@echo "$(BLUE)Installing testing dependencies...$(NC)"
	pip install -r requirements-test.txt
	pip install PyYAML
	@echo "$(GREEN)✓ Testing dependencies installed$(NC)"

test: ## Run the tests that need no services
	@echo "$(BLUE)Running tests...$(NC)"
	pytest --ignore=tests/test_integration.py
	@echo "$(GREEN)✓ Tests passed$(NC)"

test-verbose: ## Run tests with verbose output
	@echo "$(BLUE)Running tests (verbose)...$(NC)"
	pytest -vv
	@echo "$(GREEN)✓ Tests passed$(NC)"

test-fast: ## Run tests excluding slow tests
	@echo "$(BLUE)Running fast tests...$(NC)"
	pytest -m "not slow"
	@echo "$(GREEN)✓ Fast tests passed$(NC)"

coverage: ## Run tests with coverage report
	@echo "$(BLUE)Running tests with coverage...$(NC)"
	pytest --cov=. --cov-report=html --cov-report=term-missing
	@echo "$(GREEN)✓ Coverage report generated in htmlcov/$(NC)"
	@echo "$(YELLOW)Open htmlcov/index.html to view report$(NC)"

lint: ## Run flake8 with the same rules as the CI
	@echo "$(BLUE)Running linters...$(NC)"
	cd ../../../.. && flake8 containers/airflow/dags/million_song --max-line-length=120 --extend-ignore=E203,W503 --exclude=__pycache__,.venv,.git
	@echo "$(GREEN)✓ Linting complete$(NC)"

typecheck: ## Run type checking with mypy
	@echo "$(BLUE)Running type checker...$(NC)"
	cd ../../../.. && mypy containers/airflow/dags/million_song --ignore-missing-imports --no-strict-optional
	@echo "$(GREEN)✓ Type checking complete$(NC)"

format: ## Format code with black and isort
	@echo "$(BLUE)Formatting code...$(NC)"
	@echo "$(YELLOW)Running black...$(NC)"
	black .
	@echo "$(YELLOW)Running isort...$(NC)"
	isort .
	@echo "$(GREEN)✓ Code formatted$(NC)"

format-check: ## Check if code is formatted correctly
	@echo "$(BLUE)Checking code formatting...$(NC)"
	black --check .
	isort --check-only .
	@echo "$(GREEN)✓ Code formatting is correct$(NC)"

check: format-check lint typecheck test ## Run all quality checks

clean: ## Clean up generated files
	@echo "$(BLUE)Cleaning up...$(NC)"
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name ".coverage" -delete 2>/dev/null || true
	@echo "$(GREEN)✓ Cleaned up generated files$(NC)"

pre-commit-install: ## Install pre-commit hooks
	@echo "$(BLUE)Installing pre-commit hooks...$(NC)"
	pre-commit install
	@echo "$(GREEN)✓ Pre-commit hooks installed$(NC)"

pre-commit-run: ## Run pre-commit hooks on all files
	@echo "$(BLUE)Running pre-commit hooks...$(NC)"
	pre-commit run --all-files
	@echo "$(GREEN)✓ Pre-commit hooks passed$(NC)"

validate: ## Validate Python syntax for all files
	@echo "$(BLUE)Validating Python syntax...$(NC)"
	python -m py_compile *.py
	python -m py_compile utils/*.py
	python -m py_compile tests/*.py
	@echo "$(GREEN)✓ All Python files are valid$(NC)"

run-dag: ## Trigger the Airflow DAG (requires Airflow CLI)
	@echo "$(BLUE)Triggering Airflow DAG...$(NC)"
	airflow dags trigger million_song_dag
	@echo "$(GREEN)✓ DAG triggered$(NC)"

docker-up: ## Start Docker services
	@echo "$(BLUE)Starting Docker services...$(NC)"
	cd ../../../.. && docker-compose up -d
	@echo "$(GREEN)✓ Docker services started$(NC)"

docker-down: ## Stop Docker services
	@echo "$(BLUE)Stopping Docker services...$(NC)"
	cd ../../../.. && docker-compose down
	@echo "$(GREEN)✓ Docker services stopped$(NC)"

docker-logs: ## View Docker logs
	@echo "$(BLUE)Viewing Docker logs...$(NC)"
	cd ../../../.. && docker-compose logs -f

init: install-dev pre-commit-install ## Initialize development environment
	@echo "$(GREEN)✓ Development environment initialized$(NC)"
	@echo "$(YELLOW)Run 'make help' to see available commands$(NC)"

ci: format-check lint typecheck coverage ## Run CI pipeline locally
	@echo "$(GREEN)✓ CI pipeline completed$(NC)"

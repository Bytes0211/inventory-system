# Makefile for DynamoDB Inventory System
# Author: S Cotton
# Date: 2025-10-30
# Version: 1.0
# Description: Makefile for managing DynamoDB inventory system project

.DEFAULT_GOAL := help

# Variables
VENV_NAME ?= venv
PYTHON := $(VENV_NAME)/bin/python
PIP := $(VENV_NAME)/bin/pip
PYTEST := $(VENV_NAME)/bin/pytest
TABLE_NAME := InventorySystem
DYNAMODB_LOCAL_PORT := 8000
DOCKER_DYNAMODB := dynamodb-local

# Colors for output
CYAN := \033[0;36m
GREEN := \033[0;32m
YELLOW := \033[0;33m
RED := \033[0;31m
NC := \033[0m # No Color

##@ Setup Commands

.PHONY: setup
setup: requirements.txt ## Setup virtual environment and install dependencies
	@echo "$(CYAN)Setting up the environment...$(NC)"
	@if [ ! -d ".git" ]; then \
		echo "$(YELLOW)Initializing git repository...$(NC)"; \
		git init; \
	fi
	@if [ ! -d "$(VENV_NAME)" ]; then \
		echo "$(CYAN)Creating virtual environment $(VENV_NAME)...$(NC)"; \
		python3 -m venv $(VENV_NAME); \
	fi
	@echo "$(CYAN)Installing dependencies...$(NC)"
	@. $(VENV_NAME)/bin/activate && pip install --upgrade pip
	@. $(VENV_NAME)/bin/activate && pip install -r requirements.txt
	@echo "$(GREEN)✓ Setup complete!$(NC)"
	@echo "$(YELLOW)Run 'source $(VENV_NAME)/bin/activate' to activate the virtual environment$(NC)"

.PHONY: activate
activate: ## Activate virtual environment (shows activation command)
	@if [ ! -d "$(VENV_NAME)" ]; then \
		echo "$(RED)Virtual environment '$(VENV_NAME)' does not exist.$(NC)"; \
		echo "$(YELLOW)Run 'make setup' first$(NC)"; \
		exit 1; \
	else \
		echo "$(CYAN)To activate the virtual environment, run:$(NC)"; \
		echo "$(GREEN)source $(VENV_NAME)/bin/activate$(NC)"; \
	fi

.PHONY: install
install: setup ## Alias for setup

##@ DynamoDB Local Commands

.PHONY: dynamodb-start
dynamodb-start: ## Start DynamoDB Local using Docker
	@echo "$(CYAN)Starting DynamoDB Local...$(NC)"
	@if docker ps -a --format '{{.Names}}' | grep -q "^$(DOCKER_DYNAMODB)$$"; then \
		echo "$(YELLOW)DynamoDB Local container exists$(NC)"; \
		if docker ps --format '{{.Names}}' | grep -q "^$(DOCKER_DYNAMODB)$$"; then \
			echo "$(GREEN)✓ DynamoDB Local is already running$(NC)"; \
		else \
			echo "$(CYAN)Starting existing container...$(NC)"; \
			docker start $(DOCKER_DYNAMODB); \
			echo "$(GREEN)✓ DynamoDB Local started$(NC)"; \
		fi \
	else \
		echo "$(CYAN)Creating and starting new DynamoDB Local container...$(NC)"; \
		docker run -d -p $(DYNAMODB_LOCAL_PORT):8000 --name $(DOCKER_DYNAMODB) amazon/dynamodb-local; \
		echo "$(GREEN)✓ DynamoDB Local started$(NC)"; \
	fi
	@echo "$(CYAN)DynamoDB Local is running on http://localhost:$(DYNAMODB_LOCAL_PORT)$(NC)"

.PHONY: dynamodb-stop
dynamodb-stop: ## Stop DynamoDB Local
	@echo "$(CYAN)Stopping DynamoDB Local...$(NC)"
	@if docker ps --format '{{.Names}}' | grep -q "^$(DOCKER_DYNAMODB)$$"; then \
		docker stop $(DOCKER_DYNAMODB); \
		echo "$(GREEN)✓ DynamoDB Local stopped$(NC)"; \
	else \
		echo "$(YELLOW)DynamoDB Local is not running$(NC)"; \
	fi

.PHONY: dynamodb-remove
dynamodb-remove: dynamodb-stop ## Remove DynamoDB Local container
	@echo "$(CYAN)Removing DynamoDB Local container...$(NC)"
	@if docker ps -a --format '{{.Names}}' | grep -q "^$(DOCKER_DYNAMODB)$$"; then \
		docker rm $(DOCKER_DYNAMODB); \
		echo "$(GREEN)✓ DynamoDB Local container removed$(NC)"; \
	else \
		echo "$(YELLOW)DynamoDB Local container does not exist$(NC)"; \
	fi

.PHONY: dynamodb-restart
dynamodb-restart: dynamodb-stop dynamodb-start ## Restart DynamoDB Local

.PHONY: dynamodb-logs
dynamodb-logs: ## Show DynamoDB Local logs
	@docker logs -f $(DOCKER_DYNAMODB)

##@ Table Management Commands

.PHONY: table-create
table-create: ## Create DynamoDB table (use table-create-local for local)
	@echo "$(CYAN)Creating DynamoDB table $(TABLE_NAME)...$(NC)"
	@. $(VENV_NAME)/bin/activate && python scripts/setup_table.py
	@echo "$(GREEN)✓ Table created$(NC)"

.PHONY: table-create-local
table-create-local: ## Create DynamoDB table in local instance
	@echo "$(CYAN)Creating DynamoDB table $(TABLE_NAME) in local instance...$(NC)"
	@. $(VENV_NAME)/bin/activate && \
		DYNAMODB_ENDPOINT_URL=http://localhost:$(DYNAMODB_LOCAL_PORT) \
		python scripts/setup_table.py
	@echo "$(GREEN)✓ Table created in local DynamoDB$(NC)"

.PHONY: table-delete
table-delete: ## Delete DynamoDB table
	@echo "$(YELLOW)Deleting DynamoDB table $(TABLE_NAME)...$(NC)"
	@. $(VENV_NAME)/bin/activate && python scripts/setup_table.py delete
	@echo "$(GREEN)✓ Table deleted$(NC)"

.PHONY: table-delete-local
table-delete-local: ## Delete DynamoDB table from local instance
	@echo "$(YELLOW)Deleting DynamoDB table $(TABLE_NAME) from local instance...$(NC)"
	@. $(VENV_NAME)/bin/activate && \
		DYNAMODB_ENDPOINT_URL=http://localhost:$(DYNAMODB_LOCAL_PORT) \
		python scripts/setup_table.py delete
	@echo "$(GREEN)✓ Table deleted from local DynamoDB$(NC)"

.PHONY: table-describe
table-describe: ## Describe DynamoDB table (local)
	@echo "$(CYAN)Describing table $(TABLE_NAME)...$(NC)"
	@aws dynamodb describe-table \
		--table-name $(TABLE_NAME) \
		--endpoint-url http://localhost:$(DYNAMODB_LOCAL_PORT) \
		--region us-east-1 \
		--output table

.PHONY: table-scan
table-scan: ## Scan DynamoDB table (local) - shows all items
	@echo "$(CYAN)Scanning table $(TABLE_NAME)...$(NC)"
	@aws dynamodb scan \
		--table-name $(TABLE_NAME) \
		--endpoint-url http://localhost:$(DYNAMODB_LOCAL_PORT) \
		--region us-east-1

##@ Application Commands

.PHONY: run
run: ## Run basic operations example
	@echo "$(CYAN)Running basic operations example...$(NC)"
	@. $(VENV_NAME)/bin/activate && \
		DYNAMODB_ENDPOINT_URL=http://localhost:$(DYNAMODB_LOCAL_PORT) \
		python examples/basic_operations.py

.PHONY: run-aws
run-aws: ## Run basic operations against AWS (not local)
	@echo "$(CYAN)Running basic operations against AWS...$(NC)"
	@. $(VENV_NAME)/bin/activate && python examples/basic_operations.py

##@ Testing Commands

.PHONY: test
test: ## Run tests with pytest
	@echo "$(CYAN)Running tests...$(NC)"
	@. $(VENV_NAME)/bin/activate && \
		DYNAMODB_ENDPOINT_URL=http://localhost:$(DYNAMODB_LOCAL_PORT) \
		$(PYTEST) -v

.PHONY: test-cov
test-cov: ## Run tests with coverage report
	@echo "$(CYAN)Running tests with coverage...$(NC)"
	@. $(VENV_NAME)/bin/activate && \
		DYNAMODB_ENDPOINT_URL=http://localhost:$(DYNAMODB_LOCAL_PORT) \
		$(PYTEST) --cov=src --cov-report=html --cov-report=term -v
	@echo "$(GREEN)✓ Coverage report generated in htmlcov/index.html$(NC)"

.PHONY: test-watch
test-watch: ## Run tests in watch mode
	@echo "$(CYAN)Running tests in watch mode...$(NC)"
	@. $(VENV_NAME)/bin/activate && \
		DYNAMODB_ENDPOINT_URL=http://localhost:$(DYNAMODB_LOCAL_PORT) \
		$(PYTEST) -f -v

##@ Development Commands

.PHONY: dev-setup
dev-setup: dynamodb-start setup table-create-local ## Complete local development setup
	@echo "$(GREEN)✓ Development environment ready!$(NC)"
	@echo "$(CYAN)Run 'make run' to execute examples$(NC)"

.PHONY: dev-reset
dev-reset: table-delete-local table-create-local ## Reset local table (delete and recreate)
	@echo "$(GREEN)✓ Local table reset complete$(NC)"

.PHONY: lint
lint: ## Run code linting
	@echo "$(CYAN)Running linters...$(NC)"
	@. $(VENV_NAME)/bin/activate && \
		python -m flake8 src/ examples/ scripts/ || true
	@. $(VENV_NAME)/bin/activate && \
		python -m pylint src/ examples/ scripts/ || true

.PHONY: format
format: ## Format code with black
	@echo "$(CYAN)Formatting code...$(NC)"
	@. $(VENV_NAME)/bin/activate && \
		python -m black src/ examples/ scripts/ tests/ || \
		echo "$(YELLOW)black not installed, run: pip install black$(NC)"

##@ Cleanup Commands

.PHONY: clean
clean: ## Clean up Python cache and build artifacts
	@echo "$(CYAN)Cleaning up...$(NC)"
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@find . -type f -name "*.pyo" -delete 2>/dev/null || true
	@find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@if [ -d ".pytest_cache" ]; then rm -rf .pytest_cache; fi
	@if [ -d "htmlcov" ]; then rm -rf htmlcov; fi
	@if [ -f ".coverage" ]; then rm -f .coverage; fi
	@echo "$(GREEN)✓ Cleanup complete$(NC)"

.PHONY: clean-all
clean-all: clean ## Clean everything including virtual environment
	@echo "$(YELLOW)Removing virtual environment...$(NC)"
	@if [ -d "$(VENV_NAME)" ]; then rm -rf $(VENV_NAME); fi
	@echo "$(GREEN)✓ All cleaned$(NC)"

##@ Information Commands

.PHONY: status
status: ## Show project status
	@echo "$(CYAN)Project Status:$(NC)"
	@echo ""
	@echo "Virtual Environment: $(VENV_NAME)"
	@if [ -d "$(VENV_NAME)" ]; then \
		echo "  Status: $(GREEN)✓ Exists$(NC)"; \
	else \
		echo "  Status: $(RED)✗ Not found$(NC)"; \
	fi
	@echo ""
	@echo "DynamoDB Local:"
	@if docker ps --format '{{.Names}}' | grep -q "^$(DOCKER_DYNAMODB)$$"; then \
		echo "  Status: $(GREEN)✓ Running$(NC)"; \
		echo "  URL: http://localhost:$(DYNAMODB_LOCAL_PORT)"; \
	else \
		echo "  Status: $(RED)✗ Not running$(NC)"; \
	fi
	@echo ""
	@echo "Git Repository:"
	@if [ -d ".git" ]; then \
		echo "  Status: $(GREEN)✓ Initialized$(NC)"; \
		echo "  Branch: $$(git branch --show-current 2>/dev/null || echo 'N/A')"; \
	else \
		echo "  Status: $(RED)✗ Not initialized$(NC)"; \
	fi

.PHONY: info
info: ## Show project information
	@echo "$(CYAN)DynamoDB Inventory System$(NC)"
	@echo ""
	@echo "Project: Intermediate AWS DynamoDB Project"
	@echo "Location: $$(pwd)"
	@echo ""
	@echo "Key Features:"
	@echo "  • Single Table Design"
	@echo "  • Global Secondary Indexes (GSI)"
	@echo "  • Local Secondary Index (LSI)"
	@echo "  • DynamoDB Streams"
	@echo "  • Transactions"
	@echo "  • Batch Operations"
	@echo ""
	@echo "Quick Start:"
	@echo "  1. make dev-setup     # Complete setup"
	@echo "  2. make run           # Run examples"
	@echo "  3. make table-scan    # View data"

.PHONY: help
help: ## Display this help message
	@echo "$(CYAN)DynamoDB Inventory System - Makefile Commands$(NC)"
	@echo ""
	@awk 'BEGIN {FS = ":.*##"; printf ""} /^[a-zA-Z_-]+:.*?##/ { printf "  $(CYAN)%-20s$(NC) %s\n", $$1, $$2 } /^##@/ { printf "\n$(YELLOW)%s$(NC)\n", substr($$0, 5) } ' $(MAKEFILE_LIST)
	@echo ""
	@echo "$(CYAN)Common Workflows:$(NC)"
	@echo "  $(GREEN)First time setup:$(NC)    make dev-setup"
	@echo "  $(GREEN)Run examples:$(NC)        make run"
	@echo "  $(GREEN)View table data:$(NC)     make table-scan"
	@echo "  $(GREEN)Reset environment:$(NC)   make dev-reset"
	@echo "  $(GREEN)Run tests:$(NC)           make test-cov"
	@echo ""

#!/bin/bash
# Testing environment management script

set -e

COMPOSE_FILES="-f docker-compose.yml -f docker-compose.test.yml"
PROJECT_NAME="redteam-test"

case "$1" in
    "unit")
        echo "Running unit tests..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME --profile testing run --rm unit-tests
        ;;
    "integration")
        echo "Running integration tests..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME --profile testing run --rm integration-tests
        ;;
    "e2e")
        echo "Running end-to-end tests..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME --profile testing run --rm e2e-tests
        ;;
    "all")
        echo "Running all tests..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME --profile testing run --rm unit-tests
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME --profile testing run --rm integration-tests
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME --profile testing run --rm e2e-tests
        ;;
    "coverage")
        echo "Running tests with coverage..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME --profile testing run --rm \
            -v $(pwd)/htmlcov:/app/htmlcov \
            unit-tests python -m pytest --cov=src --cov-report=html --cov-report=term
        echo "Coverage report generated in htmlcov/"
        ;;
    "clean")
        echo "Cleaning up test environment..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME down -v --remove-orphans
        ;;
    "shell")
        echo "Opening test shell..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME --profile testing run --rm \
            redteam-api /bin/bash
        ;;
    *)
        echo "Usage: $0 {unit|integration|e2e|all|coverage|clean|shell}"
        echo ""
        echo "Commands:"
        echo "  unit        - Run unit tests"
        echo "  integration - Run integration tests"
        echo "  e2e         - Run end-to-end tests"
        echo "  all         - Run all test suites"
        echo "  coverage    - Run tests with coverage report"
        echo "  clean       - Clean up test environment"
        echo "  shell       - Open interactive shell"
        exit 1
        ;;
esac
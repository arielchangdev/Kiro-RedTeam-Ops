#!/bin/bash
# Development environment management script

set -e

COMPOSE_FILES="-f docker-compose.yml -f docker-compose.dev.yml"
PROJECT_NAME="redteam-dev"

case "$1" in
    "start")
        echo "Starting development environment..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME --profile development up -d
        echo "Development environment started!"
        echo "API: http://localhost:8000"
        echo "MongoDB Express: http://localhost:8081"
        echo "Redis Commander: http://localhost:8082"
        echo "Mailhog: http://localhost:8025"
        ;;
    "stop")
        echo "Stopping development environment..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME down
        ;;
    "restart")
        echo "Restarting development environment..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME restart
        ;;
    "logs")
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME logs -f ${2:-redteam-api}
        ;;
    "shell")
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME exec redteam-api /bin/bash
        ;;
    "test")
        echo "Running tests in development environment..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME exec redteam-api python -m pytest -v
        ;;
    "build")
        echo "Building development images..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME build
        ;;
    "clean")
        echo "Cleaning up development environment..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME down -v --remove-orphans
        docker system prune -f
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|logs|shell|test|build|clean}"
        echo ""
        echo "Commands:"
        echo "  start   - Start development environment"
        echo "  stop    - Stop development environment"
        echo "  restart - Restart development environment"
        echo "  logs    - Show logs (optional service name)"
        echo "  shell   - Open shell in API container"
        echo "  test    - Run tests"
        echo "  build   - Build images"
        echo "  clean   - Clean up containers and volumes"
        exit 1
        ;;
esac
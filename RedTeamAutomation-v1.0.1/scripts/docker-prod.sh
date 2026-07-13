#!/bin/bash
# Production environment management script

set -e

COMPOSE_FILES="-f docker-compose.yml -f docker-compose.prod.yml"
PROJECT_NAME="redteam-prod"

case "$1" in
    "start")
        echo "Starting production environment..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME up -d
        echo "Production environment started!"
        echo "Application: https://localhost"
        echo "Monitoring: http://localhost:3000 (Grafana)"
        ;;
    "stop")
        echo "Stopping production environment..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME down
        ;;
    "restart")
        echo "Restarting production environment..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME restart
        ;;
    "logs")
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME logs -f ${2:-redteam-api}
        ;;
    "status")
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME ps
        ;;
    "backup")
        echo "Creating backup..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME exec redteam-api /app/docker/scripts/backup.sh
        ;;
    "scale")
        if [ -z "$2" ]; then
            echo "Usage: $0 scale <number_of_replicas>"
            exit 1
        fi
        echo "Scaling API to $2 replicas..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME up -d --scale redteam-api=$2
        ;;
    "update")
        echo "Updating production environment..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME pull
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME up -d
        ;;
    "monitoring")
        echo "Starting monitoring stack..."
        docker-compose $COMPOSE_FILES -p $PROJECT_NAME --profile monitoring up -d
        ;;
    "clean")
        echo "WARNING: This will remove all containers and volumes!"
        read -p "Are you sure? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            docker-compose $COMPOSE_FILES -p $PROJECT_NAME down -v --remove-orphans
            docker system prune -f
        fi
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|logs|status|backup|scale|update|monitoring|clean}"
        echo ""
        echo "Commands:"
        echo "  start      - Start production environment"
        echo "  stop       - Stop production environment"
        echo "  restart    - Restart production environment"
        echo "  logs       - Show logs (optional service name)"
        echo "  status     - Show container status"
        echo "  backup     - Create backup"
        echo "  scale      - Scale API replicas"
        echo "  update     - Update and restart services"
        echo "  monitoring - Start monitoring stack"
        echo "  clean      - Clean up containers and volumes"
        exit 1
        ;;
esac
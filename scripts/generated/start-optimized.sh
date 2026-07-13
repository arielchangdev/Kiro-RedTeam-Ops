#!/bin/bash
# Red Team Automation Startup Script
# Generated for production environment

set -e

COMPOSE_FILE="docker-compose.optimized.yml"
PROJECT_NAME="redteam-automation"

echo "Starting Red Team Automation system..."

# Check if Docker and Docker Compose are available
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed or not in PATH"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "Error: Docker Compose is not installed or not in PATH"
    exit 1
fi

# Validate configuration
echo "Validating Docker Compose configuration..."
docker-compose -f "$COMPOSE_FILE" config > /dev/null

# Start core services first
echo "Starting core services..."
docker-compose -f "$COMPOSE_FILE" -p "$PROJECT_NAME" up -d mongodb redis

# Wait for core services to be healthy
echo "Waiting for core services to be ready..."
timeout=60
while [ $timeout -gt 0 ]; do
    if docker-compose -f "$COMPOSE_FILE" -p "$PROJECT_NAME" ps | grep -q "healthy"; then
        break
    fi
    sleep 2
    timeout=$((timeout-2))
done

# Start application services
echo "Starting application services..."
docker-compose -f "$COMPOSE_FILE" -p "$PROJECT_NAME" up -d redteam-api

# Start monitoring services (optional)
echo "Starting monitoring services..."
docker-compose -f "$COMPOSE_FILE" -p "$PROJECT_NAME" --profile monitoring up -d

echo "System startup completed!"
echo ""
echo "Services status:"
docker-compose -f "$COMPOSE_FILE" -p "$PROJECT_NAME" ps

echo ""
echo "Access points:"
echo "  - API: http://localhost:8000"
echo "  - Health Check: http://localhost:8000/health"
echo "  - Prometheus: http://localhost:9090"
echo "  - Grafana: http://localhost:3000"
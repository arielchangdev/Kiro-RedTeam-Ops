#!/bin/bash

# Red Team Automation - Minimal Startup Script
# Starts only core services for basic functionality

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
COMPOSE_FILE="docker-compose.core.yml"
PROJECT_NAME="redteam-minimal"

echo -e "${BLUE}=== Red Team Automation - Minimal Startup ===${NC}"
echo -e "${YELLOW}Starting core services only...${NC}"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}Error: Docker is not running. Please start Docker first.${NC}"
    exit 1
fi

# Check if docker-compose is available
if ! command -v docker-compose > /dev/null 2>&1; then
    echo -e "${RED}Error: docker-compose is not installed.${NC}"
    exit 1
fi

# Check if compose file exists
if [ ! -f "$COMPOSE_FILE" ]; then
    echo -e "${RED}Error: $COMPOSE_FILE not found.${NC}"
    exit 1
fi

# Create necessary directories
echo -e "${YELLOW}Creating necessary directories...${NC}"
mkdir -p storage logs data

# Set environment variables if not set
export MONGO_ROOT_USERNAME=${MONGO_ROOT_USERNAME:-admin}
export MONGO_ROOT_PASSWORD=${MONGO_ROOT_PASSWORD:-admin123}
export SECRET_KEY=${SECRET_KEY:-your-super-secret-key-change-this-in-production-at-least-32-chars}
export DEBUG=${DEBUG:-false}
export ENVIRONMENT=${ENVIRONMENT:-production}
export LOG_LEVEL=${LOG_LEVEL:-INFO}

echo -e "${YELLOW}Environment Configuration:${NC}"
echo -e "  MongoDB User: ${MONGO_ROOT_USERNAME}"
echo -e "  Environment: ${ENVIRONMENT}"
echo -e "  Log Level: ${LOG_LEVEL}"
echo -e "  Debug Mode: ${DEBUG}"

# Stop any existing containers
echo -e "${YELLOW}Stopping any existing containers...${NC}"
docker-compose -f "$COMPOSE_FILE" -p "$PROJECT_NAME" down --remove-orphans 2>/dev/null || true

# Start core services
echo -e "${YELLOW}Starting core services...${NC}"
docker-compose -f "$COMPOSE_FILE" -p "$PROJECT_NAME" up -d

# Wait for services to be healthy
echo -e "${YELLOW}Waiting for services to be ready...${NC}"

# Function to check service health
check_service_health() {
    local service_name=$1
    local max_attempts=30
    local attempt=1
    
    echo -e "${YELLOW}Checking $service_name health...${NC}"
    
    while [ $attempt -le $max_attempts ]; do
        if docker-compose -f "$COMPOSE_FILE" -p "$PROJECT_NAME" ps "$service_name" | grep -q "healthy\|Up"; then
            echo -e "${GREEN}✓ $service_name is ready${NC}"
            return 0
        fi
        
        echo -e "${YELLOW}  Attempt $attempt/$max_attempts - waiting for $service_name...${NC}"
        sleep 10
        attempt=$((attempt + 1))
    done
    
    echo -e "${RED}✗ $service_name failed to start properly${NC}"
    return 1
}

# Check each service
services=("mongodb" "redis" "redteam-api")
all_healthy=true

for service in "${services[@]}"; do
    if ! check_service_health "$service"; then
        all_healthy=false
    fi
done

# Display status
echo -e "\n${BLUE}=== Service Status ===${NC}"
docker-compose -f "$COMPOSE_FILE" -p "$PROJECT_NAME" ps

if [ "$all_healthy" = true ]; then
    echo -e "\n${GREEN}✓ All core services are running successfully!${NC}"
    echo -e "\n${BLUE}Access Points:${NC}"
    echo -e "  • Red Team API: http://localhost:8000"
    echo -e "  • API Health Check: http://localhost:8000/health"
    echo -e "  • MongoDB: localhost:27017"
    echo -e "  • Redis: localhost:6379"
    echo -e "\n${YELLOW}To stop services: docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME down${NC}"
    echo -e "${YELLOW}To view logs: docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME logs -f${NC}"
else
    echo -e "\n${RED}✗ Some services failed to start properly.${NC}"
    echo -e "${YELLOW}Check logs with: docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME logs${NC}"
    exit 1
fi
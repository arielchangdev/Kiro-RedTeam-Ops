#!/bin/bash
set -e

# Docker entrypoint script for Red Team Automation
echo "Starting Red Team Automation System..."

# Wait for dependencies
echo "Waiting for MongoDB..."
while ! nc -z mongodb 27017; do
  sleep 1
done
echo "MongoDB is ready!"

echo "Waiting for Redis..."
while ! nc -z redis 6379; do
  sleep 1
done
echo "Redis is ready!"

# Run database migrations if needed
echo "Running database initialization..."
python -c "
from src.core.config.database import init_database
import asyncio
asyncio.run(init_database())
"

# Create necessary directories
mkdir -p /app/storage/uploads
mkdir -p /app/storage/reports
mkdir -p /app/logs

# Set proper permissions
chown -R redteam:redteam /app/storage /app/logs

echo "Starting application..."
exec "$@"
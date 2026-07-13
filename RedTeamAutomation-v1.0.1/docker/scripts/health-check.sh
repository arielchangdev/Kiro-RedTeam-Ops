#!/bin/bash
# Health check script for Red Team Automation

# Check if the application is responding
if curl -f -s http://localhost:8000/api/v1/health > /dev/null; then
    echo "Application health check passed"
    exit 0
else
    echo "Application health check failed"
    exit 1
fi
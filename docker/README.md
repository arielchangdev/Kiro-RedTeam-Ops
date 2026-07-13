# Docker Deployment Guide

This directory contains Docker configuration files and scripts for deploying the Red Team Automation system in different environments.

## Quick Start

### Development Environment
```bash
# Start development environment
./scripts/docker-dev.sh start

# View logs
./scripts/docker-dev.sh logs

# Run tests
./scripts/docker-dev.sh test

# Stop environment
./scripts/docker-dev.sh stop
```

### Production Environment
```bash
# Start production environment
./scripts/docker-prod.sh start

# Scale API instances
./scripts/docker-prod.sh scale 3

# Create backup
./scripts/docker-prod.sh backup

# Stop environment
./scripts/docker-prod.sh stop
```

### Testing Environment
```bash
# Run all tests
./scripts/docker-test.sh all

# Run specific test suite
./scripts/docker-test.sh unit
./scripts/docker-test.sh integration
./scripts/docker-test.sh e2e

# Generate coverage report
./scripts/docker-test.sh coverage
```

## Environment Configuration

### Environment Variables
Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
# Edit .env with your configuration
```

### Key Configuration Options

#### Security
- `SECRET_KEY`: Application secret key (change in production)
- `JWT_SECRET_KEY`: JWT signing key
- `MONGO_ROOT_PASSWORD`: MongoDB root password

#### Database
- `MONGODB_URL`: MongoDB connection string
- `REDIS_URL`: Redis connection string

#### Monitoring
- `GRAFANA_PASSWORD`: Grafana admin password
- `PROMETHEUS_RETENTION`: Metrics retention period

## Architecture

### Services

#### Core Services
- **redteam-api**: Main application API
- **mongodb**: Primary database
- **redis**: Cache and session store
- **fluentd**: Log aggregation

#### Production Services
- **nginx**: Reverse proxy and load balancer
- **prometheus**: Metrics collection
- **grafana**: Monitoring dashboards

#### Development Services
- **mongo-express**: MongoDB web interface
- **redis-commander**: Redis web interface
- **mailhog**: Email testing

### Networks
- **redteam-network**: Main application network
- **redteam-test-network**: Isolated testing network

### Volumes
- **mongodb_data**: Database persistence
- **redis_data**: Cache persistence
- **app_storage**: Application file storage
- **app_logs**: Application logs

## Security Features

### Container Security
- Non-root user execution
- Multi-stage builds for minimal attack surface
- Security scanning with vulnerability checks
- Resource limits and constraints

### Network Security
- Isolated Docker networks
- TLS/SSL termination at nginx
- Rate limiting and DDoS protection
- Security headers implementation

### Data Security
- Encrypted data at rest
- Secure inter-service communication
- Secrets management
- Audit logging

## Monitoring and Logging

### Health Checks
All services include comprehensive health checks:
- Application health: `/api/v1/health`
- Database connectivity
- Cache availability
- Disk and memory usage

### Log Aggregation
Fluentd collects and processes logs from all services:
- Structured JSON logging
- Log rotation and retention
- Security event filtering
- Centralized log storage

### Metrics Collection
Prometheus monitors system metrics:
- Application performance
- Resource utilization
- Error rates and latency
- Custom business metrics

### Dashboards
Grafana provides visualization:
- System overview dashboard
- Application performance metrics
- Security monitoring
- Alert management

## Backup and Recovery

### Automated Backups
```bash
# Create manual backup
./scripts/docker-prod.sh backup

# Automated daily backups (add to cron)
0 2 * * * /path/to/scripts/docker-prod.sh backup
```

### Backup Contents
- MongoDB database dump
- Application storage files
- Configuration files
- Docker volumes

### Recovery Process
1. Stop services
2. Restore database from backup
3. Restore application files
4. Restart services
5. Verify system health

## Performance Optimization

### Resource Allocation
Production resource limits:
- API: 1 CPU, 1GB RAM
- MongoDB: 1 CPU, 2GB RAM
- Redis: 0.5 CPU, 512MB RAM
- Nginx: 0.5 CPU, 256MB RAM

### Scaling
```bash
# Scale API horizontally
./scripts/docker-prod.sh scale 5

# Monitor resource usage
docker stats
```

### Caching Strategy
- Redis for session storage
- Application-level caching
- Static file caching via nginx
- Database query optimization

## Troubleshooting

### Common Issues

#### Container Won't Start
```bash
# Check logs
./scripts/docker-prod.sh logs <service-name>

# Check container status
docker ps -a

# Inspect container
docker inspect <container-id>
```

#### Database Connection Issues
```bash
# Test MongoDB connectivity
docker exec -it redteam-prod_mongodb_1 mongosh

# Check Redis connectivity
docker exec -it redteam-prod_redis_1 redis-cli ping
```

#### Performance Issues
```bash
# Monitor resource usage
docker stats

# Check application metrics
curl http://localhost:8000/api/v1/health

# View Grafana dashboards
open http://localhost:3000
```

### Log Analysis
```bash
# View aggregated logs
docker exec -it redteam-prod_fluentd_1 tail -f /var/log/fluentd/api.log

# Search security logs
docker exec -it redteam-prod_fluentd_1 grep "SECURITY" /var/log/fluentd/security.log
```

## Maintenance

### Updates
```bash
# Update all services
./scripts/docker-prod.sh update

# Update specific service
docker-compose -f docker-compose.yml -f docker-compose.prod.yml pull <service>
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d <service>
```

### Cleanup
```bash
# Clean development environment
./scripts/docker-dev.sh clean

# Clean unused Docker resources
docker system prune -f
docker volume prune -f
```

### Security Updates
1. Regularly update base images
2. Scan for vulnerabilities
3. Update dependencies
4. Review security configurations

## Best Practices

### Development
- Use development compose file for local development
- Mount source code for hot reloading
- Use separate test database
- Enable debug logging

### Production
- Use production-optimized images
- Enable monitoring and alerting
- Implement proper backup strategy
- Use secrets management
- Enable security scanning
- Configure resource limits
- Use health checks
- Implement log rotation

### Security
- Change default passwords
- Use strong secrets
- Enable TLS/SSL
- Implement rate limiting
- Regular security updates
- Monitor security logs
- Use non-root containers
- Implement network segmentation
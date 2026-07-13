# Red Team Automation - Minimal Deployment Guide

This guide covers the minimal deployment configurations for Red Team Automation, designed for development, testing, and resource-constrained environments.

## Overview

The minimal deployment configurations provide different levels of functionality:

1. **Core Configuration** (`docker-compose.core.yml`) - Absolute minimum services
2. **Enhanced Minimal** (`docker-compose.minimal-enhanced.yml`) - Core services + optional management/monitoring

## Core Configuration

### Services Included
- **MongoDB** - Primary database
- **Redis** - Caching and session storage
- **Red Team API** - Core application service

### Resource Requirements
- **Minimum RAM**: 2GB
- **Minimum CPU**: 2 cores
- **Disk Space**: 5GB free space
- **Network**: Ports 8000, 27017, 6379

### Quick Start

#### Windows
```batch
# Start core services
scripts\start-minimal.bat

# Test configuration
python scripts\test-minimal-config.py
```

#### Linux/macOS
```bash
# Start core services
./scripts/start-minimal.sh

# Test configuration
python3 scripts/test-minimal-config.py
```

#### Manual Start
```bash
# Start only core services
docker-compose -f docker-compose.core.yml up -d

# Check status
docker-compose -f docker-compose.core.yml ps
```

## Enhanced Minimal Configuration

### Additional Services (Optional)
- **MongoDB Express** - Database management interface
- **Prometheus** - Basic monitoring
- **Grafana** - Visualization dashboard

### Using Profiles

Start with different service combinations:

```bash
# Core services only
docker-compose -f docker-compose.minimal-enhanced.yml up -d

# Core + Management services
docker-compose -f docker-compose.minimal-enhanced.yml --profile management up -d

# Core + Monitoring services
docker-compose -f docker-compose.minimal-enhanced.yml --profile monitoring up -d

# All services
docker-compose -f docker-compose.minimal-enhanced.yml --profile management --profile monitoring up -d
```

## Configuration Options

### Environment Variables

Create a `.env` file or set environment variables:

```bash
# Database Configuration
MONGO_ROOT_USERNAME=admin
MONGO_ROOT_PASSWORD=your_secure_password

# API Configuration
SECRET_KEY=your-super-secret-key-at-least-32-characters-long
DEBUG=false
ENVIRONMENT=production
LOG_LEVEL=INFO

# Port Configuration (optional)
API_PORT=8000
MONGODB_PORT=27017
REDIS_PORT=6379
MONGO_EXPRESS_PORT=8081
PROMETHEUS_PORT=9090
GRAFANA_PORT=3000

# Management Interface Credentials
MONGO_EXPRESS_USER=admin
MONGO_EXPRESS_PASSWORD=admin123
GRAFANA_ADMIN_PASSWORD=admin123
```

### Resource Limits

The configurations include resource limits to prevent services from consuming excessive resources:

- **MongoDB**: 512MB RAM, 0.5 CPU cores
- **Redis**: 128MB RAM, 0.25 CPU cores  
- **API**: 1GB RAM, 1.0 CPU cores
- **Management Services**: 128MB RAM each

## Access Points

Once services are running:

### Core Services
- **Red Team API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

### Management Services (if enabled)
- **MongoDB Express**: http://localhost:8081
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000

## Troubleshooting

### Common Issues

#### Services Won't Start
```bash
# Check Docker is running
docker info

# Check port conflicts
netstat -an | grep :8000
netstat -an | grep :27017
netstat -an | grep :6379

# Check logs
docker-compose -f docker-compose.core.yml logs
```

#### Health Check Failures
```bash
# Check individual service logs
docker-compose -f docker-compose.core.yml logs mongodb
docker-compose -f docker-compose.core.yml logs redis
docker-compose -f docker-compose.core.yml logs redteam-api

# Test connections manually
curl http://localhost:8000/health
```

#### Database Connection Issues
```bash
# Test MongoDB connection
docker exec -it redteam-mongodb-core mongosh --eval "db.adminCommand('ping')"

# Test Redis connection
docker exec -it redteam-redis-core redis-cli ping
```

### Performance Optimization

#### For Low-Resource Environments
1. Use `docker-compose.core.yml` (minimal services)
2. Reduce resource limits in the compose file
3. Disable debug logging (`DEBUG=false`)
4. Use `LOG_LEVEL=WARNING` or `LOG_LEVEL=ERROR`

#### For Development
1. Use `docker-compose.minimal-enhanced.yml` with management profile
2. Enable debug mode (`DEBUG=true`)
3. Use `LOG_LEVEL=DEBUG` for detailed logging
4. Add volume mounts for live code reloading

## Monitoring

### Health Checks

All services include health checks:
- **MongoDB**: Database ping command
- **Redis**: Redis ping command  
- **API**: HTTP health endpoint

### Basic Monitoring (with monitoring profile)

Prometheus collects basic metrics:
- Service availability
- Response times
- Error rates
- Resource usage

Access Grafana at http://localhost:3000 (admin/admin123) for dashboards.

## Backup and Recovery

### Data Persistence

Data is persisted in Docker volumes:
- `mongodb_data` - Database files
- `redis_data` - Cache data (if persistence enabled)

### Backup Commands
```bash
# Backup MongoDB
docker exec redteam-mongodb-core mongodump --out /tmp/backup
docker cp redteam-mongodb-core:/tmp/backup ./mongodb-backup

# Backup volumes
docker run --rm -v mongodb_data:/data -v $(pwd):/backup alpine tar czf /backup/mongodb-backup.tar.gz /data
```

### Recovery Commands
```bash
# Restore MongoDB
docker cp ./mongodb-backup redteam-mongodb-core:/tmp/backup
docker exec redteam-mongodb-core mongorestore /tmp/backup

# Restore volumes
docker run --rm -v mongodb_data:/data -v $(pwd):/backup alpine tar xzf /backup/mongodb-backup.tar.gz -C /
```

## Security Considerations

### Default Credentials
**⚠️ Change default passwords in production!**

Default credentials:
- MongoDB: admin/admin123
- MongoDB Express: admin/admin123
- Grafana: admin/admin123

### Network Security
- Services communicate on isolated Docker network
- Only necessary ports are exposed to host
- Use environment variables for sensitive configuration

### Production Deployment
1. Change all default passwords
2. Use strong SECRET_KEY (32+ characters)
3. Set `DEBUG=false`
4. Configure proper logging levels
5. Set up SSL/TLS termination
6. Configure firewall rules
7. Regular security updates

## Scaling Up

### Migration Path
1. Start with core configuration
2. Add management services as needed
3. Add monitoring when required
4. Migrate to full configuration for production

### Full Configuration
When ready for production, migrate to:
- `docker-compose.yml` - Full monitoring stack
- `docker-compose.optimized.yml` - Production-optimized
- Add load balancers, SSL termination, etc.

## Support

### Log Collection
```bash
# Collect all logs
docker-compose -f docker-compose.core.yml logs > redteam-logs.txt

# Real-time log monitoring
docker-compose -f docker-compose.core.yml logs -f
```

### System Information
```bash
# System resources
docker stats

# Service status
docker-compose -f docker-compose.core.yml ps

# Network information
docker network ls
docker network inspect redteam-core
```
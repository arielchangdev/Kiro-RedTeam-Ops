# Red Team Automation - Multi-Environment Deployment Guide

This guide covers the multi-environment deployment system for Red Team Automation, providing different configurations for development, testing, and production environments.

## Overview

The multi-environment system provides five distinct deployment configurations:

1. **Core** - Absolute minimal services (MongoDB, Redis, API)
2. **Development** - Full development environment with tools and debugging
3. **Test** - Optimized for CI/CD and automated testing
4. **Production** - Full production deployment with security and monitoring
5. **Minimal** - Enhanced minimal with optional management and monitoring

## Environment Manager

The environment manager (`scripts/env-manager.py` or `scripts/env-manager.bat`) provides tools to manage and switch between environments.

### Usage

#### Python Version (Cross-platform)
```bash
# List all available environments
python scripts/env-manager.py list

# Show detailed information about an environment
python scripts/env-manager.py show development

# Generate .env file for an environment
python scripts/env-manager.py generate-env production

# Validate environment configuration
python scripts/env-manager.py validate core

# Switch to an environment (generates .env and startup script)
python scripts/env-manager.py switch development --profiles monitoring

# Export environment configuration to JSON
python scripts/env-manager.py export production -o prod-config.json
```

#### Windows Batch Version
```batch
# List environments
scripts\env-manager.bat list

# Switch to environment
scripts\env-manager.bat switch development

# Validate environment
scripts\env-manager.bat validate core

# Generate .env file
scripts\env-manager.bat generate-env production
```

## Environment Configurations

### 1. Core Environment

**Purpose**: Absolute minimal deployment for resource-constrained environments or basic functionality testing.

**Services**:
- MongoDB (Primary database)
- Redis (Cache)
- Red Team API (Core application)

**Configuration**:
```bash
# Switch to core environment
python scripts/env-manager.py switch core

# Start services
docker-compose -f docker-compose.core.yml up -d
```

**Resource Requirements**:
- RAM: 2GB minimum
- CPU: 2 cores minimum
- Disk: 5GB free space

**Ports**:
- API: 8000
- MongoDB: 27017
- Redis: 6379

### 2. Development Environment

**Purpose**: Full development environment with debugging tools, live reload, and development utilities.

**Services**:
- All core services
- MongoDB Express (Database management)
- Redis Commander (Redis management)
- Prometheus (Monitoring)
- Grafana (Visualization)

**Configuration**:
```bash
# Switch to development environment
python scripts/env-manager.py switch development

# Start with monitoring
docker-compose -f docker-compose.dev.yml --profile monitoring up -d
```

**Features**:
- Live code reload
- Debug logging enabled
- Development tools included
- Verbose monitoring

**Ports**:
- API: 8000
- MongoDB: 27017
- Redis: 6379
- MongoDB Express: 8081
- Redis Commander: 8082
- Prometheus: 9090
- Grafana: 3000

### 3. Test Environment

**Purpose**: Optimized for CI/CD pipelines, automated testing, and integration testing.

**Services**:
- Core services (resource-limited)
- Test runner container
- Test data seeder

**Configuration**:
```bash
# Switch to test environment
python scripts/env-manager.py switch test

# Start with testing profile
docker-compose -f docker-compose.test.yml --profile testing up -d

# Run tests
docker-compose -f docker-compose.test.yml run test-runner
```

**Features**:
- Separate ports to avoid conflicts
- Resource-limited containers
- Test data management
- Automated test execution

**Ports**:
- API: 8001 (different from other environments)
- MongoDB: 27018
- Redis: 6380

### 4. Production Environment

**Purpose**: Full production deployment with security hardening, monitoring, and high availability.

**Services**:
- Core services (production-optimized)
- Nginx (Reverse proxy with SSL)
- Prometheus (Production monitoring)
- Alertmanager (Alert management)
- Grafana (Production dashboards)
- Node Exporter (System metrics)

**Configuration**:
```bash
# Switch to production environment
python scripts/env-manager.py switch production

# Start with monitoring
docker-compose -f docker-compose.production.yml --profile monitoring up -d
```

**Security Features**:
- Services bind to localhost only
- Non-root user execution
- Security options enabled
- SSL/TLS support
- Resource limits enforced

**Ports**:
- HTTP: 80
- HTTPS: 443
- API: 8000 (localhost only)
- MongoDB: 27017 (localhost only)
- Redis: 6379 (localhost only)
- Prometheus: 9090 (localhost only)
- Grafana: 3000 (localhost only)
- Alertmanager: 9093 (localhost only)

### 5. Minimal Environment

**Purpose**: Enhanced minimal deployment with optional management and monitoring services.

**Services**:
- Core services
- MongoDB Express (optional, management profile)
- Prometheus (optional, monitoring profile)
- Grafana (optional, monitoring profile)

**Configuration**:
```bash
# Core services only
docker-compose -f docker-compose.minimal-enhanced.yml up -d

# With management tools
docker-compose -f docker-compose.minimal-enhanced.yml --profile management up -d

# With monitoring
docker-compose -f docker-compose.minimal-enhanced.yml --profile monitoring up -d

# With both management and monitoring
docker-compose -f docker-compose.minimal-enhanced.yml --profile management --profile monitoring up -d
```

## Environment Switching Workflow

### 1. Automated Switching

```bash
# Switch to development environment
python scripts/env-manager.py switch development

# This generates:
# - .env file with environment-specific variables
# - start-development.sh startup script
# - Validates configuration

# Start the environment
./start-development.sh
```

### 2. Manual Switching

```bash
# 1. Generate environment file
python scripts/env-manager.py generate-env production -o .env

# 2. Validate configuration
python scripts/env-manager.py validate production

# 3. Start services
docker-compose -f docker-compose.production.yml --profile monitoring up -d
```

## Environment Variables

### Core Variables (All Environments)
```bash
# Application Configuration
ENVIRONMENT=production|development|test
DEBUG=true|false
LOG_LEVEL=DEBUG|INFO|WARNING|ERROR

# Database Configuration
MONGO_ROOT_USERNAME=admin
MONGO_ROOT_PASSWORD=secure_password

# Security Configuration
SECRET_KEY=your_secret_key_at_least_32_characters_long

# Port Configuration
API_PORT=8000
MONGODB_PORT=27017
REDIS_PORT=6379
```

### Development-Specific Variables
```bash
# Development Features
RELOAD=true
WORKERS=1

# Development Tools
MONGO_EXPRESS_PORT=8081
REDIS_COMMANDER_PORT=8082
PROMETHEUS_PORT=9090
GRAFANA_PORT=3000
```

### Production-Specific Variables
```bash
# Production Performance
WORKERS=4
MAX_WORKERS=8
WORKER_TIMEOUT=120

# Production Services
HTTP_PORT=80
HTTPS_PORT=443
GRAFANA_ADMIN_PASSWORD=secure_grafana_password
ALERTMANAGER_PORT=9093
NODE_EXPORTER_PORT=9100
```

### Test-Specific Variables
```bash
# Test Configuration
TESTING=true
PYTEST_ARGS=--verbose --tb=short

# Test Ports (avoid conflicts)
API_PORT=8001
MONGODB_PORT=27018
REDIS_PORT=6380
```

## Docker Compose Profiles

### Available Profiles

1. **management** - Database and cache management tools
2. **monitoring** - Prometheus, Grafana, and monitoring stack
3. **testing** - Test runners and test utilities

### Using Profiles

```bash
# Start core services only
docker-compose -f docker-compose.minimal-enhanced.yml up -d

# Start with management profile
docker-compose -f docker-compose.minimal-enhanced.yml --profile management up -d

# Start with multiple profiles
docker-compose -f docker-compose.minimal-enhanced.yml --profile management --profile monitoring up -d
```

## Migration Between Environments

### Development to Production

1. **Export development data** (if needed):
```bash
# Backup development database
docker exec redteam-mongodb-dev mongodump --out /tmp/backup
docker cp redteam-mongodb-dev:/tmp/backup ./dev-backup
```

2. **Switch to production**:
```bash
python scripts/env-manager.py switch production
```

3. **Update production configuration**:
```bash
# Edit .env file with production values
nano .env

# Update passwords and secrets
MONGO_ROOT_PASSWORD=production_password
SECRET_KEY=production_secret_key_32_chars_minimum
GRAFANA_ADMIN_PASSWORD=production_grafana_password
```

4. **Start production environment**:
```bash
./start-production.sh
```

### Test to Production

1. **Validate test results**:
```bash
# Run full test suite
docker-compose -f docker-compose.test.yml --profile testing up -d
docker-compose -f docker-compose.test.yml run test-runner
```

2. **Switch to production**:
```bash
python scripts/env-manager.py switch production
```

3. **Deploy with monitoring**:
```bash
docker-compose -f docker-compose.production.yml --profile monitoring up -d
```

## Monitoring and Logging

### Environment-Specific Monitoring

Each environment includes appropriate monitoring:

- **Development**: Full monitoring with debug information
- **Test**: Minimal monitoring focused on test results
- **Production**: Comprehensive monitoring with alerting
- **Core**: Basic health checks only
- **Minimal**: Optional monitoring via profiles

### Log Management

Logs are managed per environment:

```bash
# View logs for specific environment
docker-compose -f docker-compose.dev.yml logs -f

# View logs for specific service
docker-compose -f docker-compose.production.yml logs -f redteam-api

# Export logs
docker-compose -f docker-compose.production.yml logs > production-logs.txt
```

## Troubleshooting

### Common Issues

#### Port Conflicts
```bash
# Check for port conflicts
netstat -an | grep :8000
netstat -an | grep :27017

# Use different ports for test environment
python scripts/env-manager.py switch test  # Uses ports 8001, 27018, 6380
```

#### Environment Validation Failures
```bash
# Validate environment configuration
python scripts/env-manager.py validate production

# Check Docker Compose syntax
docker-compose -f docker-compose.production.yml config
```

#### Service Startup Issues
```bash
# Check service health
docker-compose -f docker-compose.dev.yml ps

# View service logs
docker-compose -f docker-compose.dev.yml logs mongodb

# Restart specific service
docker-compose -f docker-compose.dev.yml restart redteam-api
```

### Environment-Specific Troubleshooting

#### Development Environment
- Check live reload is working
- Verify development tools are accessible
- Ensure debug logging is enabled

#### Test Environment
- Verify test database is isolated
- Check test runner container logs
- Ensure test ports don't conflict

#### Production Environment
- Verify SSL certificates are valid
- Check security settings are applied
- Monitor resource usage and limits

## Best Practices

### Security

1. **Change default passwords** in all environments
2. **Use strong secret keys** (32+ characters)
3. **Bind services to localhost** in production
4. **Enable SSL/TLS** for production deployments
5. **Regular security updates** for all images

### Performance

1. **Set appropriate resource limits** for each environment
2. **Use SSD storage** for database volumes
3. **Monitor resource usage** regularly
4. **Scale services** based on load

### Maintenance

1. **Regular backups** of production data
2. **Test disaster recovery** procedures
3. **Keep environments in sync** with configuration changes
4. **Document environment-specific customizations**

### Development Workflow

1. **Start with development environment** for new features
2. **Test in test environment** before production
3. **Use core environment** for quick testing
4. **Deploy to production** only after thorough testing

## Advanced Configuration

### Custom Environment Variables

Create custom `.env` files for specific deployments:

```bash
# Create custom environment file
cp .env.production .env.production.staging

# Edit for staging-specific values
nano .env.production.staging

# Use with Docker Compose
docker-compose -f docker-compose.production.yml --env-file .env.production.staging up -d
```

### Environment-Specific Overrides

Create override files for specific environments:

```yaml
# docker-compose.override.yml
version: '3.8'
services:
  redteam-api:
    environment:
      - CUSTOM_SETTING=value
    volumes:
      - ./custom-config:/app/config
```

### Scaling Services

Scale services based on environment needs:

```bash
# Scale API service in production
docker-compose -f docker-compose.production.yml up -d --scale redteam-api=3

# Scale with specific resource limits
docker-compose -f docker-compose.production.yml up -d --scale redteam-api=2
```

## Support and Maintenance

### Health Checks

All environments include health checks:

```bash
# Check service health
docker-compose -f docker-compose.production.yml ps

# Manual health check
curl http://localhost:8000/health
```

### Backup and Recovery

Environment-specific backup procedures:

```bash
# Backup production data
docker exec redteam-mongodb-prod mongodump --out /tmp/backup
docker cp redteam-mongodb-prod:/tmp/backup ./production-backup-$(date +%Y%m%d)

# Backup volumes
docker run --rm -v mongodb_prod_data:/data -v $(pwd):/backup alpine tar czf /backup/mongodb-prod-$(date +%Y%m%d).tar.gz /data
```

### Updates and Upgrades

Update environments systematically:

1. **Test updates in development environment**
2. **Validate in test environment**
3. **Deploy to production with rollback plan**

```bash
# Update images
docker-compose -f docker-compose.production.yml pull

# Restart with new images
docker-compose -f docker-compose.production.yml up -d
```
# Configuration Validation and Repair Tools

This module provides comprehensive configuration validation and automatic repair capabilities for the Red Team Automation system.

## Features

### Configuration Validation
- **Prometheus Configuration**: Validates YAML syntax, scrape configs, rule files, and target reachability
- **Docker Compose Configuration**: Validates service definitions, port conflicts, network references, and dependencies
- **Environment Configuration**: Validates required environment variables, port availability, and file permissions

### Automatic Repair
- **Backup Management**: Automatic backup creation before any repairs
- **Auto-fixable Issues**: Automatically repairs common configuration problems
- **Manual Fix Suggestions**: Provides detailed suggestions for issues requiring manual intervention

### Command-Line Interface
- **Validate**: Check all configurations for issues
- **Repair**: Automatically fix detected problems
- **Backup**: Create configuration backups
- **Restore**: Restore from previous backups
- **List Backups**: View available backup files

## Usage

### Command Line Tool

```bash
# Validate all configurations
python scripts/config-validator.py validate

# Save validation results to file
python scripts/config-validator.py validate --output report.json

# Repair configuration issues
python scripts/config-validator.py repair

# Repair without confirmation prompt
python scripts/config-validator.py repair --yes

# Create configuration backup
python scripts/config-validator.py backup --description "Before update"

# Restore from backup
python scripts/config-validator.py restore backup_file.backup

# List available backups
python scripts/config-validator.py list-backups
```

### PowerShell Script (Windows)

```powershell
# Validate configurations
.\scripts\config-validator.ps1 validate

# Repair with confirmation
.\scripts\config-validator.ps1 repair

# Create backup
.\scripts\config-validator.ps1 backup -Description "Before deployment"
```

### Python API

```python
from src.core.config.validator import ConfigValidator
from src.core.config.repair import ConfigRepairer

# Validate configurations
validator = ConfigValidator()
results = validator.validate_all()
summary = validator.get_summary(results)

# Repair issues
repairer = ConfigRepairer()
repair_results = repairer.repair_all(results)
repair_summary = repairer.get_repair_summary(repair_results)
```

## Validation Checks

### Prometheus Configuration
- ✅ YAML syntax validation
- ✅ Global configuration parameters
- ✅ Scrape configuration validation
- ✅ Job name uniqueness
- ✅ Target reachability testing
- ✅ Rule file existence
- ✅ Alertmanager configuration

### Docker Compose Configuration
- ✅ YAML syntax validation
- ✅ Service image/build requirements
- ✅ Port conflict detection
- ✅ Network reference validation
- ✅ Volume reference validation
- ✅ Dependency validation
- ✅ Health check configuration

### Environment Configuration
- ✅ Required environment variables
- ✅ Secret key strength validation
- ✅ Port availability checking
- ✅ Directory permissions
- ✅ File system access

## Auto-Repair Capabilities

### Prometheus Fixes
- Add default scrape configurations
- Fix invalid scrape intervals
- Add default alertmanager configuration
- Remove unreachable targets

### Docker Compose Fixes
- Add missing image configurations
- Create missing network definitions
- Fix basic service configuration issues

### Environment Fixes
- Create missing directories
- Fix directory permissions
- Generate environment file templates

## Backup System

The backup system automatically creates timestamped backups before any repair operations:

- **Automatic Backups**: Created before each repair operation
- **Metadata Tracking**: Stores original file path, timestamp, and description
- **Safe Restoration**: Creates pre-restore backups when restoring
- **Backup Listing**: View all available backups with metadata

## Configuration Files

### Supported Files
- `docker-compose.yml` - Main Docker Compose configuration
- `docker/prometheus/prometheus.yml` - Prometheus monitoring configuration
- `.env` - Environment variables file

### Backup Location
Backups are stored in `backups/config/` directory with the following naming convention:
- `{filename}_{timestamp}.backup` - The backup file
- `{filename}_{timestamp}.metadata.json` - Backup metadata

## Error Handling

The system provides comprehensive error handling with different severity levels:

- **Critical**: Issues that prevent system startup
- **Error**: Issues that cause functionality problems
- **Warning**: Issues that may cause problems but don't prevent operation
- **Info**: Informational messages about configuration state

## Integration

This module integrates with:
- Red Team Automation core configuration system
- Docker Compose deployment process
- Prometheus monitoring setup
- System diagnostics and health checks

## Testing

Run the test suite:

```bash
# Run all configuration tests
python -m pytest tests/core/config/ -v

# Run specific test files
python -m pytest tests/core/config/test_validator.py -v
python -m pytest tests/core/config/test_repair.py -v
```

## Requirements

- Python 3.8+
- PyYAML for YAML processing
- Pydantic for configuration validation
- Docker and Docker Compose (for deployment)
- Network access for target reachability testing

## Security Considerations

- Sensitive information is never logged or exposed
- Backup files maintain original file permissions
- Configuration validation doesn't modify files without explicit permission
- All repair operations create backups for rollback capability
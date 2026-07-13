"""
Configuration validation system for Red Team Automation.
Validates Prometheus, Docker Compose, and environment configurations.
"""
import os
import yaml
import json
import socket
import subprocess
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from pathlib import Path
from enum import Enum
import re
import logging

logger = logging.getLogger(__name__)


class ValidationSeverity(Enum):
    """Validation issue severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class ValidationIssue:
    """Represents a configuration validation issue."""
    severity: ValidationSeverity
    component: str
    message: str
    location: Optional[str] = None
    suggestion: Optional[str] = None
    auto_fixable: bool = False


@dataclass
class ValidationResult:
    """Result of configuration validation."""
    is_valid: bool
    issues: List[ValidationIssue] = field(default_factory=list)
    warnings: List[ValidationIssue] = field(default_factory=list)
    errors: List[ValidationIssue] = field(default_factory=list)
    
    def add_issue(self, issue: ValidationIssue):
        """Add a validation issue."""
        self.issues.append(issue)
        if issue.severity in [ValidationSeverity.ERROR, ValidationSeverity.CRITICAL]:
            self.errors.append(issue)
            self.is_valid = False
        elif issue.severity == ValidationSeverity.WARNING:
            self.warnings.append(issue)


class PrometheusConfigValidator:
    """Validates Prometheus configuration files."""
    
    def __init__(self, config_path: str = "docker/prometheus/prometheus.yml"):
        self.config_path = Path(config_path)
        self.result = ValidationResult(is_valid=True)
    
    def validate(self) -> ValidationResult:
        """Validate Prometheus configuration."""
        self.result = ValidationResult(is_valid=True)
        
        if not self.config_path.exists():
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.CRITICAL,
                component="prometheus",
                message=f"Prometheus config file not found: {self.config_path}",
                suggestion="Create prometheus.yml configuration file"
            ))
            return self.result
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            self._validate_global_config(config)
            self._validate_scrape_configs(config)
            self._validate_rule_files(config)
            self._validate_alerting_config(config)
            self._validate_targets_reachability(config)
            
        except yaml.YAMLError as e:
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.CRITICAL,
                component="prometheus",
                message=f"Invalid YAML syntax: {str(e)}",
                location=str(self.config_path),
                suggestion="Fix YAML syntax errors"
            ))
        except Exception as e:
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                component="prometheus",
                message=f"Failed to validate config: {str(e)}",
                location=str(self.config_path)
            ))
        
        return self.result
    
    def _validate_global_config(self, config: Dict[str, Any]):
        """Validate global Prometheus configuration."""
        global_config = config.get('global', {})
        
        # Check scrape interval
        scrape_interval = global_config.get('scrape_interval', '15s')
        if not self._is_valid_duration(scrape_interval):
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                component="prometheus",
                message=f"Invalid scrape_interval: {scrape_interval}",
                location="global.scrape_interval",
                suggestion="Use valid duration format (e.g., '15s', '1m')"
            ))
        
        # Check evaluation interval
        eval_interval = global_config.get('evaluation_interval', '15s')
        if not self._is_valid_duration(eval_interval):
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                component="prometheus",
                message=f"Invalid evaluation_interval: {eval_interval}",
                location="global.evaluation_interval",
                suggestion="Use valid duration format (e.g., '15s', '1m')"
            ))
    
    def _validate_scrape_configs(self, config: Dict[str, Any]):
        """Validate scrape configurations."""
        scrape_configs = config.get('scrape_configs', [])
        
        if not scrape_configs:
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                component="prometheus",
                message="No scrape configurations defined",
                location="scrape_configs",
                suggestion="Add at least one scrape configuration"
            ))
            return
        
        job_names = set()
        for i, scrape_config in enumerate(scrape_configs):
            job_name = scrape_config.get('job_name')
            if not job_name:
                self.result.add_issue(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    component="prometheus",
                    message=f"Missing job_name in scrape config {i}",
                    location=f"scrape_configs[{i}].job_name",
                    suggestion="Add job_name field"
                ))
                continue
            
            if job_name in job_names:
                self.result.add_issue(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    component="prometheus",
                    message=f"Duplicate job_name: {job_name}",
                    location=f"scrape_configs[{i}].job_name",
                    suggestion="Use unique job names"
                ))
            job_names.add(job_name)
            
            # Validate targets
            static_configs = scrape_config.get('static_configs', [])
            for j, static_config in enumerate(static_configs):
                targets = static_config.get('targets', [])
                if not targets:
                    self.result.add_issue(ValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        component="prometheus",
                        message=f"No targets defined for job {job_name}",
                        location=f"scrape_configs[{i}].static_configs[{j}].targets",
                        suggestion="Add target endpoints"
                    ))
    
    def _validate_rule_files(self, config: Dict[str, Any]):
        """Validate rule files configuration."""
        rule_files = config.get('rule_files', [])
        
        for rule_file in rule_files:
            rule_path = Path(self.config_path.parent) / rule_file.lstrip('/')
            if not rule_path.exists():
                self.result.add_issue(ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    component="prometheus",
                    message=f"Rule file not found: {rule_file}",
                    location="rule_files",
                    suggestion=f"Create rule file at {rule_path} or remove from configuration"
                ))
    
    def _validate_alerting_config(self, config: Dict[str, Any]):
        """Validate alerting configuration."""
        alerting = config.get('alerting', {})
        alertmanagers = alerting.get('alertmanagers', [])
        
        if not alertmanagers:
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.INFO,
                component="prometheus",
                message="No alertmanagers configured",
                location="alerting.alertmanagers",
                suggestion="Configure alertmanager if alerts are needed"
            ))
    
    def _validate_targets_reachability(self, config: Dict[str, Any]):
        """Validate that scrape targets are reachable."""
        scrape_configs = config.get('scrape_configs', [])
        
        for scrape_config in scrape_configs:
            job_name = scrape_config.get('job_name', 'unknown')
            static_configs = scrape_config.get('static_configs', [])
            
            for static_config in static_configs:
                targets = static_config.get('targets', [])
                for target in targets:
                    if not self._is_target_reachable(target):
                        self.result.add_issue(ValidationIssue(
                            severity=ValidationSeverity.WARNING,
                            component="prometheus",
                            message=f"Target unreachable: {target} (job: {job_name})",
                            location=f"scrape_configs.{job_name}.targets",
                            suggestion="Check if service is running and accessible"
                        ))
    
    def _is_valid_duration(self, duration: str) -> bool:
        """Check if duration string is valid."""
        pattern = r'^\d+[smhd]$'
        return bool(re.match(pattern, duration))
    
    def _is_target_reachable(self, target: str) -> bool:
        """Check if target is reachable."""
        try:
            if ':' in target:
                host, port = target.split(':', 1)
                port = int(port)
            else:
                host = target
                port = 80
            
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        except Exception:
            return False


class DockerComposeValidator:
    """Validates Docker Compose configuration files."""
    
    def __init__(self, config_path: str = "docker-compose.yml"):
        self.config_path = Path(config_path)
        self.result = ValidationResult(is_valid=True)
    
    def validate(self) -> ValidationResult:
        """Validate Docker Compose configuration."""
        self.result = ValidationResult(is_valid=True)
        
        if not self.config_path.exists():
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.CRITICAL,
                component="docker-compose",
                message=f"Docker Compose file not found: {self.config_path}",
                suggestion="Create docker-compose.yml file"
            ))
            return self.result
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            self._validate_version(config)
            self._validate_services(config)
            self._validate_networks(config)
            self._validate_volumes(config)
            self._validate_dependencies(config)
            
        except yaml.YAMLError as e:
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.CRITICAL,
                component="docker-compose",
                message=f"Invalid YAML syntax: {str(e)}",
                location=str(self.config_path),
                suggestion="Fix YAML syntax errors"
            ))
        except Exception as e:
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                component="docker-compose",
                message=f"Failed to validate config: {str(e)}",
                location=str(self.config_path)
            ))
        
        return self.result
    
    def _validate_version(self, config: Dict[str, Any]):
        """Validate Docker Compose version."""
        version = config.get('version')
        if version and not isinstance(version, str):
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                component="docker-compose",
                message="Version should be a string",
                location="version",
                suggestion="Use quoted version number (e.g., '3.8')"
            ))
    
    def _validate_services(self, config: Dict[str, Any]):
        """Validate services configuration."""
        services = config.get('services', {})
        
        if not services:
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.CRITICAL,
                component="docker-compose",
                message="No services defined",
                location="services",
                suggestion="Define at least one service"
            ))
            return
        
        used_ports = set()
        for service_name, service_config in services.items():
            self._validate_service(service_name, service_config, used_ports)
    
    def _validate_service(self, name: str, config: Dict[str, Any], used_ports: set):
        """Validate individual service configuration."""
        # Check for required fields
        if 'image' not in config and 'build' not in config:
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                component="docker-compose",
                message=f"Service {name} missing 'image' or 'build' field",
                location=f"services.{name}",
                suggestion="Add 'image' or 'build' configuration"
            ))
        
        # Validate port mappings
        ports = config.get('ports', [])
        for port_mapping in ports:
            if isinstance(port_mapping, str) and ':' in port_mapping:
                host_port = port_mapping.split(':')[0]
                if host_port in used_ports:
                    self.result.add_issue(ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        component="docker-compose",
                        message=f"Port conflict: {host_port} used by multiple services",
                        location=f"services.{name}.ports",
                        suggestion="Use unique host ports for each service"
                    ))
                used_ports.add(host_port)
        
        # Validate health checks
        healthcheck = config.get('healthcheck')
        if healthcheck:
            test = healthcheck.get('test')
            if not test:
                self.result.add_issue(ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    component="docker-compose",
                    message=f"Service {name} has healthcheck without test command",
                    location=f"services.{name}.healthcheck.test",
                    suggestion="Add test command for healthcheck"
                ))
        
        # Validate environment variables
        environment = config.get('environment', [])
        if isinstance(environment, list):
            for env_var in environment:
                if isinstance(env_var, str) and '=' not in env_var:
                    self.result.add_issue(ValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        component="docker-compose",
                        message=f"Environment variable {env_var} in service {name} has no value",
                        location=f"services.{name}.environment",
                        suggestion="Provide default value or use .env file"
                    ))
    
    def _validate_networks(self, config: Dict[str, Any]):
        """Validate networks configuration."""
        networks = config.get('networks', {})
        services = config.get('services', {})
        
        # Check if services reference non-existent networks
        for service_name, service_config in services.items():
            service_networks = service_config.get('networks', [])
            if isinstance(service_networks, list):
                for network in service_networks:
                    if network not in networks and network != 'default':
                        self.result.add_issue(ValidationIssue(
                            severity=ValidationSeverity.ERROR,
                            component="docker-compose",
                            message=f"Service {service_name} references undefined network: {network}",
                            location=f"services.{service_name}.networks",
                            suggestion=f"Define network '{network}' in networks section"
                        ))
    
    def _validate_volumes(self, config: Dict[str, Any]):
        """Validate volumes configuration."""
        volumes = config.get('volumes', {})
        services = config.get('services', {})
        
        # Check if services reference non-existent named volumes
        for service_name, service_config in services.items():
            service_volumes = service_config.get('volumes', [])
            for volume in service_volumes:
                if isinstance(volume, str) and ':' in volume:
                    source = volume.split(':')[0]
                    # Check if it's a named volume (not a bind mount)
                    if not source.startswith('.') and not source.startswith('/') and source not in volumes:
                        self.result.add_issue(ValidationIssue(
                            severity=ValidationSeverity.WARNING,
                            component="docker-compose",
                            message=f"Service {service_name} references undefined volume: {source}",
                            location=f"services.{service_name}.volumes",
                            suggestion=f"Define volume '{source}' in volumes section or use bind mount"
                        ))
    
    def _validate_dependencies(self, config: Dict[str, Any]):
        """Validate service dependencies."""
        services = config.get('services', {})
        service_names = set(services.keys())
        
        for service_name, service_config in services.items():
            # Check depends_on references
            depends_on = service_config.get('depends_on', [])
            if isinstance(depends_on, dict):
                depends_on = list(depends_on.keys())
            
            for dependency in depends_on:
                if dependency not in service_names:
                    self.result.add_issue(ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        component="docker-compose",
                        message=f"Service {service_name} depends on undefined service: {dependency}",
                        location=f"services.{service_name}.depends_on",
                        suggestion=f"Define service '{dependency}' or remove dependency"
                    ))


class EnvironmentValidator:
    """Validates environment variables and port conflicts."""
    
    def __init__(self):
        self.result = ValidationResult(is_valid=True)
    
    def validate(self) -> ValidationResult:
        """Validate environment configuration."""
        self.result = ValidationResult(is_valid=True)
        
        self._validate_required_env_vars()
        self._validate_port_conflicts()
        self._validate_file_permissions()
        
        return self.result
    
    def _validate_required_env_vars(self):
        """Validate required environment variables."""
        required_vars = [
            'SECRET_KEY',
            'MONGODB_URL'
        ]
        
        for var in required_vars:
            if not os.getenv(var):
                self.result.add_issue(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    component="environment",
                    message=f"Required environment variable not set: {var}",
                    suggestion=f"Set {var} in .env file or environment"
                ))
        
        # Validate SECRET_KEY strength
        secret_key = os.getenv('SECRET_KEY')
        if secret_key and len(secret_key) < 32:
            self.result.add_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                component="environment",
                message="SECRET_KEY is too short (should be at least 32 characters)",
                suggestion="Generate a longer, more secure secret key"
            ))
    
    def _validate_port_conflicts(self):
        """Check for port conflicts on the system."""
        common_ports = {
            8000: "Red Team API",
            27017: "MongoDB",
            6379: "Redis",
            9090: "Prometheus",
            3000: "Grafana",
            9093: "Alertmanager"
        }
        
        for port, service in common_ports.items():
            if self._is_port_in_use(port):
                self.result.add_issue(ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    component="environment",
                    message=f"Port {port} is already in use (needed for {service})",
                    suggestion=f"Stop service using port {port} or change port mapping"
                ))
    
    def _validate_file_permissions(self):
        """Validate file and directory permissions."""
        paths_to_check = [
            'storage',
            'logs',
            'data'
        ]
        
        for path in paths_to_check:
            path_obj = Path(path)
            if path_obj.exists():
                if not os.access(path_obj, os.R_OK | os.W_OK):
                    self.result.add_issue(ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        component="environment",
                        message=f"Insufficient permissions for directory: {path}",
                        suggestion=f"Fix permissions: chmod 755 {path}"
                    ))
            else:
                self.result.add_issue(ValidationIssue(
                    severity=ValidationSeverity.INFO,
                    component="environment",
                    message=f"Directory does not exist: {path}",
                    suggestion=f"Create directory: mkdir -p {path}",
                    auto_fixable=True
                ))
    
    def _is_port_in_use(self, port: int) -> bool:
        """Check if a port is currently in use."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            result = sock.connect_ex(('localhost', port))
            sock.close()
            return result == 0
        except Exception:
            return False


class ConfigValidator:
    """Main configuration validator that orchestrates all validation checks."""
    
    def __init__(self):
        self.prometheus_validator = PrometheusConfigValidator()
        self.docker_compose_validator = DockerComposeValidator()
        self.environment_validator = EnvironmentValidator()
    
    def validate_all(self) -> Dict[str, ValidationResult]:
        """Validate all configuration components."""
        results = {}
        
        logger.info("Starting configuration validation...")
        
        # Validate Prometheus configuration
        logger.info("Validating Prometheus configuration...")
        results['prometheus'] = self.prometheus_validator.validate()
        
        # Validate Docker Compose configuration
        logger.info("Validating Docker Compose configuration...")
        results['docker_compose'] = self.docker_compose_validator.validate()
        
        # Validate environment configuration
        logger.info("Validating environment configuration...")
        results['environment'] = self.environment_validator.validate()
        
        logger.info("Configuration validation completed")
        return results
    
    def get_summary(self, results: Dict[str, ValidationResult]) -> Dict[str, Any]:
        """Get validation summary."""
        total_issues = 0
        total_errors = 0
        total_warnings = 0
        critical_issues = []
        
        for component, result in results.items():
            total_issues += len(result.issues)
            total_errors += len(result.errors)
            total_warnings += len(result.warnings)
            
            # Collect critical issues
            for issue in result.issues:
                if issue.severity == ValidationSeverity.CRITICAL:
                    critical_issues.append(issue)
        
        overall_valid = all(result.is_valid for result in results.values())
        
        return {
            'overall_valid': overall_valid,
            'total_issues': total_issues,
            'total_errors': total_errors,
            'total_warnings': total_warnings,
            'critical_issues': len(critical_issues),
            'components_validated': len(results),
            'results': results
        }
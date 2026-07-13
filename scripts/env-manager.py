#!/usr/bin/env python3
"""
Environment Configuration Manager for Red Team Automation
Manages environment-specific configurations and deployment settings
"""

import os
import sys
import json
import yaml
import argparse
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict

@dataclass
class EnvironmentConfig:
    """Environment configuration data class"""
    name: str
    compose_file: str
    description: str
    default_ports: Dict[str, int]
    default_env_vars: Dict[str, str]
    profiles: List[str]
    resource_limits: Dict[str, Dict[str, str]]
    security_settings: Dict[str, Any]

class EnvironmentManager:
    """Manages environment configurations and deployments"""
    
    def __init__(self):
        self.base_dir = Path.cwd()
        self.config_dir = self.base_dir / "config" / "environments"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        # Define available environments
        self.environments = {
            "core": EnvironmentConfig(
                name="core",
                compose_file="docker-compose.core.yml",
                description="Minimal core services only",
                default_ports={
                    "API_PORT": 8000,
                    "MONGODB_PORT": 27017,
                    "REDIS_PORT": 6379
                },
                default_env_vars={
                    "ENVIRONMENT": "production",
                    "DEBUG": "false",
                    "LOG_LEVEL": "INFO"
                },
                profiles=[],
                resource_limits={
                    "mongodb": {"memory": "512M", "cpus": "0.5"},
                    "redis": {"memory": "128M", "cpus": "0.25"},
                    "api": {"memory": "1G", "cpus": "1.0"}
                },
                security_settings={
                    "bind_localhost": True,
                    "non_root_user": False
                }
            ),
            "development": EnvironmentConfig(
                name="development",
                compose_file="docker-compose.dev.yml",
                description="Development environment with tools and debugging",
                default_ports={
                    "API_PORT": 8000,
                    "MONGODB_PORT": 27017,
                    "REDIS_PORT": 6379,
                    "MONGO_EXPRESS_PORT": 8081,
                    "REDIS_COMMANDER_PORT": 8082,
                    "PROMETHEUS_PORT": 9090,
                    "GRAFANA_PORT": 3000
                },
                default_env_vars={
                    "ENVIRONMENT": "development",
                    "DEBUG": "true",
                    "LOG_LEVEL": "DEBUG",
                    "RELOAD": "true"
                },
                profiles=["monitoring"],
                resource_limits={
                    "mongodb": {"memory": "1G", "cpus": "0.5"},
                    "redis": {"memory": "256M", "cpus": "0.25"},
                    "api": {"memory": "1G", "cpus": "1.0"}
                },
                security_settings={
                    "bind_localhost": False,
                    "non_root_user": False
                }
            ),
            "test": EnvironmentConfig(
                name="test",
                compose_file="docker-compose.test.yml",
                description="Testing environment for CI/CD and automated testing",
                default_ports={
                    "API_PORT": 8001,
                    "MONGODB_PORT": 27018,
                    "REDIS_PORT": 6380
                },
                default_env_vars={
                    "ENVIRONMENT": "test",
                    "DEBUG": "false",
                    "LOG_LEVEL": "WARNING",
                    "TESTING": "true"
                },
                profiles=["testing"],
                resource_limits={
                    "mongodb": {"memory": "256M", "cpus": "0.25"},
                    "redis": {"memory": "64M", "cpus": "0.1"},
                    "api": {"memory": "512M", "cpus": "0.5"}
                },
                security_settings={
                    "bind_localhost": True,
                    "non_root_user": False
                }
            ),
            "production": EnvironmentConfig(
                name="production",
                compose_file="docker-compose.production.yml",
                description="Production environment with full security and monitoring",
                default_ports={
                    "API_PORT": 8000,
                    "MONGODB_PORT": 27017,
                    "REDIS_PORT": 6379,
                    "HTTP_PORT": 80,
                    "HTTPS_PORT": 443,
                    "PROMETHEUS_PORT": 9090,
                    "GRAFANA_PORT": 3000,
                    "ALERTMANAGER_PORT": 9093,
                    "NODE_EXPORTER_PORT": 9100
                },
                default_env_vars={
                    "ENVIRONMENT": "production",
                    "DEBUG": "false",
                    "LOG_LEVEL": "INFO",
                    "WORKERS": "4"
                },
                profiles=["monitoring"],
                resource_limits={
                    "mongodb": {"memory": "4G", "cpus": "2.0"},
                    "redis": {"memory": "1G", "cpus": "0.5"},
                    "api": {"memory": "4G", "cpus": "2.0"}
                },
                security_settings={
                    "bind_localhost": True,
                    "non_root_user": True,
                    "ssl_enabled": True
                }
            ),
            "minimal": EnvironmentConfig(
                name="minimal",
                compose_file="docker-compose.minimal-enhanced.yml",
                description="Enhanced minimal with optional management and monitoring",
                default_ports={
                    "API_PORT": 8000,
                    "MONGODB_PORT": 27017,
                    "REDIS_PORT": 6379,
                    "MONGO_EXPRESS_PORT": 8081,
                    "PROMETHEUS_PORT": 9090,
                    "GRAFANA_PORT": 3000
                },
                default_env_vars={
                    "ENVIRONMENT": "production",
                    "DEBUG": "false",
                    "LOG_LEVEL": "INFO"
                },
                profiles=["management", "monitoring"],
                resource_limits={
                    "mongodb": {"memory": "1G", "cpus": "0.5"},
                    "redis": {"memory": "256M", "cpus": "0.25"},
                    "api": {"memory": "1G", "cpus": "1.0"}
                },
                security_settings={
                    "bind_localhost": True,
                    "non_root_user": False
                }
            )
        }
    
    def list_environments(self) -> None:
        """List all available environments"""
        print("Available environments:")
        print("=" * 50)
        for env_name, config in self.environments.items():
            print(f"• {env_name:12} - {config.description}")
            print(f"  Compose file: {config.compose_file}")
            if config.profiles:
                print(f"  Profiles: {', '.join(config.profiles)}")
            print()
    
    def show_environment_details(self, env_name: str) -> None:
        """Show detailed information about an environment"""
        if env_name not in self.environments:
            print(f"Error: Environment '{env_name}' not found")
            return
        
        config = self.environments[env_name]
        print(f"Environment: {config.name}")
        print("=" * 50)
        print(f"Description: {config.description}")
        print(f"Compose file: {config.compose_file}")
        print()
        
        print("Default Ports:")
        for service, port in config.default_ports.items():
            print(f"  {service}: {port}")
        print()
        
        print("Default Environment Variables:")
        for var, value in config.default_env_vars.items():
            print(f"  {var}={value}")
        print()
        
        if config.profiles:
            print(f"Available Profiles: {', '.join(config.profiles)}")
            print()
        
        print("Resource Limits:")
        for service, limits in config.resource_limits.items():
            print(f"  {service}:")
            for resource, limit in limits.items():
                print(f"    {resource}: {limit}")
        print()
        
        print("Security Settings:")
        for setting, value in config.security_settings.items():
            print(f"  {setting}: {value}")
    
    def generate_env_file(self, env_name: str, output_file: str = None) -> None:
        """Generate .env file for specified environment"""
        if env_name not in self.environments:
            print(f"Error: Environment '{env_name}' not found")
            return
        
        config = self.environments[env_name]
        
        if output_file is None:
            output_file = f".env.{env_name}"
        
        env_content = [
            f"# Environment configuration for {config.name}",
            f"# Generated automatically - {config.description}",
            "",
            "# Core Configuration",
            f"ENVIRONMENT={config.default_env_vars.get('ENVIRONMENT', 'production')}",
            f"DEBUG={config.default_env_vars.get('DEBUG', 'false')}",
            f"LOG_LEVEL={config.default_env_vars.get('LOG_LEVEL', 'INFO')}",
            "",
            "# Database Configuration",
            "MONGO_ROOT_USERNAME=admin",
            "MONGO_ROOT_PASSWORD=change_this_password_in_production",
            "",
            "# Security Configuration",
            "SECRET_KEY=change_this_secret_key_in_production_at_least_32_characters_long",
            "",
            "# Port Configuration"
        ]
        
        for service, port in config.default_ports.items():
            env_content.append(f"{service}={port}")
        
        env_content.extend([
            "",
            "# Additional Environment Variables"
        ])
        
        for var, value in config.default_env_vars.items():
            if var not in ["ENVIRONMENT", "DEBUG", "LOG_LEVEL"]:
                env_content.append(f"{var}={value}")
        
        if env_name == "production":
            env_content.extend([
                "",
                "# Production-specific Configuration",
                "GRAFANA_ADMIN_PASSWORD=change_this_grafana_password",
                "WORKERS=4",
                "MAX_WORKERS=8",
                "WORKER_TIMEOUT=120"
            ])
        
        with open(output_file, 'w') as f:
            f.write('\n'.join(env_content))
        
        print(f"Environment file generated: {output_file}")
        print(f"⚠️  Remember to update passwords and secret keys before deployment!")
    
    def validate_environment(self, env_name: str) -> bool:
        """Validate environment configuration"""
        if env_name not in self.environments:
            print(f"Error: Environment '{env_name}' not found")
            return False
        
        config = self.environments[env_name]
        compose_file = self.base_dir / config.compose_file
        
        print(f"Validating environment: {env_name}")
        print("-" * 30)
        
        # Check if compose file exists
        if not compose_file.exists():
            print(f"❌ Compose file not found: {config.compose_file}")
            return False
        else:
            print(f"✅ Compose file exists: {config.compose_file}")
        
        # Validate compose file syntax
        try:
            import subprocess
            result = subprocess.run(
                ["docker-compose", "-f", str(compose_file), "config"],
                capture_output=True,
                text=True,
                check=True
            )
            print("✅ Compose file syntax is valid")
        except subprocess.CalledProcessError as e:
            print(f"❌ Compose file syntax error: {e.stderr}")
            return False
        except FileNotFoundError:
            print("⚠️  docker-compose not found, skipping syntax validation")
        
        # Check for required directories
        required_dirs = ["storage", "logs", "data"]
        for dir_name in required_dirs:
            dir_path = self.base_dir / dir_name
            if not dir_path.exists():
                print(f"⚠️  Directory missing (will be created): {dir_name}")
                dir_path.mkdir(exist_ok=True)
            else:
                print(f"✅ Directory exists: {dir_name}")
        
        print("✅ Environment validation completed")
        return True
    
    def switch_environment(self, env_name: str, profiles: List[str] = None) -> None:
        """Switch to specified environment"""
        if not self.validate_environment(env_name):
            return
        
        config = self.environments[env_name]
        
        # Generate environment file
        self.generate_env_file(env_name, ".env")
        
        # Create startup script
        startup_script = self._generate_startup_script(config, profiles or [])
        
        script_name = f"start-{env_name}.sh"
        with open(script_name, 'w') as f:
            f.write(startup_script)
        
        # Make script executable (Unix-like systems)
        try:
            os.chmod(script_name, 0o755)
        except:
            pass  # Windows doesn't support chmod
        
        print(f"Environment switched to: {env_name}")
        print(f"Startup script created: {script_name}")
        print(f"Environment file created: .env")
        print()
        print("To start the environment:")
        print(f"  ./{script_name}")
        print("Or manually:")
        if profiles:
            profile_args = " ".join([f"--profile {p}" for p in profiles])
            print(f"  docker-compose -f {config.compose_file} {profile_args} up -d")
        else:
            print(f"  docker-compose -f {config.compose_file} up -d")
    
    def _generate_startup_script(self, config: EnvironmentConfig, profiles: List[str]) -> str:
        """Generate startup script for environment"""
        profile_args = ""
        if profiles:
            profile_args = " ".join([f"--profile {p}" for p in profiles])
        
        script = f"""#!/bin/bash
# Red Team Automation - {config.name.title()} Environment Startup Script
# Generated automatically

set -e

echo "Starting Red Team Automation - {config.name.title()} Environment"
echo "Compose file: {config.compose_file}"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "Error: Docker is not running. Please start Docker first."
    exit 1
fi

# Create necessary directories
mkdir -p storage logs data

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Stop any existing containers
echo "Stopping existing containers..."
docker-compose -f {config.compose_file} down --remove-orphans 2>/dev/null || true

# Start services
echo "Starting services..."
docker-compose -f {config.compose_file} {profile_args} up -d

# Wait for services to be ready
echo "Waiting for services to be ready..."
sleep 10

# Show status
echo "Service status:"
docker-compose -f {config.compose_file} ps

echo "Environment started successfully!"
echo "Access points:"
"""
        
        # Add access points
        for service, port in config.default_ports.items():
            if "API" in service:
                script += f'echo "  API: http://localhost:{port}"\n'
            elif "MONGO_EXPRESS" in service:
                script += f'echo "  MongoDB Express: http://localhost:{port}"\n'
            elif "GRAFANA" in service:
                script += f'echo "  Grafana: http://localhost:{port}"\n'
            elif "PROMETHEUS" in service:
                script += f'echo "  Prometheus: http://localhost:{port}"\n'
        
        return script
    
    def export_config(self, env_name: str, output_file: str) -> None:
        """Export environment configuration to JSON file"""
        if env_name not in self.environments:
            print(f"Error: Environment '{env_name}' not found")
            return
        
        config = self.environments[env_name]
        config_dict = asdict(config)
        
        with open(output_file, 'w') as f:
            json.dump(config_dict, f, indent=2)
        
        print(f"Configuration exported to: {output_file}")

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="Red Team Automation Environment Manager")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # List environments
    subparsers.add_parser("list", help="List available environments")
    
    # Show environment details
    show_parser = subparsers.add_parser("show", help="Show environment details")
    show_parser.add_argument("environment", help="Environment name")
    
    # Generate .env file
    env_parser = subparsers.add_parser("generate-env", help="Generate .env file")
    env_parser.add_argument("environment", help="Environment name")
    env_parser.add_argument("-o", "--output", help="Output file name")
    
    # Validate environment
    validate_parser = subparsers.add_parser("validate", help="Validate environment")
    validate_parser.add_argument("environment", help="Environment name")
    
    # Switch environment
    switch_parser = subparsers.add_parser("switch", help="Switch to environment")
    switch_parser.add_argument("environment", help="Environment name")
    switch_parser.add_argument("-p", "--profiles", nargs="*", help="Docker Compose profiles to enable")
    
    # Export configuration
    export_parser = subparsers.add_parser("export", help="Export environment configuration")
    export_parser.add_argument("environment", help="Environment name")
    export_parser.add_argument("-o", "--output", required=True, help="Output JSON file")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    manager = EnvironmentManager()
    
    if args.command == "list":
        manager.list_environments()
    elif args.command == "show":
        manager.show_environment_details(args.environment)
    elif args.command == "generate-env":
        manager.generate_env_file(args.environment, args.output)
    elif args.command == "validate":
        manager.validate_environment(args.environment)
    elif args.command == "switch":
        manager.switch_environment(args.environment, args.profiles)
    elif args.command == "export":
        manager.export_config(args.environment, args.output)

if __name__ == "__main__":
    main()
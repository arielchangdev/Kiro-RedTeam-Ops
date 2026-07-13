#!/usr/bin/env python3
"""
Configuration validation and repair script for Red Team Automation.
This script provides a simple interface to validate and repair system configurations.
"""
import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from src.core.config.cli import main
except ImportError:
    print("Error: Could not import configuration tools.")
    print("Please ensure you're running this script from the project root directory.")
    print(f"Current working directory: {os.getcwd()}")
    print(f"Project root: {project_root}")
    sys.exit(1)

if __name__ == '__main__':
    main()
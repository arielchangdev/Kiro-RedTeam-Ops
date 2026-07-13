"""
Exfiltration services for red team automation system.
Provides data exfiltration simulation capabilities.
"""

from .sensitive_data_scanner import SensitiveDataScanner
from .exfiltration_simulator import ExfiltrationSimulator

__all__ = ['SensitiveDataScanner', 'ExfiltrationSimulator']
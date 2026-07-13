"""
Data exfiltration simulation module package.
Provides modules for simulating data exfiltration attacks.
"""

from .sensitive_data_scanner import SensitiveDataScannerModule
from .exfiltration_simulator import ExfiltrationSimulatorModule

__all__ = ['SensitiveDataScannerModule', 'ExfiltrationSimulatorModule']
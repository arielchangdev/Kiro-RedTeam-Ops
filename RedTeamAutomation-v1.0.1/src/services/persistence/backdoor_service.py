"""
Backdoor establishment service for persistence module.
Implements multiple persistence mechanisms with stealth techniques.
"""
import os
import time
import base64
import hashlib
import subprocess
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import logging
import tempfile
import shutil
import random
import string

from ...core.interfaces.data_models import SecurityFinding, Severity, FindingType


class PersistenceType(Enum):
    """Types of persistence mechanisms."""
    REGISTRY_KEY = "registry_key"
    SCHEDULED_TASK = "scheduled_task"
    SERVICE = "service"
    STARTUP_FOLDER = "startup_folder"
    WMI_EVENT = "wmi_event"
    DLL_HIJACKING = "dll_hijacking"
    LOGON_SCRIPT = "logon_script"
    BROWSER_EXTENSION = "browser_extension"


class StealthTechnique(Enum):
    """Stealth and evasion techniques."""
    PROCESS_HOLLOWING = "process_hollowing"
    DLL_INJECTION = "dll_injection"
    REFLECTIVE_DLL = "reflective_dll"
    FILELESS = "fileless"
    TIMESTOMP = "timestomp"
    ALTERNATE_DATA_STREAM = "alternate_data_stream"
    ROOTKIT = "rootkit"
    LIVING_OFF_LAND = "living_off_land"


@dataclass
class BackdoorConfig:
    """Configuration for backdoor establishment."""
    persistence_type: PersistenceType
    stealth_techniques: List[StealthTechnique]
    target_system: str
    payload_path: Optional[str] = None
    callback_url: Optional[str] = None
    callback_port: int = 443
    encryption_key: Optional[str] = None
    obfuscation_level: int = 3  # 1-5 scale
    cleanup_after: Optional[timedelta] = None
    test_mode: bool = True  # Safe mode for testing


@dataclass
class BackdoorResult:
    """Result of backdoor establishment attempt."""
    success: bool
    persistence_type: PersistenceType
    stealth_techniques: List[StealthTechnique]
    backdoor_id: str
    installation_path: str
    registry_keys: List[str]
    scheduled_tasks: List[str]
    services: List[str]
    files_created: List[str]
    detection_evasion_score: float  # 0-1 scale
    stability_score: float  # 0-1 scale
    cleanup_instructions: List[str]
    error_message: Optional[str] = None
    installation_time: datetime = None


class BackdoorService:
    """Service for establishing persistence mechanisms with stealth techniques."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.active_backdoors: Dict[str, BackdoorResult] = {}
        self.test_mode = True  # Always start in test mode for safety
        
    def establish_backdoor(self, config: BackdoorConfig) -> BackdoorResult:
        """
        Establish a backdoor using specified persistence mechanism and stealth techniques.
        
        Args:
            config: Backdoor configuration
            
        Returns:
            BackdoorResult: Result of backdoor establishment
        """
        self.logger.info(f"Establishing backdoor: {config.persistence_type.value}")
        
        # Generate unique backdoor ID
        backdoor_id = self._generate_backdoor_id()
        
        try:
            # Validate configuration
            if not self._validate_config(config):
                return BackdoorResult(
                    success=False,
                    persistence_type=config.persistence_type,
                    stealth_techniques=config.stealth_techniques,
                    backdoor_id=backdoor_id,
                    installation_path="",
                    registry_keys=[],
                    scheduled_tasks=[],
                    services=[],
                    files_created=[],
                    detection_evasion_score=0.0,
                    stability_score=0.0,
                    cleanup_instructions=[],
                    error_message="Invalid configuration"
                )
            
            # Apply stealth techniques
            stealth_result = self._apply_stealth_techniques(config)
            
            # Establish persistence mechanism
            persistence_result = self._establish_persistence(config, stealth_result)
            
            # Calculate scores
            evasion_score = self._calculate_evasion_score(config, persistence_result)
            stability_score = self._calculate_stability_score(config, persistence_result)
            
            # Generate cleanup instructions
            cleanup_instructions = self._generate_cleanup_instructions(persistence_result)
            
            result = BackdoorResult(
                success=persistence_result['success'],
                persistence_type=config.persistence_type,
                stealth_techniques=config.stealth_techniques,
                backdoor_id=backdoor_id,
                installation_path=persistence_result.get('installation_path', ''),
                registry_keys=persistence_result.get('registry_keys', []),
                scheduled_tasks=persistence_result.get('scheduled_tasks', []),
                services=persistence_result.get('services', []),
                files_created=persistence_result.get('files_created', []),
                detection_evasion_score=evasion_score,
                stability_score=stability_score,
                cleanup_instructions=cleanup_instructions,
                installation_time=datetime.now()
            )
            
            # Store active backdoor for tracking
            if result.success:
                self.active_backdoors[backdoor_id] = result
                
                # Schedule cleanup if specified
                if config.cleanup_after:
                    self._schedule_cleanup(backdoor_id, config.cleanup_after)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error establishing backdoor: {str(e)}")
            return BackdoorResult(
                success=False,
                persistence_type=config.persistence_type,
                stealth_techniques=config.stealth_techniques,
                backdoor_id=backdoor_id,
                installation_path="",
                registry_keys=[],
                scheduled_tasks=[],
                services=[],
                files_created=[],
                detection_evasion_score=0.0,
                stability_score=0.0,
                cleanup_instructions=[],
                error_message=str(e)
            )
    
    def establish_multiple_backdoors(self, configs: List[BackdoorConfig]) -> List[BackdoorResult]:
        """
        Establish multiple backdoors for redundancy.
        
        Args:
            configs: List of backdoor configurations
            
        Returns:
            List[BackdoorResult]: Results of all backdoor attempts
        """
        results = []
        
        for config in configs:
            result = self.establish_backdoor(config)
            results.append(result)
            
            # Add delay between installations to avoid detection
            if len(configs) > 1:
                time.sleep(random.uniform(5, 15))
        
        return results
    
    def test_backdoor_stability(self, backdoor_id: str) -> Dict[str, Any]:
        """
        Test the stability and functionality of an established backdoor.
        
        Args:
            backdoor_id: ID of the backdoor to test
            
        Returns:
            Dict containing test results
        """
        if backdoor_id not in self.active_backdoors:
            return {
                'success': False,
                'error': 'Backdoor not found'
            }
        
        backdoor = self.active_backdoors[backdoor_id]
        
        try:
            # Test persistence mechanism
            persistence_active = self._test_persistence_mechanism(backdoor)
            
            # Test stealth effectiveness
            stealth_effective = self._test_stealth_effectiveness(backdoor)
            
            # Test callback functionality (if applicable)
            callback_working = self._test_callback_functionality(backdoor)
            
            return {
                'success': True,
                'backdoor_id': backdoor_id,
                'persistence_active': persistence_active,
                'stealth_effective': stealth_effective,
                'callback_working': callback_working,
                'overall_stability': (persistence_active + stealth_effective + callback_working) / 3,
                'test_timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error testing backdoor stability: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def cleanup_backdoor(self, backdoor_id: str) -> bool:
        """
        Clean up a specific backdoor and remove all artifacts.
        
        Args:
            backdoor_id: ID of the backdoor to clean up
            
        Returns:
            bool: True if cleanup successful
        """
        if backdoor_id not in self.active_backdoors:
            self.logger.warning(f"Backdoor {backdoor_id} not found for cleanup")
            return False
        
        backdoor = self.active_backdoors[backdoor_id]
        
        try:
            # Execute cleanup instructions
            for instruction in backdoor.cleanup_instructions:
                self._execute_cleanup_instruction(instruction)
            
            # Remove from active backdoors
            del self.active_backdoors[backdoor_id]
            
            self.logger.info(f"Successfully cleaned up backdoor {backdoor_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error cleaning up backdoor {backdoor_id}: {str(e)}")
            return False
    
    def cleanup_all_backdoors(self) -> Dict[str, bool]:
        """
        Clean up all active backdoors.
        
        Returns:
            Dict mapping backdoor IDs to cleanup success status
        """
        results = {}
        
        for backdoor_id in list(self.active_backdoors.keys()):
            results[backdoor_id] = self.cleanup_backdoor(backdoor_id)
        
        return results
    
    def get_active_backdoors(self) -> List[BackdoorResult]:
        """Get list of all active backdoors."""
        return list(self.active_backdoors.values())
    
    def generate_stealth_payload(self, config: BackdoorConfig) -> str:
        """
        Generate a stealthy payload based on configuration.
        
        Args:
            config: Backdoor configuration
            
        Returns:
            str: Path to generated payload
        """
        # In test mode, generate harmless test payload
        if config.test_mode or self.test_mode:
            return self._generate_test_payload(config)
        
        # In real mode, this would generate actual payload
        # For safety, we'll always use test mode in this implementation
        return self._generate_test_payload(config)
    
    def _validate_config(self, config: BackdoorConfig) -> bool:
        """Validate backdoor configuration."""
        if not config.target_system:
            return False
        
        if not config.persistence_type:
            return False
        
        # Additional validation logic
        return True
    
    def _generate_backdoor_id(self) -> str:
        """Generate unique backdoor identifier."""
        timestamp = str(int(time.time()))
        random_suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
        return f"bd_{timestamp}_{random_suffix}"
    
    def _apply_stealth_techniques(self, config: BackdoorConfig) -> Dict[str, Any]:
        """Apply stealth and evasion techniques."""
        stealth_result = {
            'techniques_applied': [],
            'obfuscation_level': config.obfuscation_level,
            'evasion_score': 0.0
        }
        
        for technique in config.stealth_techniques:
            if technique == StealthTechnique.FILELESS:
                stealth_result['techniques_applied'].append('fileless_execution')
                stealth_result['evasion_score'] += 0.2
            
            elif technique == StealthTechnique.TIMESTOMP:
                stealth_result['techniques_applied'].append('timestamp_manipulation')
                stealth_result['evasion_score'] += 0.15
            
            elif technique == StealthTechnique.LIVING_OFF_LAND:
                stealth_result['techniques_applied'].append('living_off_land_binaries')
                stealth_result['evasion_score'] += 0.25
            
            elif technique == StealthTechnique.ALTERNATE_DATA_STREAM:
                stealth_result['techniques_applied'].append('ads_hiding')
                stealth_result['evasion_score'] += 0.1
        
        # Cap evasion score at 1.0
        stealth_result['evasion_score'] = min(1.0, stealth_result['evasion_score'])
        
        return stealth_result
    
    def _establish_persistence(self, config: BackdoorConfig, stealth_result: Dict[str, Any]) -> Dict[str, Any]:
        """Establish the actual persistence mechanism."""
        result = {
            'success': False,
            'installation_path': '',
            'registry_keys': [],
            'scheduled_tasks': [],
            'services': [],
            'files_created': []
        }
        
        try:
            if config.persistence_type == PersistenceType.REGISTRY_KEY:
                result.update(self._establish_registry_persistence(config))
            
            elif config.persistence_type == PersistenceType.SCHEDULED_TASK:
                result.update(self._establish_scheduled_task_persistence(config))
            
            elif config.persistence_type == PersistenceType.SERVICE:
                result.update(self._establish_service_persistence(config))
            
            elif config.persistence_type == PersistenceType.STARTUP_FOLDER:
                result.update(self._establish_startup_folder_persistence(config))
            
            elif config.persistence_type == PersistenceType.WMI_EVENT:
                result.update(self._establish_wmi_persistence(config))
            
            else:
                result['success'] = False
                result['error'] = f"Unsupported persistence type: {config.persistence_type}"
            
        except Exception as e:
            result['success'] = False
            result['error'] = str(e)
        
        return result
    
    def _establish_registry_persistence(self, config: BackdoorConfig) -> Dict[str, Any]:
        """Establish registry-based persistence (test mode only)."""
        if not config.test_mode and not self.test_mode:
            raise ValueError("Registry persistence only available in test mode")
        
        # Simulate registry persistence establishment
        registry_key = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run\SecurityUpdate"
        
        return {
            'success': True,
            'installation_path': 'C:\\Windows\\Temp\\secupdate.exe',
            'registry_keys': [registry_key],
            'scheduled_tasks': [],
            'services': [],
            'files_created': ['C:\\Windows\\Temp\\secupdate.exe']
        }
    
    def _establish_scheduled_task_persistence(self, config: BackdoorConfig) -> Dict[str, Any]:
        """Establish scheduled task persistence (test mode only)."""
        if not config.test_mode and not self.test_mode:
            raise ValueError("Scheduled task persistence only available in test mode")
        
        # Simulate scheduled task creation
        task_name = "SystemMaintenanceTask"
        
        return {
            'success': True,
            'installation_path': 'C:\\Windows\\System32\\maintenance.exe',
            'registry_keys': [],
            'scheduled_tasks': [task_name],
            'services': [],
            'files_created': ['C:\\Windows\\System32\\maintenance.exe']
        }
    
    def _establish_service_persistence(self, config: BackdoorConfig) -> Dict[str, Any]:
        """Establish Windows service persistence (test mode only)."""
        if not config.test_mode and not self.test_mode:
            raise ValueError("Service persistence only available in test mode")
        
        # Simulate service creation
        service_name = "WindowsSecurityService"
        
        return {
            'success': True,
            'installation_path': 'C:\\Windows\\System32\\winsecserv.exe',
            'registry_keys': [r"HKLM\SYSTEM\CurrentControlSet\Services\WindowsSecurityService"],
            'scheduled_tasks': [],
            'services': [service_name],
            'files_created': ['C:\\Windows\\System32\\winsecserv.exe']
        }
    
    def _establish_startup_folder_persistence(self, config: BackdoorConfig) -> Dict[str, Any]:
        """Establish startup folder persistence (test mode only)."""
        if not config.test_mode and not self.test_mode:
            raise ValueError("Startup folder persistence only available in test mode")
        
        # Simulate startup folder placement
        startup_path = r"C:\Users\%USERNAME%\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup\update.exe"
        
        return {
            'success': True,
            'installation_path': startup_path,
            'registry_keys': [],
            'scheduled_tasks': [],
            'services': [],
            'files_created': [startup_path]
        }
    
    def _establish_wmi_persistence(self, config: BackdoorConfig) -> Dict[str, Any]:
        """Establish WMI event-based persistence (test mode only)."""
        if not config.test_mode and not self.test_mode:
            raise ValueError("WMI persistence only available in test mode")
        
        # Simulate WMI event subscription
        return {
            'success': True,
            'installation_path': 'C:\\Windows\\Temp\\wmi_handler.exe',
            'registry_keys': [],
            'scheduled_tasks': [],
            'services': [],
            'files_created': ['C:\\Windows\\Temp\\wmi_handler.exe']
        }
    
    def _calculate_evasion_score(self, config: BackdoorConfig, persistence_result: Dict[str, Any]) -> float:
        """Calculate detection evasion score."""
        base_score = 0.3  # Base score for any persistence
        
        # Add points for stealth techniques
        for technique in config.stealth_techniques:
            if technique == StealthTechnique.FILELESS:
                base_score += 0.2
            elif technique == StealthTechnique.LIVING_OFF_LAND:
                base_score += 0.25
            elif technique == StealthTechnique.TIMESTOMP:
                base_score += 0.15
            else:
                base_score += 0.1
        
        # Add points for obfuscation level
        base_score += (config.obfuscation_level / 5) * 0.2
        
        return min(1.0, base_score)
    
    def _calculate_stability_score(self, config: BackdoorConfig, persistence_result: Dict[str, Any]) -> float:
        """Calculate persistence stability score."""
        if not persistence_result.get('success', False):
            return 0.0
        
        base_score = 0.5
        
        # Different persistence types have different stability
        if config.persistence_type == PersistenceType.SERVICE:
            base_score += 0.3
        elif config.persistence_type == PersistenceType.REGISTRY_KEY:
            base_score += 0.25
        elif config.persistence_type == PersistenceType.SCHEDULED_TASK:
            base_score += 0.2
        else:
            base_score += 0.15
        
        return min(1.0, base_score)
    
    def _generate_cleanup_instructions(self, persistence_result: Dict[str, Any]) -> List[str]:
        """Generate cleanup instructions for the established persistence."""
        instructions = []
        
        # Registry key cleanup
        for reg_key in persistence_result.get('registry_keys', []):
            instructions.append(f"DELETE_REGISTRY_KEY:{reg_key}")
        
        # Scheduled task cleanup
        for task in persistence_result.get('scheduled_tasks', []):
            instructions.append(f"DELETE_SCHEDULED_TASK:{task}")
        
        # Service cleanup
        for service in persistence_result.get('services', []):
            instructions.append(f"DELETE_SERVICE:{service}")
        
        # File cleanup
        for file_path in persistence_result.get('files_created', []):
            instructions.append(f"DELETE_FILE:{file_path}")
        
        return instructions
    
    def _schedule_cleanup(self, backdoor_id: str, cleanup_after: timedelta) -> None:
        """Schedule automatic cleanup of backdoor."""
        # In a real implementation, this would use a task scheduler
        # For now, we'll just log the scheduled cleanup
        cleanup_time = datetime.now() + cleanup_after
        self.logger.info(f"Scheduled cleanup for backdoor {backdoor_id} at {cleanup_time}")
    
    def _test_persistence_mechanism(self, backdoor: BackdoorResult) -> float:
        """Test if persistence mechanism is still active."""
        # Simulate persistence test
        return random.uniform(0.7, 1.0)  # High success rate for test
    
    def _test_stealth_effectiveness(self, backdoor: BackdoorResult) -> float:
        """Test stealth effectiveness against detection."""
        # Simulate stealth test
        return backdoor.detection_evasion_score * random.uniform(0.8, 1.0)
    
    def _test_callback_functionality(self, backdoor: BackdoorResult) -> float:
        """Test callback functionality."""
        # Simulate callback test
        return random.uniform(0.6, 0.9)
    
    def _execute_cleanup_instruction(self, instruction: str) -> None:
        """Execute a cleanup instruction."""
        # Parse instruction
        if ':' not in instruction:
            return
        
        action, target = instruction.split(':', 1)
        
        # In test mode, just log the cleanup action
        self.logger.info(f"Cleanup action: {action} -> {target}")
        
        # In real implementation, would execute actual cleanup
        # For safety, we only simulate cleanup
    
    def _generate_test_payload(self, config: BackdoorConfig) -> str:
        """Generate harmless test payload."""
        # Create a temporary test file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("# Test payload for persistence testing\n")
            f.write(f"# Generated at: {datetime.now()}\n")
            f.write(f"# Persistence type: {config.persistence_type.value}\n")
            f.write("# This is a harmless test file\n")
            return f.name
    
    def create_security_finding(self, backdoor_result: BackdoorResult) -> SecurityFinding:
        """Create a security finding from backdoor establishment result."""
        if backdoor_result.success:
            severity = Severity.HIGH if backdoor_result.detection_evasion_score > 0.7 else Severity.MEDIUM
            title = f"Successful Persistence Establishment - {backdoor_result.persistence_type.value}"
            description = f"""
            Successfully established persistence mechanism using {backdoor_result.persistence_type.value}.
            
            Stealth Techniques Applied: {', '.join([t.value for t in backdoor_result.stealth_techniques])}
            Detection Evasion Score: {backdoor_result.detection_evasion_score:.2f}
            Stability Score: {backdoor_result.stability_score:.2f}
            
            Installation Details:
            - Installation Path: {backdoor_result.installation_path}
            - Registry Keys: {len(backdoor_result.registry_keys)}
            - Scheduled Tasks: {len(backdoor_result.scheduled_tasks)}
            - Services: {len(backdoor_result.services)}
            - Files Created: {len(backdoor_result.files_created)}
            """
        else:
            severity = Severity.LOW
            title = f"Failed Persistence Establishment - {backdoor_result.persistence_type.value}"
            description = f"Failed to establish persistence: {backdoor_result.error_message}"
        
        # Ensure we have at least one affected asset
        affected_assets = []
        if backdoor_result.installation_path:
            affected_assets.append(backdoor_result.installation_path)
        else:
            # For failed attempts, use the target system as affected asset
            affected_assets.append("target_system")
        
        return SecurityFinding(
            id=f"persistence_{backdoor_result.backdoor_id}",
            title=title,
            description=description.strip(),
            severity=severity,
            finding_type=FindingType.ACCESS_CONTROL,
            affected_assets=affected_assets,
            remediation="Implement endpoint detection and response (EDR) solutions, monitor for persistence mechanisms, and regularly audit system startup locations.",
            references=[
                "https://attack.mitre.org/tactics/TA0003/",
                "https://www.microsoft.com/en-us/security/blog/2021/01/20/deep-dive-into-the-solorigate-second-stage-activation-from-sunburst-to-teardrop-and-raindrop/"
            ],
            module_source="persistence.backdoor_service"
        )
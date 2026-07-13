"""Data passing manager for inter-module communication."""

from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
import copy
import logging

from src.core.interfaces.base_module import ModuleResult, ExecutionContext


class DataType(Enum):
    """Types of data that can be passed between modules."""
    RECONNAISSANCE = "reconnaissance"
    VULNERABILITY = "vulnerability"
    EXPLOITATION = "exploitation"
    PERSISTENCE = "persistence"
    EXFILTRATION = "exfiltration"
    METADATA = "metadata"


@dataclass
class DataPacket:
    """Data packet for inter-module communication."""
    id: str
    source_module: str
    target_module: Optional[str]
    data_type: DataType
    data: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    security_level: str = "standard"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DataFlow:
    """Represents data flow between modules."""
    from_module: str
    to_module: str
    data_mappings: Dict[str, str]
    transformations: List[str] = field(default_factory=list)
    filters: Dict[str, Any] = field(default_factory=dict)


class DataPassingManager:
    """Manages secure data transfer between modules."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.data_store: Dict[str, DataPacket] = {}
        self.data_flows: List[DataFlow] = []
        self.module_data: Dict[str, Dict[str, Any]] = {}
        self.security_filters: Dict[str, callable] = {}
        
        self._initialize_standard_flows()
        self._initialize_security_filters()
    
    def store_module_result(self, module_name: str, result: ModuleResult) -> str:
        """Store module result data."""
        packet_id = f"{module_name}_{datetime.now().timestamp()}"
        
        packet = DataPacket(
            id=packet_id,
            source_module=module_name,
            target_module=None,
            data_type=self._determine_data_type(module_name),
            data=result.data,
            security_level="standard",
            metadata={'execution_time': result.execution_time}
        )
        
        self.data_store[packet_id] = packet
        self.module_data[module_name] = result.data
        
        return packet_id
    
    def get_data_for_module(self, target_module: str, source_modules: List[str]) -> Dict[str, Any]:
        """Get processed data for target module."""
        combined_data = {}
        
        for source_module in source_modules:
            if source_module in self.module_data:
                combined_data[source_module] = copy.deepcopy(self.module_data[source_module])
        
        return combined_data
    
    def create_execution_context(self, exercise_id: str, target_config: Dict[str, Any], 
                                current_module: str) -> ExecutionContext:
        """Create execution context with data from previous modules."""
        previous_results = {}
        
        for module_name, data in self.module_data.items():
            if module_name != current_module:
                previous_results[module_name] = copy.deepcopy(data)
        
        return ExecutionContext(
            exercise_id=exercise_id,
            target_config=target_config,
            previous_results=previous_results,
            security_constraints={},
            timestamp=datetime.now()
        )
    
    def clear_exercise_data(self, exercise_id: str) -> None:
        """Clear all data for a specific exercise."""
        self.module_data.clear()
        self.data_store.clear()
    
    def get_data_summary(self) -> Dict[str, Any]:
        """Get summary of stored data."""
        return {
            'total_packets': len(self.data_store),
            'modules_with_data': list(self.module_data.keys()),
            'data_flows': len(self.data_flows),
            'data_types': []
        }
    
    def _determine_data_type(self, module_name: str) -> DataType:
        """Determine data type based on module name."""
        type_mapping = {
            'reconnaissance': DataType.RECONNAISSANCE,
            'vulnerability': DataType.VULNERABILITY,
            'exploitation': DataType.EXPLOITATION,
            'persistence': DataType.PERSISTENCE,
            'exfiltration': DataType.EXFILTRATION
        }
        return type_mapping.get(module_name, DataType.METADATA)
    
    def register_data_flow(self, flow: DataFlow) -> None:
        """Register a new data flow between modules."""
        self.data_flows.append(flow)
        self.logger.info(f"Registered data flow: {flow.from_module} -> {flow.to_module}")
    
    def transform_data(self, data: Dict[str, Any], transformations: List[str]) -> Dict[str, Any]:
        """Apply transformations to data."""
        transformed_data = copy.deepcopy(data)
        
        for transformation in transformations:
            if hasattr(self, f'_transform_{transformation}'):
                transform_func = getattr(self, f'_transform_{transformation}')
                transformed_data = transform_func(transformed_data)
            else:
                self.logger.warning(f"Unknown transformation: {transformation}")
        
        return transformed_data
    
    def apply_security_filters(self, data: Dict[str, Any], security_level: str = "standard") -> Dict[str, Any]:
        """Apply security filters to data based on security level."""
        if security_level == "standard":
            return data
        
        filtered_data = copy.deepcopy(data)
        
        for filter_name, filter_func in self.security_filters.items():
            if self._contains_sensitive_data(filtered_data, filter_name):
                filtered_data = filter_func(filtered_data)
        
        return filtered_data
    
    def _initialize_standard_flows(self) -> None:
        """Initialize standard data flows between modules."""
        # Reconnaissance -> Vulnerability
        self.data_flows.append(DataFlow(
            from_module='reconnaissance',
            to_module='vulnerability',
            data_mappings={
                'discovered_assets': 'scan_targets',
                'services': 'service_list',
                'attack_surface': 'attack_vectors'
            },
            transformations=['normalize_targets', 'filter_authorized_targets']
        ))
        
        # Vulnerability -> Exploitation
        self.data_flows.append(DataFlow(
            from_module='vulnerability',
            to_module='exploitation',
            data_mappings={
                'exploitable_vulns': 'attack_targets',
                'vulnerabilities': 'vuln_database',
                'risk_assessment': 'priority_matrix'
            },
            transformations=['prioritize_by_risk', 'filter_exploitable']
        ))
        
        # Exploitation -> Persistence
        self.data_flows.append(DataFlow(
            from_module='exploitation',
            to_module='persistence',
            data_mappings={
                'compromised_systems': 'target_systems',
                'access_gained': 'access_status',
                'attack_results': 'exploitation_context'
            },
            transformations=['extract_access_points', 'validate_persistence_targets']
        ))
        
        # Persistence -> Exfiltration
        self.data_flows.append(DataFlow(
            from_module='persistence',
            to_module='exfiltration',
            data_mappings={
                'persistent_access_points': 'access_points',
                'backdoors_created': 'backdoor_list',
                'persistence_established': 'access_confirmed'
            },
            transformations=['validate_access', 'prepare_exfiltration_targets']
        ))
    
    def _initialize_security_filters(self) -> None:
        """Initialize security filters for sensitive data."""
        self.security_filters = {
            'credentials': self._filter_credentials,
            'passwords': self._filter_passwords,
            'tokens': self._filter_tokens,
            'keys': self._filter_keys,
            'personal_data': self._filter_personal_data
        }
    
    def _contains_sensitive_data(self, data: Dict[str, Any], data_type: str) -> bool:
        """Check if data contains sensitive information of specified type."""
        sensitive_keys = {
            'credentials': ['username', 'password', 'credential', 'auth'],
            'passwords': ['password', 'passwd', 'pwd', 'pass'],
            'tokens': ['token', 'jwt', 'bearer', 'api_key'],
            'keys': ['key', 'secret', 'private_key', 'public_key'],
            'personal_data': ['email', 'phone', 'ssn', 'address', 'name']
        }
        
        keys_to_check = sensitive_keys.get(data_type, [])
        
        def check_nested(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if any(sensitive_key in key.lower() for sensitive_key in keys_to_check):
                        return True
                    if check_nested(value):
                        return True
            elif isinstance(obj, list):
                for item in obj:
                    if check_nested(item):
                        return True
            return False
        
        return check_nested(data)
    
    def _filter_credentials(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter credential information from data."""
        filtered_data = copy.deepcopy(data)
        
        def filter_nested(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if 'password' in key.lower() or 'passwd' in key.lower():
                        obj[key] = '[FILTERED]'
                    elif 'secret' in key.lower() and isinstance(value, str):
                        obj[key] = '[FILTERED]'
                    else:
                        filter_nested(value)
            elif isinstance(obj, list):
                for item in obj:
                    filter_nested(item)
        
        filter_nested(filtered_data)
        return filtered_data
    
    def _filter_passwords(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter password information from data."""
        return self._filter_credentials(data)
    
    def _filter_tokens(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter token information from data."""
        filtered_data = copy.deepcopy(data)
        
        def filter_nested(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if any(token_key in key.lower() for token_key in ['token', 'jwt', 'bearer', 'api_key']):
                        obj[key] = '[FILTERED]'
                    else:
                        filter_nested(value)
            elif isinstance(obj, list):
                for item in obj:
                    filter_nested(item)
        
        filter_nested(filtered_data)
        return filtered_data
    
    def _filter_keys(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter key information from data."""
        filtered_data = copy.deepcopy(data)
        
        def filter_nested(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if any(key_word in key.lower() for key_word in ['key', 'private', 'public']):
                        if isinstance(value, str) and len(value) > 20:  # Likely a key
                            obj[key] = '[FILTERED]'
                    else:
                        filter_nested(value)
            elif isinstance(obj, list):
                for item in obj:
                    filter_nested(item)
        
        filter_nested(filtered_data)
        return filtered_data
    
    def _filter_personal_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter personal data information."""
        filtered_data = copy.deepcopy(data)
        
        def filter_nested(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if any(personal_key in key.lower() for personal_key in ['email', 'phone', 'ssn', 'address']):
                        if isinstance(value, str):
                            obj[key] = '[FILTERED]'
                    else:
                        filter_nested(value)
            elif isinstance(obj, list):
                for item in obj:
                    filter_nested(item)
        
        filter_nested(filtered_data)
        return filtered_data
    
    def _determine_security_level(self, data: Dict[str, Any]) -> str:
        """Determine security level based on data content."""
        high_security_indicators = ['password', 'credential', 'token', 'key', 'secret']
        
        def check_nested(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if any(indicator in key.lower() for indicator in high_security_indicators):
                        return True
                    if check_nested(value):
                        return True
            elif isinstance(obj, list):
                for item in obj:
                    if check_nested(item):
                        return True
            return False
        
        return 'high' if check_nested(data) else 'standard'
    
    # Data transformation methods
    def _transform_normalize_targets(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize target format for vulnerability scanning."""
        if 'discovered_assets' in data:
            normalized_targets = []
            for asset in data['discovered_assets']:
                if isinstance(asset, dict) and 'ip' in asset:
                    normalized_targets.append({
                        'target': asset['ip'],
                        'hostname': asset.get('hostname', ''),
                        'type': 'host'
                    })
            data['normalized_targets'] = normalized_targets
        return data
    
    def _transform_filter_authorized_targets(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter only authorized targets."""
        # This would integrate with authorization system
        # For now, just pass through all targets
        return data
    
    def _transform_prioritize_by_risk(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Prioritize vulnerabilities by risk score."""
        if 'vulnerabilities' in data:
            vulnerabilities = data['vulnerabilities']
            sorted_vulns = sorted(vulnerabilities, 
                                key=lambda v: v.get('cvss_score', 0.0), 
                                reverse=True)
            data['prioritized_vulnerabilities'] = sorted_vulns
        return data
    
    def _transform_filter_exploitable(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter only exploitable vulnerabilities."""
        if 'vulnerabilities' in data:
            exploitable = [v for v in data['vulnerabilities'] if v.get('exploitable', False)]
            data['exploitable_only'] = exploitable
        return data
    
    def _transform_extract_access_points(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract access points from exploitation results."""
        if 'compromised_systems' in data:
            access_points = []
            for system in data['compromised_systems']:
                access_points.append({
                    'target': system.get('target'),
                    'access_level': system.get('access_level'),
                    'method': system.get('method')
                })
            data['extracted_access_points'] = access_points
        return data
    
    def _transform_validate_persistence_targets(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate targets for persistence establishment."""
        # Add validation logic here
        return data
    
    def _transform_validate_access(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate persistent access points."""
        # Add access validation logic here
        return data
    
    def _transform_prepare_exfiltration_targets(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare targets for data exfiltration."""
        if 'persistent_access_points' in data:
            exfil_targets = []
            for access_point in data['persistent_access_points']:
                if access_point.get('stability') in ['high', 'medium']:
                    exfil_targets.append({
                        'target': access_point.get('target'),
                        'access_method': access_point.get('method'),
                        'priority': 'high' if access_point.get('stability') == 'high' else 'medium'
                    })
            data['exfiltration_targets'] = exfil_targets
        return data    
    
    def register_data_flow(self, flow: DataFlow) -> None:
        """Register a new data flow between modules."""
        self.data_flows.append(flow)
        self.logger.info(f"Registered data flow: {flow.from_module} -> {flow.to_module}")
    
    def transform_data(self, data: Dict[str, Any], transformations: List[str]) -> Dict[str, Any]:
        """Apply transformations to data."""
        transformed_data = copy.deepcopy(data)
        
        for transformation in transformations:
            if hasattr(self, f'_transform_{transformation}'):
                transform_func = getattr(self, f'_transform_{transformation}')
                transformed_data = transform_func(transformed_data)
            else:
                self.logger.warning(f"Unknown transformation: {transformation}")
        
        return transformed_data
    
    def apply_security_filters(self, data: Dict[str, Any], security_level: str = "standard") -> Dict[str, Any]:
        """Apply security filters to data based on security level."""
        if security_level == "standard":
            return data
        
        filtered_data = copy.deepcopy(data)
        
        for filter_name, filter_func in self.security_filters.items():
            if self._contains_sensitive_data(filtered_data, filter_name):
                filtered_data = filter_func(filtered_data)
        
        return filtered_data
    
    def _initialize_standard_flows(self) -> None:
        """Initialize standard data flows between modules."""
        # Reconnaissance -> Vulnerability
        self.data_flows.append(DataFlow(
            from_module='reconnaissance',
            to_module='vulnerability',
            data_mappings={
                'discovered_assets': 'scan_targets',
                'services': 'service_list',
                'attack_surface': 'attack_vectors'
            },
            transformations=['normalize_targets', 'filter_authorized_targets']
        ))
        
        # Vulnerability -> Exploitation
        self.data_flows.append(DataFlow(
            from_module='vulnerability',
            to_module='exploitation',
            data_mappings={
                'exploitable_vulns': 'attack_targets',
                'vulnerabilities': 'vuln_database',
                'risk_assessment': 'priority_matrix'
            },
            transformations=['prioritize_by_risk', 'filter_exploitable']
        ))
        
        # Exploitation -> Persistence
        self.data_flows.append(DataFlow(
            from_module='exploitation',
            to_module='persistence',
            data_mappings={
                'compromised_systems': 'target_systems',
                'access_gained': 'access_status',
                'attack_results': 'exploitation_context'
            },
            transformations=['extract_access_points', 'validate_persistence_targets']
        ))
        
        # Persistence -> Exfiltration
        self.data_flows.append(DataFlow(
            from_module='persistence',
            to_module='exfiltration',
            data_mappings={
                'persistent_access_points': 'access_points',
                'backdoors_created': 'backdoor_list',
                'persistence_established': 'access_confirmed'
            },
            transformations=['validate_access', 'prepare_exfiltration_targets']
        ))
    
    def _initialize_security_filters(self) -> None:
        """Initialize security filters for sensitive data."""
        self.security_filters = {
            'credentials': self._filter_credentials,
            'passwords': self._filter_passwords,
            'tokens': self._filter_tokens,
            'keys': self._filter_keys,
            'personal_data': self._filter_personal_data
        }
    
    def _contains_sensitive_data(self, data: Dict[str, Any], data_type: str) -> bool:
        """Check if data contains sensitive information of specified type."""
        sensitive_keys = {
            'credentials': ['username', 'password', 'credential', 'auth'],
            'passwords': ['password', 'passwd', 'pwd', 'pass'],
            'tokens': ['token', 'jwt', 'bearer', 'api_key'],
            'keys': ['key', 'secret', 'private_key', 'public_key'],
            'personal_data': ['email', 'phone', 'ssn', 'address', 'name']
        }
        
        keys_to_check = sensitive_keys.get(data_type, [])
        
        def check_nested(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if any(sensitive_key in key.lower() for sensitive_key in keys_to_check):
                        return True
                    if check_nested(value):
                        return True
            elif isinstance(obj, list):
                for item in obj:
                    if check_nested(item):
                        return True
            return False
        
        return check_nested(data)
    
    def _filter_credentials(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter credential information from data."""
        filtered_data = copy.deepcopy(data)
        
        def filter_nested(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if 'password' in key.lower() or 'passwd' in key.lower():
                        obj[key] = '[FILTERED]'
                    elif 'secret' in key.lower() and isinstance(value, str):
                        obj[key] = '[FILTERED]'
                    else:
                        filter_nested(value)
            elif isinstance(obj, list):
                for item in obj:
                    filter_nested(item)
        
        filter_nested(filtered_data)
        return filtered_data
    
    def _filter_passwords(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter password information from data."""
        return self._filter_credentials(data)
    
    def _filter_tokens(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter token information from data."""
        filtered_data = copy.deepcopy(data)
        
        def filter_nested(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if any(token_key in key.lower() for token_key in ['token', 'jwt', 'bearer', 'api_key']):
                        obj[key] = '[FILTERED]'
                    else:
                        filter_nested(value)
            elif isinstance(obj, list):
                for item in obj:
                    filter_nested(item)
        
        filter_nested(filtered_data)
        return filtered_data
    
    def _filter_keys(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter key information from data."""
        filtered_data = copy.deepcopy(data)
        
        def filter_nested(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if any(key_word in key.lower() for key_word in ['key', 'private', 'public']):
                        if isinstance(value, str) and len(value) > 20:  # Likely a key
                            obj[key] = '[FILTERED]'
                    else:
                        filter_nested(value)
            elif isinstance(obj, list):
                for item in obj:
                    filter_nested(item)
        
        filter_nested(filtered_data)
        return filtered_data
    
    def _filter_personal_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter personal data information."""
        filtered_data = copy.deepcopy(data)
        
        def filter_nested(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if any(personal_key in key.lower() for personal_key in ['email', 'phone', 'ssn', 'address']):
                        if isinstance(value, str):
                            obj[key] = '[FILTERED]'
                    else:
                        filter_nested(value)
            elif isinstance(obj, list):
                for item in obj:
                    filter_nested(item)
        
        filter_nested(filtered_data)
        return filtered_data
    
    def _determine_security_level(self, data: Dict[str, Any]) -> str:
        """Determine security level based on data content."""
        high_security_indicators = ['password', 'credential', 'token', 'key', 'secret']
        
        def check_nested(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if any(indicator in key.lower() for indicator in high_security_indicators):
                        return True
                    if check_nested(value):
                        return True
            elif isinstance(obj, list):
                for item in obj:
                    if check_nested(item):
                        return True
            return False
        
        return 'high' if check_nested(data) else 'standard'
    
    # Data transformation methods
    def _transform_normalize_targets(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize target format for vulnerability scanning."""
        if 'discovered_assets' in data:
            normalized_targets = []
            for asset in data['discovered_assets']:
                if isinstance(asset, dict) and 'ip' in asset:
                    normalized_targets.append({
                        'target': asset['ip'],
                        'hostname': asset.get('hostname', ''),
                        'type': 'host'
                    })
            data['normalized_targets'] = normalized_targets
        return data
    
    def _transform_filter_authorized_targets(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter only authorized targets."""
        # This would integrate with authorization system
        # For now, just pass through all targets
        return data
    
    def _transform_prioritize_by_risk(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Prioritize vulnerabilities by risk score."""
        if 'vulnerabilities' in data:
            vulnerabilities = data['vulnerabilities']
            sorted_vulns = sorted(vulnerabilities, 
                                key=lambda v: v.get('cvss_score', 0.0), 
                                reverse=True)
            data['prioritized_vulnerabilities'] = sorted_vulns
        return data
    
    def _transform_filter_exploitable(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Filter only exploitable vulnerabilities."""
        if 'vulnerabilities' in data:
            exploitable = [v for v in data['vulnerabilities'] if v.get('exploitable', False)]
            data['exploitable_only'] = exploitable
        return data
    
    def _transform_extract_access_points(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract access points from exploitation results."""
        if 'compromised_systems' in data:
            access_points = []
            for system in data['compromised_systems']:
                access_points.append({
                    'target': system.get('target'),
                    'access_level': system.get('access_level'),
                    'method': system.get('method')
                })
            data['extracted_access_points'] = access_points
        return data
    
    def _transform_validate_persistence_targets(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate targets for persistence establishment."""
        # Add validation logic here
        return data
    
    def _transform_validate_access(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate persistent access points."""
        # Add access validation logic here
        return data
    
    def _transform_prepare_exfiltration_targets(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare targets for data exfiltration."""
        if 'persistent_access_points' in data:
            exfil_targets = []
            for access_point in data['persistent_access_points']:
                if access_point.get('stability') in ['high', 'medium']:
                    exfil_targets.append({
                        'target': access_point.get('target'),
                        'access_method': access_point.get('method'),
                        'priority': 'high' if access_point.get('stability') == 'high' else 'medium'
                    })
            data['exfiltration_targets'] = exfil_targets
        return data
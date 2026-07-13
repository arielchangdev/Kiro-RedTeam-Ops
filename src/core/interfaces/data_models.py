"""
Data model interfaces and types for red team automation system.
Defines core data structures used throughout the system.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
from enum import Enum
from abc import ABC, abstractmethod
import re
import ipaddress
from pydantic import BaseModel, field_validator, Field, ConfigDict


class Severity(str, Enum):
    """Security finding severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class FindingType(str, Enum):
    """Types of security findings."""
    VULNERABILITY = "vulnerability"
    MISCONFIGURATION = "misconfiguration"
    WEAK_CREDENTIAL = "weak_credential"
    INFORMATION_DISCLOSURE = "information_disclosure"
    ACCESS_CONTROL = "access_control"


class ExerciseStatus(str, Enum):
    """Exercise execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ModuleType(str, Enum):
    """Types of security modules."""
    RECONNAISSANCE = "reconnaissance"
    VULNERABILITY_SCAN = "vulnerability_scan"
    EXPLOITATION = "exploitation"
    PERSISTENCE = "persistence"
    EXFILTRATION = "exfiltration"


class TestScopeType(str, Enum):
    """Types of test scopes for exercises."""
    RECONNAISSANCE_ONLY = "reconnaissance_only"
    VULNERABILITY_SCANNING = "vulnerability_scanning"
    FULL_PENETRATION_TEST = "full_penetration_test"
    COMPLIANCE_CHECK = "compliance_check"
    CUSTOM = "custom"


class AuthorizationLevel(str, Enum):
    """Authorization levels for testing."""
    FULL = "full"
    LIMITED = "limited"
    READ_ONLY = "read_only"


# Validation interfaces
class DataValidator(ABC):
    """Abstract base class for data validation."""
    
    @abstractmethod
    def validate(self, data: Any) -> bool:
        """Validate data and return True if valid."""
        pass
    
    @abstractmethod
    def get_validation_errors(self, data: Any) -> List[str]:
        """Get list of validation errors."""
        pass


class NetworkValidator(DataValidator):
    """Validator for network-related data."""
    
    def validate_ip_address(self, ip: str) -> bool:
        """Validate IP address format."""
        try:
            ipaddress.ip_address(ip)
            return True
        except ValueError:
            return False
    
    def validate_ip_range(self, ip_range: str) -> bool:
        """Validate IP range/CIDR format."""
        try:
            ipaddress.ip_network(ip_range, strict=False)
            return True
        except ValueError:
            return False
    
    def validate_domain(self, domain: str) -> bool:
        """Validate domain name format."""
        domain_pattern = re.compile(
            r'^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)*[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$'
        )
        return bool(domain_pattern.match(domain))
    
    def validate(self, data: Any) -> bool:
        """Validate network data."""
        errors = self.get_validation_errors(data)
        return len(errors) == 0
    
    def get_validation_errors(self, data: Any) -> List[str]:
        """Get validation errors for network data."""
        errors = []
        if isinstance(data, dict):
            if 'ip_address' in data and not self.validate_ip_address(data['ip_address']):
                errors.append(f"Invalid IP address: {data['ip_address']}")
            if 'domain' in data and not self.validate_domain(data['domain']):
                errors.append(f"Invalid domain: {data['domain']}")
        return errors


class SecurityValidator(DataValidator):
    """Validator for security-related data."""
    
    def validate_cvss_score(self, score: float) -> bool:
        """Validate CVSS score range."""
        return 0.0 <= score <= 10.0
    
    def validate_severity(self, severity: str) -> bool:
        """Validate severity level."""
        return severity in [s.value for s in Severity]
    
    def validate(self, data: Any) -> bool:
        """Validate security data."""
        errors = self.get_validation_errors(data)
        return len(errors) == 0
    
    def get_validation_errors(self, data: Any) -> List[str]:
        """Get validation errors for security data."""
        errors = []
        if isinstance(data, dict):
            if 'cvss_score' in data and data['cvss_score'] is not None:
                if not self.validate_cvss_score(data['cvss_score']):
                    errors.append(f"Invalid CVSS score: {data['cvss_score']}")
            if 'severity' in data and not self.validate_severity(data['severity']):
                errors.append(f"Invalid severity: {data['severity']}")
        return errors


class SecurityFinding(BaseModel):
    """Security finding discovered during assessment."""
    id: str = Field(..., min_length=1, description="Unique identifier for the finding")
    title: str = Field(..., min_length=1, max_length=200, description="Finding title")
    description: str = Field(..., min_length=1, description="Detailed description")
    severity: Severity = Field(..., description="Severity level")
    finding_type: FindingType = Field(..., description="Type of finding")
    cvss_score: Optional[float] = Field(None, ge=0.0, le=10.0, description="CVSS score")
    affected_assets: List[str] = Field(default_factory=list, description="Affected assets")
    exploit_proof: Optional[str] = Field(None, description="Proof of concept exploit")
    remediation: str = Field(..., min_length=1, description="Remediation steps")
    references: List[str] = Field(default_factory=list, description="External references")
    discovered_at: datetime = Field(default_factory=datetime.now, description="Discovery timestamp")
    module_source: str = Field(..., min_length=1, description="Source module")
    
    @field_validator('cvss_score')
    @classmethod
    def validate_cvss_score(cls, v):
        if v is not None and not (0.0 <= v <= 10.0):
            raise ValueError('CVSS score must be between 0.0 and 10.0')
        return v
    
    @field_validator('affected_assets')
    @classmethod
    def validate_affected_assets(cls, v):
        if not v:
            raise ValueError('At least one affected asset must be specified')
        return v
    
    model_config = ConfigDict(use_enum_values=True)


class AttackPath(BaseModel):
    """Attack path from initial access to objective."""
    id: str = Field(..., min_length=1, description="Unique identifier")
    name: str = Field(..., min_length=1, max_length=100, description="Attack path name")
    description: str = Field(..., min_length=1, description="Detailed description")
    steps: List[Dict[str, Any]] = Field(default_factory=list, description="Attack steps")
    success_probability: float = Field(..., ge=0.0, le=1.0, description="Success probability")
    impact_level: Severity = Field(..., description="Impact severity")
    required_privileges: str = Field(..., description="Required privilege level")
    detection_difficulty: str = Field(..., description="Detection difficulty level")
    
    @field_validator('steps')
    @classmethod
    def validate_steps(cls, v):
        if not v:
            raise ValueError('Attack path must have at least one step')
        for step in v:
            if not isinstance(step, dict) or 'action' not in step:
                raise ValueError('Each step must be a dict with an action field')
        return v
    
    model_config = ConfigDict(use_enum_values=True)


class Recommendation(BaseModel):
    """Security improvement recommendation."""
    id: str = Field(..., min_length=1, description="Unique identifier")
    title: str = Field(..., min_length=1, max_length=200, description="Recommendation title")
    description: str = Field(..., min_length=1, description="Detailed description")
    priority: Severity = Field(..., description="Priority level")
    effort_level: str = Field(..., pattern="^(low|medium|high)$", description="Implementation effort")
    cost_estimate: str = Field(..., pattern="^(low|medium|high)$", description="Cost estimate")
    implementation_steps: List[str] = Field(default_factory=list, description="Implementation steps")
    related_findings: List[str] = Field(default_factory=list, description="Related finding IDs")
    compliance_frameworks: List[str] = Field(default_factory=list, description="Compliance frameworks")
    
    @field_validator('implementation_steps')
    @classmethod
    def validate_implementation_steps(cls, v):
        if not v:
            raise ValueError('At least one implementation step must be provided')
        return v
    
    model_config = ConfigDict(use_enum_values=True)


class AssetInfo(BaseModel):
    """Information about discovered asset."""
    ip_address: str = Field(..., description="IP address of the asset")
    hostname: Optional[str] = Field(None, description="Hostname if available")
    operating_system: Optional[str] = Field(None, description="Operating system")
    open_ports: List[int] = Field(default_factory=list, description="Open ports")
    services: List[Dict[str, Any]] = Field(default_factory=list, description="Running services")
    vulnerabilities: List[str] = Field(default_factory=list, description="Known vulnerabilities")
    discovery_method: str = Field(..., description="How the asset was discovered")
    last_seen: datetime = Field(default_factory=datetime.now, description="Last seen timestamp")
    
    @field_validator('ip_address')
    @classmethod
    def validate_ip_address(cls, v):
        try:
            ipaddress.ip_address(v)
        except ValueError:
            raise ValueError('Invalid IP address format')
        return v
    
    @field_validator('open_ports')
    @classmethod
    def validate_ports(cls, v):
        for port in v:
            if not (1 <= port <= 65535):
                raise ValueError(f'Invalid port number: {port}')
        return v


class ExecutionStep(BaseModel):
    """Individual step in exercise execution timeline."""
    step_id: str = Field(..., min_length=1, description="Unique step identifier")
    module_name: str = Field(..., min_length=1, description="Module that executed this step")
    action: str = Field(..., min_length=1, description="Action performed")
    target: str = Field(..., min_length=1, description="Target of the action")
    timestamp: datetime = Field(default_factory=datetime.now, description="Execution timestamp")
    duration: float = Field(..., ge=0.0, description="Duration in seconds")
    status: str = Field(..., pattern="^(success|failure|partial|skipped)$", description="Execution status")
    result_summary: str = Field(..., description="Summary of results")
    details: Dict[str, Any] = Field(default_factory=dict, description="Detailed results")
    



class TestScope(BaseModel):
    """Test scope definition and constraints."""
    included_networks: List[str] = Field(default_factory=list, description="Included network ranges")
    excluded_networks: List[str] = Field(default_factory=list, description="Excluded network ranges")
    included_domains: List[str] = Field(default_factory=list, description="Included domains")
    excluded_domains: List[str] = Field(default_factory=list, description="Excluded domains")
    allowed_ports: List[int] = Field(default_factory=list, description="Allowed ports")
    forbidden_operations: List[str] = Field(default_factory=list, description="Forbidden operations")
    time_constraints: Dict[str, Any] = Field(default_factory=dict, description="Time constraints")
    compliance_requirements: List[str] = Field(default_factory=list, description="Compliance requirements")
    
    @field_validator('included_networks', 'excluded_networks')
    @classmethod
    def validate_networks(cls, v):
        validator = NetworkValidator()
        for network in v:
            if not validator.validate_ip_range(network):
                raise ValueError(f'Invalid network range: {network}')
        return v
    
    @field_validator('included_domains', 'excluded_domains')
    @classmethod
    def validate_domains(cls, v):
        validator = NetworkValidator()
        for domain in v:
            if not validator.validate_domain(domain):
                raise ValueError(f'Invalid domain: {domain}')
        return v
    
    @field_validator('allowed_ports')
    @classmethod
    def validate_ports(cls, v):
        for port in v:
            if not (1 <= port <= 65535):
                raise ValueError(f'Invalid port number: {port}')
        return v
    
    def is_target_in_scope(self, target: str) -> bool:
        """Check if target is within defined scope."""
        validator = NetworkValidator()
        
        # Check if target is an IP address
        if validator.validate_ip_address(target):
            target_ip = ipaddress.ip_address(target)
            
            # Check excluded networks first
            for excluded in self.excluded_networks:
                if target_ip in ipaddress.ip_network(excluded, strict=False):
                    return False
            
            # Check included networks
            if self.included_networks:
                for included in self.included_networks:
                    if target_ip in ipaddress.ip_network(included, strict=False):
                        return True
                return False
            
        # Check if target is a domain
        elif validator.validate_domain(target):
            # Check excluded domains first
            for excluded in self.excluded_domains:
                if target.endswith(excluded) or target == excluded:
                    return False
            
            # Check included domains
            if self.included_domains:
                for included in self.included_domains:
                    if target.endswith(included) or target == included:
                        return True
                return False
        
        return True
    
    def is_operation_allowed(self, operation: str) -> bool:
        """Check if operation is allowed within scope."""
        return operation not in self.forbidden_operations


class TargetConfig(BaseModel):
    """Target configuration for red team exercise."""
    id: str = Field(..., min_length=1, description="Unique identifier")
    name: str = Field(..., min_length=1, max_length=200, description="Target name")
    domain: str = Field(..., description="Primary domain")
    ip_ranges: List[str] = Field(default_factory=list, description="IP ranges to test")
    excluded_ips: List[str] = Field(default_factory=list, description="IPs to exclude")
    authorized_by: str = Field(..., min_length=1, description="Authorization contact")
    authorization_document: str = Field(..., min_length=1, description="Authorization document path")
    authorization_level: AuthorizationLevel = Field(default=AuthorizationLevel.LIMITED, description="Authorization level")
    test_scope: TestScope = Field(default_factory=TestScope, description="Test scope definition")
    created_at: datetime = Field(default_factory=datetime.now, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.now, description="Last update timestamp")
    contact_email: Optional[str] = Field(None, description="Contact email")
    contact_phone: Optional[str] = Field(None, description="Contact phone")
    business_hours: Optional[Dict[str, Any]] = Field(None, description="Business hours constraints")
    emergency_contact: Optional[str] = Field(None, description="Emergency contact")
    
    @field_validator('domain')
    @classmethod
    def validate_domain(cls, v):
        validator = NetworkValidator()
        if not validator.validate_domain(v):
            raise ValueError(f'Invalid domain format: {v}')
        return v
    
    @field_validator('ip_ranges', 'excluded_ips')
    @classmethod
    def validate_ip_ranges(cls, v):
        validator = NetworkValidator()
        for ip_range in v:
            # Check if it's a single IP or CIDR range
            if '/' not in ip_range:
                # Single IP address
                if not validator.validate_ip_address(ip_range):
                    raise ValueError(f'Invalid IP address: {ip_range}')
            else:
                # CIDR range
                if not validator.validate_ip_range(ip_range):
                    raise ValueError(f'Invalid IP range: {ip_range}')
        return v
    
    @field_validator('contact_email')
    @classmethod
    def validate_email(cls, v):
        if v is not None:
            email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
            if not email_pattern.match(v):
                raise ValueError(f'Invalid email format: {v}')
        return v
    
    def is_ip_in_scope(self, ip: str) -> bool:
        """Check if IP is within target scope."""
        validator = NetworkValidator()
        if not validator.validate_ip_address(ip):
            return False
        
        target_ip = ipaddress.ip_address(ip)
        
        # Check excluded IPs first
        for excluded in self.excluded_ips:
            if '/' in excluded:
                if target_ip in ipaddress.ip_network(excluded, strict=False):
                    return False
            else:
                if target_ip == ipaddress.ip_address(excluded):
                    return False
        
        # Check included ranges
        if self.ip_ranges:
            for ip_range in self.ip_ranges:
                if '/' in ip_range:
                    if target_ip in ipaddress.ip_network(ip_range, strict=False):
                        return True
                else:
                    if target_ip == ipaddress.ip_address(ip_range):
                        return True
            return False
        
        return True
    
    def validate_authorization(self) -> bool:
        """Validate that proper authorization is in place."""
        # Check required fields
        if not self.authorized_by or not self.authorization_document:
            return False
        
        # Check authorization level requirements
        if self.authorization_level == AuthorizationLevel.FULL:
            # Full authorization requires emergency contact
            if not self.emergency_contact:
                return False
        
        return True
    
    def get_authorization_summary(self) -> Dict[str, Any]:
        """Get authorization summary for audit purposes."""
        return {
            "authorized_by": self.authorized_by,
            "authorization_document": self.authorization_document,
            "authorization_level": self.authorization_level,
            "contact_email": self.contact_email,
            "emergency_contact": self.emergency_contact,
            "created_at": self.created_at.isoformat(),
            "scope_summary": {
                "domain": self.domain,
                "ip_ranges_count": len(self.ip_ranges),
                "excluded_ips_count": len(self.excluded_ips),
                "test_scope_networks": len(self.test_scope.included_networks)
            }
        }
    
    model_config = ConfigDict(use_enum_values=True)


class ExerciseResult(BaseModel):
    """Results from a red team exercise execution."""
    exercise_id: str = Field(..., min_length=1, description="Unique exercise identifier")
    target_config: TargetConfig = Field(..., description="Target configuration used")
    execution_timeline: List[ExecutionStep] = Field(default_factory=list, description="Execution timeline")
    findings: List[SecurityFinding] = Field(default_factory=list, description="Security findings")
    attack_paths: List[AttackPath] = Field(default_factory=list, description="Discovered attack paths")
    recommendations: List[Recommendation] = Field(default_factory=list, description="Security recommendations")
    risk_score: float = Field(default=0.0, ge=0.0, le=10.0, description="Overall risk score")
    status: ExerciseStatus = Field(default=ExerciseStatus.PENDING, description="Exercise status")
    start_time: Optional[datetime] = Field(None, description="Exercise start time")
    end_time: Optional[datetime] = Field(None, description="Exercise end time")
    duration_seconds: Optional[float] = Field(None, ge=0.0, description="Total duration in seconds")
    modules_executed: List[str] = Field(default_factory=list, description="List of executed modules")
    success_rate: float = Field(default=0.0, ge=0.0, le=1.0, description="Success rate of attacks")
    coverage_percentage: float = Field(default=0.0, ge=0.0, le=100.0, description="Target coverage percentage")
    workflow_id: Optional[str] = Field(None, description="Associated workflow identifier")
    
    @field_validator('execution_timeline')
    @classmethod
    def validate_timeline_order(cls, v):
        """Validate that timeline steps are in chronological order."""
        if len(v) > 1:
            for i in range(1, len(v)):
                if v[i].timestamp < v[i-1].timestamp:
                    raise ValueError('Execution timeline must be in chronological order')
        return v
    
    @field_validator('end_time')
    @classmethod
    def validate_end_time(cls, v, info):
        """Validate that end time is after start time."""
        if v is not None and 'start_time' in info.data and info.data['start_time'] is not None:
            if v < info.data['start_time']:
                raise ValueError('End time must be after start time')
        return v
    
    def calculate_risk_score(self) -> float:
        """Calculate overall risk score based on findings."""
        if not self.findings:
            return 0.0
        
        # Weight findings by severity
        severity_weights = {
            Severity.CRITICAL: 10.0,
            Severity.HIGH: 7.5,
            Severity.MEDIUM: 5.0,
            Severity.LOW: 2.5,
            Severity.INFO: 1.0
        }
        
        total_score = 0.0
        max_possible = 0.0
        
        for finding in self.findings:
            weight = severity_weights.get(finding.severity, 1.0)
            if finding.cvss_score is not None:
                total_score += finding.cvss_score * weight
                max_possible += 10.0 * weight
            else:
                # Use severity-based scoring if CVSS not available
                score = severity_weights.get(finding.severity, 1.0)
                total_score += score * weight
                max_possible += 10.0 * weight
        
        if max_possible == 0:
            return 0.0
        
        # Normalize to 0-10 scale
        normalized_score = (total_score / max_possible) * 10.0
        return min(10.0, max(0.0, normalized_score))
    
    def calculate_success_rate(self) -> float:
        """Calculate success rate based on execution steps."""
        if not self.execution_timeline:
            return 0.0
        
        successful_steps = sum(1 for step in self.execution_timeline if step.status == "success")
        return successful_steps / len(self.execution_timeline)
    
    def get_findings_by_severity(self) -> Dict[Severity, List[SecurityFinding]]:
        """Group findings by severity level."""
        grouped = {severity: [] for severity in Severity}
        for finding in self.findings:
            grouped[finding.severity].append(finding)
        return grouped
    
    def get_attack_surface_summary(self) -> Dict[str, Any]:
        """Get summary of discovered attack surface."""
        assets = set()
        ports = set()
        services = set()
        
        for finding in self.findings:
            assets.update(finding.affected_assets)
        
        # Extract port and service info from findings
        for finding in self.findings:
            if 'port' in finding.description.lower():
                # Simple extraction - in real implementation would be more sophisticated
                import re
                port_matches = re.findall(r'\b(\d{1,5})\b', finding.description)
                for port in port_matches:
                    if 1 <= int(port) <= 65535:
                        ports.add(int(port))
        
        return {
            "total_assets": len(assets),
            "affected_assets": list(assets),
            "discovered_ports": list(ports),
            "total_findings": len(self.findings),
            "critical_findings": len([f for f in self.findings if f.severity == Severity.CRITICAL]),
            "high_findings": len([f for f in self.findings if f.severity == Severity.HIGH])
        }
    
    def generate_executive_summary(self) -> Dict[str, Any]:
        """Generate executive summary of the exercise."""
        findings_by_severity = self.get_findings_by_severity()
        attack_surface = self.get_attack_surface_summary()
        
        return {
            "exercise_id": self.exercise_id,
            "target_name": self.target_config.name,
            "target_domain": self.target_config.domain,
            "status": self.status,
            "duration_hours": self.duration_seconds / 3600 if self.duration_seconds else 0,
            "risk_score": self.risk_score,
            "success_rate": self.success_rate,
            "coverage_percentage": self.coverage_percentage,
            "findings_summary": {
                "total": len(self.findings),
                "critical": len(findings_by_severity[Severity.CRITICAL]),
                "high": len(findings_by_severity[Severity.HIGH]),
                "medium": len(findings_by_severity[Severity.MEDIUM]),
                "low": len(findings_by_severity[Severity.LOW]),
                "info": len(findings_by_severity[Severity.INFO])
            },
            "attack_paths_count": len(self.attack_paths),
            "recommendations_count": len(self.recommendations),
            "modules_executed": self.modules_executed,
            "attack_surface": attack_surface
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "exercise_id": self.exercise_id,
            "target_config": self.target_config.model_dump(),
            "execution_timeline": [step.model_dump() for step in self.execution_timeline],
            "findings": [finding.model_dump() for finding in self.findings],
            "attack_paths": [path.model_dump() for path in self.attack_paths],
            "recommendations": [rec.model_dump() for rec in self.recommendations],
            "risk_score": self.risk_score,
            "status": self.status,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_seconds": self.duration_seconds,
            "modules_executed": self.modules_executed,
            "success_rate": self.success_rate,
            "coverage_percentage": self.coverage_percentage
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ExerciseResult':
        """Create instance from dictionary."""
        # Convert nested objects
        if 'target_config' in data:
            data['target_config'] = TargetConfig(**data['target_config'])
        
        if 'execution_timeline' in data:
            data['execution_timeline'] = [ExecutionStep(**step) for step in data['execution_timeline']]
        
        if 'findings' in data:
            data['findings'] = [SecurityFinding(**finding) for finding in data['findings']]
        
        if 'attack_paths' in data:
            data['attack_paths'] = [AttackPath(**path) for path in data['attack_paths']]
        
        if 'recommendations' in data:
            data['recommendations'] = [Recommendation(**rec) for rec in data['recommendations']]
        
        # Convert datetime strings
        if 'start_time' in data and isinstance(data['start_time'], str):
            data['start_time'] = datetime.fromisoformat(data['start_time'])
        
        if 'end_time' in data and isinstance(data['end_time'], str):
            data['end_time'] = datetime.fromisoformat(data['end_time'])
        
        return cls(**data)
    
    model_config = ConfigDict(use_enum_values=True)
"""
Main orchestration engine for red team automation system.
Integrates all modules and manages complete exercise execution workflow.
"""
import uuid
import asyncio
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field

from src.core.interfaces.orchestration import (
    IOrchestrationEngine, TargetConfig, ExerciseResult, ExerciseStatus
)
from src.core.interfaces.base_module import BaseModule, ModuleResult, ExecutionContext, ModuleStatus
from src.services.orchestration.workflow_manager import WorkflowManager
from src.services.orchestration.module_registry import ModuleRegistry
from src.services.orchestration.data_passing_manager import DataPassingManager
from src.services.security.security_controller import SecurityController

# Import all module services
from src.services.reconnaissance.passive_recon_service import PassiveReconService
from src.services.reconnaissance.active_recon_service import ActiveReconService
from src.services.reconnaissance.osint_service import OSINTService
from src.modules.vulnerability.scanner_factory import ScannerFactory
from src.services.vulnerability.vulnerability_database import VulnerabilityDatabase
from src.services.vulnerability.risk_assessor import RiskAssessor
from src.services.exploitation.attack_selector import AttackModuleSelector
from src.services.exploitation.attack_execution_engine_new import AttackExecutionEngine
from src.services.exploitation.privilege_escalation_service import PrivilegeEscalationService
from src.services.persistence.backdoor_service import BackdoorService
from src.services.persistence.persistence_tester import PersistenceTester
from src.services.exfiltration.sensitive_data_scanner import SensitiveDataScanner
from src.services.exfiltration.exfiltration_simulator import ExfiltrationSimulator


@dataclass
class ModuleIntegrationResult:
    """Result of module integration with data passing."""
    module_name: str
    result: ModuleResult
    passed_data: Dict[str, Any] = field(default_factory=dict)
    received_data: Dict[str, Any] = field(default_factory=dict)


class ReconnaissanceModule(BaseModule):
    """Integrated reconnaissance module combining all recon services."""
    
    def __init__(self, name: str = "reconnaissance"):
        super().__init__(name)
        self.passive_recon = PassiveReconService()
        self.active_recon = ActiveReconService()
        self.osint_service = OSINTService()
        self.logger = logging.getLogger(__name__)
    
    def execute(self, context: ExecutionContext) -> ModuleResult:
        """Execute reconnaissance phase."""
        self.set_status(ModuleStatus.RUNNING)
        start_time = datetime.now()
        
        try:
            target_config = context.target_config
            domain = target_config.get('domain', '')
            ip_ranges = target_config.get('ip_ranges', [])
            
            # Validate targets
            if not self.validate_target(domain):
                raise ValueError(f"Target {domain} not authorized")
            
            results = {}
            
            # Execute passive reconnaissance
            self.logger.info("Starting passive reconnaissance")
            passive_results = self.passive_recon.collect_passive_intelligence(domain)
            results['passive_recon'] = passive_results
            
            # Execute OSINT collection
            self.logger.info("Starting OSINT collection")
            osint_results = self.osint_service.collect_osint_data(domain)
            results['osint'] = osint_results
            
            # Execute active reconnaissance
            self.logger.info("Starting active reconnaissance")
            active_results = self.active_recon.scan_target_network(ip_ranges)
            results['active_recon'] = active_results
            
            # Combine and structure results
            combined_results = {
                'discovered_assets': self._combine_discovered_assets(results),
                'services': active_results.get('services', []),
                'subdomains': passive_results.get('subdomains', []),
                'osint_findings': osint_results.get('findings', []),
                'attack_surface': self._analyze_attack_surface(results)
            }
            
            execution_time = (datetime.now() - start_time).total_seconds()
            self.set_status(ModuleStatus.COMPLETED)
            
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.COMPLETED,
                data=combined_results,
                execution_time=execution_time
            )
            
        except Exception as e:
            self.logger.error(f"Reconnaissance module failed: {str(e)}")
            self.set_status(ModuleStatus.FAILED)
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.FAILED,
                data={},
                errors=[str(e)]
            )
    
    def validate_target(self, target: str) -> bool:
        """Validate target authorization."""
        # Basic validation - should be enhanced with proper authorization checks
        return bool(target and len(target) > 0)
    
    def cleanup(self, context: ExecutionContext) -> None:
        """Clean up reconnaissance artifacts."""
        self.logger.info("Cleaning up reconnaissance artifacts")
        # Cleanup temporary files, clear caches, etc.
    
    def _combine_discovered_assets(self, results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Combine assets discovered from all reconnaissance methods."""
        assets = []
        
        # Add assets from passive recon
        passive_assets = results.get('passive_recon', {}).get('assets', [])
        assets.extend(passive_assets)
        
        # Add assets from active recon
        active_assets = results.get('active_recon', {}).get('hosts', [])
        assets.extend(active_assets)
        
        return assets
    
    def _analyze_attack_surface(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze attack surface from reconnaissance results."""
        return {
            'total_hosts': len(results.get('active_recon', {}).get('hosts', [])),
            'open_ports': len(results.get('active_recon', {}).get('services', [])),
            'subdomains': len(results.get('passive_recon', {}).get('subdomains', [])),
            'potential_vulnerabilities': len(results.get('osint', {}).get('findings', []))
        }


class VulnerabilityModule(BaseModule):
    """Integrated vulnerability scanning module."""
    
    def __init__(self, name: str = "vulnerability"):
        super().__init__(name)
        self.scanner_factory = ScannerFactory()
        self.vuln_database = VulnerabilityDatabase()
        self.risk_assessor = RiskAssessor()
        self.logger = logging.getLogger(__name__)
    
    def execute(self, context: ExecutionContext) -> ModuleResult:
        """Execute vulnerability scanning phase."""
        self.set_status(ModuleStatus.RUNNING)
        start_time = datetime.now()
        
        try:
            # Get reconnaissance results
            recon_data = context.previous_results.get('reconnaissance', {})
            discovered_assets = recon_data.get('discovered_assets', [])
            services = recon_data.get('services', [])
            
            if not discovered_assets and not services:
                raise ValueError("No assets discovered in reconnaissance phase")
            
            results = {}
            
            # Scan for vulnerabilities
            self.logger.info("Starting vulnerability scanning")
            scanner = self.scanner_factory.create_scanner('nuclei')
            scan_results = scanner.scan_targets([asset.get('ip', '') for asset in discovered_assets])
            results['scan_results'] = scan_results
            
            # Assess risks
            self.logger.info("Assessing vulnerability risks")
            risk_assessment = self.risk_assessor.assess_vulnerabilities(scan_results.get('vulnerabilities', []))
            results['risk_assessment'] = risk_assessment
            
            # Prioritize vulnerabilities
            prioritized_vulns = self._prioritize_vulnerabilities(scan_results, risk_assessment)
            
            combined_results = {
                'vulnerabilities_found': len(scan_results.get('vulnerabilities', [])),
                'high_risk_count': len([v for v in prioritized_vulns if v.get('risk_level') == 'high']),
                'vulnerabilities': prioritized_vulns,
                'risk_score': risk_assessment.get('overall_risk_score', 0.0),
                'exploitable_vulns': [v for v in prioritized_vulns if v.get('exploitable', False)]
            }
            
            execution_time = (datetime.now() - start_time).total_seconds()
            self.set_status(ModuleStatus.COMPLETED)
            
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.COMPLETED,
                data=combined_results,
                execution_time=execution_time
            )
            
        except Exception as e:
            self.logger.error(f"Vulnerability module failed: {str(e)}")
            self.set_status(ModuleStatus.FAILED)
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.FAILED,
                data={},
                errors=[str(e)]
            )
    
    def validate_target(self, target: str) -> bool:
        """Validate target authorization."""
        return bool(target and len(target) > 0)
    
    def cleanup(self, context: ExecutionContext) -> None:
        """Clean up vulnerability scanning artifacts."""
        self.logger.info("Cleaning up vulnerability scanning artifacts")
    
    def _prioritize_vulnerabilities(self, scan_results: Dict[str, Any], risk_assessment: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Prioritize vulnerabilities based on risk assessment."""
        vulnerabilities = scan_results.get('vulnerabilities', [])
        
        # Add risk scoring and prioritization
        for vuln in vulnerabilities:
            vuln['risk_level'] = self._calculate_risk_level(vuln)
            vuln['exploitable'] = self._is_exploitable(vuln)
        
        # Sort by risk level and CVSS score
        return sorted(vulnerabilities, key=lambda v: (v.get('cvss_score', 0), v.get('risk_level', '')), reverse=True)
    
    def _calculate_risk_level(self, vulnerability: Dict[str, Any]) -> str:
        """Calculate risk level for vulnerability."""
        cvss_score = vulnerability.get('cvss_score', 0.0)
        if cvss_score >= 9.0:
            return 'critical'
        elif cvss_score >= 7.0:
            return 'high'
        elif cvss_score >= 4.0:
            return 'medium'
        else:
            return 'low'
    
    def _is_exploitable(self, vulnerability: Dict[str, Any]) -> bool:
        """Determine if vulnerability is exploitable."""
        # Simple heuristic - can be enhanced with more sophisticated logic
        return vulnerability.get('cvss_score', 0.0) >= 7.0


class ExploitationModule(BaseModule):
    """Integrated exploitation module."""
    
    def __init__(self, name: str = "exploitation"):
        super().__init__(name)
        self.attack_selector = AttackModuleSelector()
        self.attack_engine = AttackExecutionEngine()
        self.privilege_escalation = PrivilegeEscalationService()
        self.logger = logging.getLogger(__name__)
    
    def execute(self, context: ExecutionContext) -> ModuleResult:
        """Execute exploitation phase."""
        self.set_status(ModuleStatus.RUNNING)
        start_time = datetime.now()
        
        try:
            # Get vulnerability results
            vuln_data = context.previous_results.get('vulnerability', {})
            exploitable_vulns = vuln_data.get('exploitable_vulns', [])
            
            if not exploitable_vulns:
                self.logger.info("No exploitable vulnerabilities found, skipping exploitation")
                return ModuleResult(
                    module_name=self.name,
                    status=ModuleStatus.COMPLETED,
                    data={'access_gained': False, 'message': 'No exploitable vulnerabilities found'}
                )
            
            results = {}
            access_gained = False
            
            # Select and execute attacks
            self.logger.info(f"Attempting exploitation of {len(exploitable_vulns)} vulnerabilities")
            for vuln in exploitable_vulns[:5]:  # Limit to top 5 vulnerabilities
                attack_modules = self.attack_selector.select_attack_modules(vuln)
                
                for attack_module in attack_modules:
                    try:
                        attack_result = self.attack_engine.execute_attack(attack_module, vuln)
                        if attack_result.get('success', False):
                            access_gained = True
                            results[f"attack_{vuln.get('id', 'unknown')}"] = attack_result
                            break  # Stop after first successful attack
                    except Exception as e:
                        self.logger.warning(f"Attack failed: {str(e)}")
                        continue
                
                if access_gained:
                    break  # Stop after gaining access
            
            # Attempt privilege escalation if access gained
            if access_gained:
                self.logger.info("Attempting privilege escalation")
                try:
                    priv_esc_result = self.privilege_escalation.escalate_privileges({})
                    results['privilege_escalation'] = priv_esc_result
                except Exception as e:
                    self.logger.warning(f"Privilege escalation failed: {str(e)}")
            
            combined_results = {
                'access_gained': access_gained,
                'successful_attacks': len([r for r in results.values() if r.get('success', False)]),
                'attack_results': results,
                'compromised_systems': self._extract_compromised_systems(results)
            }
            
            execution_time = (datetime.now() - start_time).total_seconds()
            self.set_status(ModuleStatus.COMPLETED)
            
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.COMPLETED,
                data=combined_results,
                execution_time=execution_time
            )
            
        except Exception as e:
            self.logger.error(f"Exploitation module failed: {str(e)}")
            self.set_status(ModuleStatus.FAILED)
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.FAILED,
                data={},
                errors=[str(e)]
            )
    
    def validate_target(self, target: str) -> bool:
        """Validate target authorization."""
        return bool(target and len(target) > 0)
    
    def cleanup(self, context: ExecutionContext) -> None:
        """Clean up exploitation artifacts."""
        self.logger.info("Cleaning up exploitation artifacts")
    
    def _extract_compromised_systems(self, results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract list of compromised systems from attack results."""
        compromised = []
        for result in results.values():
            if result.get('success', False) and 'target' in result:
                compromised.append({
                    'target': result['target'],
                    'access_level': result.get('access_level', 'user'),
                    'method': result.get('method', 'unknown')
                })
        return compromised


class PersistenceModule(BaseModule):
    """Integrated persistence module."""
    
    def __init__(self, name: str = "persistence"):
        super().__init__(name)
        self.backdoor_service = BackdoorService()
        self.persistence_tester = PersistenceTester()
        self.logger = logging.getLogger(__name__)
    
    def execute(self, context: ExecutionContext) -> ModuleResult:
        """Execute persistence phase."""
        self.set_status(ModuleStatus.RUNNING)
        start_time = datetime.now()
        
        try:
            # Get exploitation results
            exploit_data = context.previous_results.get('exploitation', {})
            access_gained = exploit_data.get('access_gained', False)
            compromised_systems = exploit_data.get('compromised_systems', [])
            
            if not access_gained or not compromised_systems:
                self.logger.info("No access gained, skipping persistence")
                return ModuleResult(
                    module_name=self.name,
                    status=ModuleStatus.COMPLETED,
                    data={'persistence_established': False, 'message': 'No access to establish persistence'}
                )
            
            results = {}
            persistence_established = False
            
            # Establish persistence on compromised systems
            self.logger.info(f"Establishing persistence on {len(compromised_systems)} systems")
            for system in compromised_systems:
                try:
                    backdoor_result = self.backdoor_service.create_backdoor(system)
                    if backdoor_result.get('success', False):
                        persistence_established = True
                        results[f"backdoor_{system.get('target', 'unknown')}"] = backdoor_result
                        
                        # Test persistence
                        test_result = self.persistence_tester.test_backdoor_stability(backdoor_result)
                        results[f"test_{system.get('target', 'unknown')}"] = test_result
                        
                except Exception as e:
                    self.logger.warning(f"Persistence failed for {system.get('target')}: {str(e)}")
                    continue
            
            combined_results = {
                'persistence_established': persistence_established,
                'backdoors_created': len([r for r in results.values() if 'backdoor_' in str(r) and r.get('success', False)]),
                'persistence_results': results,
                'persistent_access_points': self._extract_access_points(results)
            }
            
            execution_time = (datetime.now() - start_time).total_seconds()
            self.set_status(ModuleStatus.COMPLETED)
            
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.COMPLETED,
                data=combined_results,
                execution_time=execution_time
            )
            
        except Exception as e:
            self.logger.error(f"Persistence module failed: {str(e)}")
            self.set_status(ModuleStatus.FAILED)
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.FAILED,
                data={},
                errors=[str(e)]
            )
    
    def validate_target(self, target: str) -> bool:
        """Validate target authorization."""
        return bool(target and len(target) > 0)
    
    def cleanup(self, context: ExecutionContext) -> None:
        """Clean up persistence artifacts."""
        self.logger.info("Cleaning up persistence artifacts and backdoors")
        # Remove backdoors, clean registry entries, etc.
    
    def _extract_access_points(self, results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract persistent access points from results."""
        access_points = []
        for key, result in results.items():
            if 'backdoor_' in key and result.get('success', False):
                access_points.append({
                    'target': result.get('target', 'unknown'),
                    'method': result.get('method', 'unknown'),
                    'port': result.get('port', 0),
                    'stability': result.get('stability', 'unknown')
                })
        return access_points


class ExfiltrationModule(BaseModule):
    """Integrated data exfiltration simulation module."""
    
    def __init__(self, name: str = "exfiltration"):
        super().__init__(name)
        self.data_scanner = SensitiveDataScanner()
        self.exfiltration_simulator = ExfiltrationSimulator()
        self.logger = logging.getLogger(__name__)
    
    def execute(self, context: ExecutionContext) -> ModuleResult:
        """Execute data exfiltration simulation phase."""
        self.set_status(ModuleStatus.RUNNING)
        start_time = datetime.now()
        
        try:
            # Get persistence results
            persistence_data = context.previous_results.get('persistence', {})
            persistence_established = persistence_data.get('persistence_established', False)
            access_points = persistence_data.get('persistent_access_points', [])
            
            if not persistence_established or not access_points:
                self.logger.info("No persistent access, skipping exfiltration")
                return ModuleResult(
                    module_name=self.name,
                    status=ModuleStatus.COMPLETED,
                    data={'data_exfiltrated': False, 'message': 'No persistent access for exfiltration'}
                )
            
            results = {}
            data_found = False
            
            # Scan for sensitive data
            self.logger.info("Scanning for sensitive data")
            for access_point in access_points:
                try:
                    scan_result = self.data_scanner.scan_for_sensitive_data(access_point.get('target', ''))
                    if scan_result.get('sensitive_files_found', 0) > 0:
                        data_found = True
                        results[f"scan_{access_point.get('target', 'unknown')}"] = scan_result
                        
                        # Simulate exfiltration
                        exfil_result = self.exfiltration_simulator.simulate_data_exfiltration(scan_result)
                        results[f"exfil_{access_point.get('target', 'unknown')}"] = exfil_result
                        
                except Exception as e:
                    self.logger.warning(f"Exfiltration failed for {access_point.get('target')}: {str(e)}")
                    continue
            
            combined_results = {
                'data_exfiltrated': data_found,
                'sensitive_files_found': sum([r.get('sensitive_files_found', 0) for r in results.values() if 'scan_' in str(r)]),
                'exfiltration_results': results,
                'data_types_found': self._extract_data_types(results)
            }
            
            execution_time = (datetime.now() - start_time).total_seconds()
            self.set_status(ModuleStatus.COMPLETED)
            
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.COMPLETED,
                data=combined_results,
                execution_time=execution_time
            )
            
        except Exception as e:
            self.logger.error(f"Exfiltration module failed: {str(e)}")
            self.set_status(ModuleStatus.FAILED)
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.FAILED,
                data={},
                errors=[str(e)]
            )
    
    def validate_target(self, target: str) -> bool:
        """Validate target authorization."""
        return bool(target and len(target) > 0)
    
    def cleanup(self, context: ExecutionContext) -> None:
        """Clean up exfiltration artifacts."""
        self.logger.info("Cleaning up exfiltration artifacts")
    
    def _extract_data_types(self, results: Dict[str, Any]) -> List[str]:
        """Extract types of sensitive data found."""
        data_types = set()
        for key, result in results.items():
            if 'scan_' in key:
                data_types.update(result.get('data_types', []))
        return list(data_types)


class OrchestrationEngine(IOrchestrationEngine):
    """
    Main orchestration engine that integrates all modules and manages
    complete red team exercise execution workflow.
    """
    
    def __init__(self):
        self.workflow_manager = WorkflowManager()
        self.module_registry = ModuleRegistry()
        self.data_passing_manager = DataPassingManager()
        self.security_controller = SecurityController()
        self.logger = logging.getLogger(__name__)
        self.exercises: Dict[str, ExerciseResult] = {}
        
        # Initialize and register all modules
        self._initialize_modules()
        
        # Setup integrated workflow execution
        self._setup_integrated_execution()
    
    def _initialize_modules(self) -> None:
        """Initialize and register all integrated modules."""
        self.logger.info("Initializing orchestration engine modules")
        
        # Register integrated modules
        modules = [
            ReconnaissanceModule(),
            VulnerabilityModule(),
            ExploitationModule(),
            PersistenceModule(),
            ExfiltrationModule()
        ]
        
        for module in modules:
            self.module_registry.register_module(
                name=module.name,
                module_class=type(module)
            )
            self.workflow_manager.register_module(module.name, module)
            self.logger.info(f"Registered module: {module.name}")
    
    def execute_red_team_exercise(self, target_config: TargetConfig) -> ExerciseResult:
        """
        Execute complete red team exercise workflow with all integrated modules.
        
        Args:
            target_config: Target configuration and authorization
            
        Returns:
            ExerciseResult: Complete exercise results
        """
        exercise_id = str(uuid.uuid4())
        start_time = datetime.now()
        
        self.logger.info(f"Starting red team exercise {exercise_id} for target {target_config.name}")
        
        try:
            # Validate authorization
            if not self.validate_authorization(target_config.domain):
                raise ValueError(f"Target {target_config.domain} not authorized for testing")
            
            # Clear any previous exercise data
            self.data_passing_manager.clear_exercise_data(exercise_id)
            
            # Create and execute integrated workflow
            workflow_id = self.workflow_manager.create_workflow(target_config)
            module_results = self._execute_integrated_workflow(workflow_id, exercise_id)
            
            # Process results and create exercise result
            exercise_result = self._create_exercise_result(
                exercise_id, target_config, module_results, start_time
            )
            
            # Store exercise result
            self.exercises[exercise_id] = exercise_result
            
            # Clean up exercise data
            self.data_passing_manager.clear_exercise_data(exercise_id)
            
            self.logger.info(f"Completed red team exercise {exercise_id}")
            return exercise_result
            
        except Exception as e:
            self.logger.error(f"Red team exercise {exercise_id} failed: {str(e)}")
            
            # Clean up on failure
            self.data_passing_manager.clear_exercise_data(exercise_id)
            
            # Create failed exercise result
            exercise_result = ExerciseResult(
                exercise_id=exercise_id,
                target_config=target_config,
                execution_timeline=[],
                findings=[],
                attack_paths=[],
                recommendations=[],
                risk_score=0.0,
                status=ExerciseStatus.FAILED,
                start_time=start_time,
                end_time=datetime.now()
            )
            
            self.exercises[exercise_id] = exercise_result
            raise
    
    def validate_authorization(self, target: str) -> bool:
        """
        Validate testing authorization for target.
        
        Args:
            target: Target to validate authorization for
            
        Returns:
            bool: True if authorized
        """
        return self.security_controller.validate_target_authorization(target, "")
    
    def register_module(self, module_name: str, module_class: type) -> None:
        """
        Register a module with the orchestration engine.
        
        Args:
            module_name: Name of the module
            module_class: Module class implementing BaseModule
        """
        self.module_registry.register_module(module_name, module_class)
        if hasattr(module_class, '__call__'):
            instance = module_class(module_name)
            self.workflow_manager.register_module(module_name, instance)
    
    def get_exercise_status(self, exercise_id: str) -> ExerciseStatus:
        """
        Get current status of exercise.
        
        Args:
            exercise_id: Exercise identifier
            
        Returns:
            ExerciseStatus: Current exercise status
        """
        if exercise_id in self.exercises:
            return self.exercises[exercise_id].status
        return ExerciseStatus.PENDING
    
    def get_exercise_result(self, exercise_id: str) -> Optional[ExerciseResult]:
        """Get exercise result by ID."""
        return self.exercises.get(exercise_id)
    
    def _setup_integrated_execution(self) -> None:
        """Setup integrated execution with data passing between modules."""
        self.logger.info("Setting up integrated module execution")
        
        # Configure workflow manager to use data passing manager
        self.workflow_manager.set_data_passing_manager(self.data_passing_manager)
    
    def _execute_integrated_workflow(self, workflow_id: str, exercise_id: str) -> List[ModuleResult]:
        """
        Execute workflow with integrated data passing between modules.
        
        Args:
            workflow_id: Workflow identifier
            exercise_id: Exercise identifier
            
        Returns:
            List[ModuleResult]: Results from each executed module
        """
        workflow = self.workflow_manager.get_workflow(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        workflow.status = ExerciseStatus.RUNNING
        workflow.started_at = datetime.now()
        
        self.logger.info(f"Starting integrated workflow execution: {workflow_id}")
        
        try:
            results = []
            execution_order = ['reconnaissance', 'vulnerability', 'exploitation', 'persistence', 'exfiltration']
            
            for i, module_name in enumerate(execution_order):
                if module_name not in self.workflow_manager.registered_modules:
                    self.logger.warning(f"Module {module_name} not registered, skipping")
                    continue
                
                self.logger.info(f"Executing integrated module: {module_name} ({i+1}/{len(execution_order)})")
                
                # Create execution context with transformed data from previous modules
                context = self._create_enhanced_execution_context(
                    exercise_id, workflow.target_config.__dict__, module_name, results
                )
                
                # Execute module with enhanced error handling
                try:
                    module = self.workflow_manager.registered_modules[module_name]
                    result = module.execute(context)
                    
                    # Apply security filters to result data
                    security_level = self.data_passing_manager._determine_security_level(result.data)
                    filtered_data = self.data_passing_manager.apply_security_filters(
                        result.data, security_level
                    )
                    result.data = filtered_data
                    
                    # Store result for inter-module communication
                    self.data_passing_manager.store_module_result(module_name, result)
                    
                    results.append(result)
                    
                    self.logger.info(f"Module {module_name} completed with status: {result.status.value}")
                    
                except Exception as module_error:
                    self.logger.error(f"Module {module_name} execution failed: {str(module_error)}")
                    
                    # Create failed result
                    failed_result = ModuleResult(
                        module_name=module_name,
                        status=ModuleStatus.FAILED,
                        data={},
                        errors=[str(module_error)],
                        execution_time=0.0
                    )
                    results.append(failed_result)
                    
                    # Check if this is a critical failure
                    if self._is_critical_failure(module_name, failed_result):
                        self.logger.error(f"Critical failure in module {module_name}, stopping workflow")
                        workflow.status = ExerciseStatus.FAILED
                        break
                    else:
                        self.logger.warning(f"Non-critical failure in module {module_name}, continuing")
                        continue
                
                # Check if conditions are met to continue to next module
                if not self._should_continue_to_next_module(module_name, result):
                    self.logger.info(f"Conditions not met to continue after {module_name}")
                    break
                
                # Log data passing summary after each module
                self._log_data_passing_status(module_name, result)
            
            # Mark workflow as completed if not failed
            if workflow.status == ExerciseStatus.RUNNING:
                workflow.status = ExerciseStatus.COMPLETED
                workflow.completed_at = datetime.now()
                self.logger.info(f"Integrated workflow {workflow_id} completed successfully")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Integrated workflow execution failed: {str(e)}")
            workflow.status = ExerciseStatus.FAILED
            workflow.completed_at = datetime.now()
            raise
    
    def _is_critical_failure(self, module_name: str, result: ModuleResult) -> bool:
        """Determine if module failure is critical and should stop workflow."""
        # Reconnaissance and vulnerability scanning failures are critical
        critical_modules = ['reconnaissance', 'vulnerability']
        return module_name in critical_modules
    
    def _should_continue_to_next_module(self, module_name: str, result: ModuleResult) -> bool:
        """Determine if workflow should continue to next module based on results."""
        # Check module-specific continuation conditions
        if module_name == 'reconnaissance':
            return result.data.get('discovered_assets', []) or result.data.get('services', [])
        
        elif module_name == 'vulnerability':
            return result.data.get('exploitable_vulns', [])
        
        elif module_name == 'exploitation':
            return result.data.get('access_gained', False)
        
        elif module_name == 'persistence':
            return result.data.get('persistence_established', False)
        
        # Default: continue if module completed successfully
        return result.status == ModuleStatus.COMPLETED
    
    def _create_exercise_result(self, exercise_id: str, target_config: TargetConfig, 
                               module_results: List[ModuleResult], start_time: datetime) -> ExerciseResult:
        """Create comprehensive exercise result from module results."""
        end_time = datetime.now()
        
        # Extract findings from all modules
        findings = []
        attack_paths = []
        recommendations = []
        
        # Process reconnaissance results
        recon_result = next((r for r in module_results if 'reconnaissance' in r.module_name), None)
        if recon_result:
            findings.extend(self._extract_recon_findings(recon_result))
        
        # Process vulnerability results
        vuln_result = next((r for r in module_results if 'vulnerability' in r.module_name), None)
        if vuln_result:
            findings.extend(self._extract_vuln_findings(vuln_result))
            recommendations.extend(self._extract_vuln_recommendations(vuln_result))
        
        # Process exploitation results
        exploit_result = next((r for r in module_results if 'exploitation' in r.module_name), None)
        if exploit_result:
            findings.extend(self._extract_exploit_findings(exploit_result))
            attack_paths.extend(self._extract_attack_paths(exploit_result))
        
        # Process persistence results
        persist_result = next((r for r in module_results if 'persistence' in r.module_name), None)
        if persist_result:
            findings.extend(self._extract_persistence_findings(persist_result))
        
        # Process exfiltration results
        exfil_result = next((r for r in module_results if 'exfiltration' in r.module_name), None)
        if exfil_result:
            findings.extend(self._extract_exfiltration_findings(exfil_result))
        
        # Calculate overall risk score
        risk_score = self._calculate_overall_risk_score(findings)
        
        # Determine exercise status
        status = ExerciseStatus.COMPLETED
        if any(r.status == ModuleStatus.FAILED for r in module_results):
            if all(r.status == ModuleStatus.FAILED for r in module_results):
                status = ExerciseStatus.FAILED
            else:
                status = ExerciseStatus.COMPLETED  # Partial success
        
        # Create execution timeline
        execution_timeline = []
        for i, result in enumerate(module_results):
            execution_timeline.append({
                'step': i + 1,
                'module': result.module_name,
                'status': result.status.value,
                'duration': result.execution_time,
                'timestamp': start_time.isoformat()
            })
        
        return ExerciseResult(
            exercise_id=exercise_id,
            target_config=target_config,
            execution_timeline=execution_timeline,
            findings=findings,
            attack_paths=attack_paths,
            recommendations=recommendations,
            risk_score=risk_score,
            status=status,
            start_time=start_time,
            end_time=end_time
        )
    
    def _extract_recon_findings(self, result: ModuleResult) -> List[Dict[str, Any]]:
        """Extract security findings from reconnaissance results."""
        findings = []
        data = result.data
        
        # Check for exposed services
        services = data.get('services', [])
        for service in services:
            if service.get('version'):
                findings.append({
                    'id': f"recon_service_{service.get('port', 'unknown')}",
                    'title': f"Exposed Service: {service.get('service', 'Unknown')}",
                    'description': f"Service {service.get('service')} version {service.get('version')} exposed on port {service.get('port')}",
                    'severity': 'info',
                    'category': 'reconnaissance'
                })
        
        # Check for subdomain discoveries
        subdomains = data.get('subdomains', [])
        if len(subdomains) > 10:  # Many subdomains might indicate large attack surface
            findings.append({
                'id': 'recon_large_attack_surface',
                'title': 'Large Attack Surface Detected',
                'description': f'Discovered {len(subdomains)} subdomains, indicating a large attack surface',
                'severity': 'medium',
                'category': 'reconnaissance'
            })
        
        return findings
    
    def _extract_vuln_findings(self, result: ModuleResult) -> List[Dict[str, Any]]:
        """Extract security findings from vulnerability scan results."""
        findings = []
        vulnerabilities = result.data.get('vulnerabilities', [])
        
        for vuln in vulnerabilities:
            findings.append({
                'id': vuln.get('id', f"vuln_{len(findings)}"),
                'title': vuln.get('name', 'Unknown Vulnerability'),
                'description': vuln.get('description', 'No description available'),
                'severity': vuln.get('risk_level', 'unknown'),
                'cvss_score': vuln.get('cvss_score', 0.0),
                'category': 'vulnerability'
            })
        
        return findings
    
    def _extract_vuln_recommendations(self, result: ModuleResult) -> List[Dict[str, Any]]:
        """Extract recommendations from vulnerability scan results."""
        recommendations = []
        vulnerabilities = result.data.get('vulnerabilities', [])
        
        for vuln in vulnerabilities:
            if vuln.get('risk_level') in ['high', 'critical']:
                recommendations.append({
                    'id': f"rec_{vuln.get('id', len(recommendations))}",
                    'title': f"Fix {vuln.get('name', 'Vulnerability')}",
                    'description': f"Remediate vulnerability: {vuln.get('name')}",
                    'priority': vuln.get('risk_level', 'medium'),
                    'category': 'vulnerability_remediation'
                })
        
        return recommendations
    
    def _extract_exploit_findings(self, result: ModuleResult) -> List[Dict[str, Any]]:
        """Extract findings from exploitation results."""
        findings = []
        
        if result.data.get('access_gained', False):
            findings.append({
                'id': 'exploit_access_gained',
                'title': 'Unauthorized Access Achieved',
                'description': 'Successfully gained unauthorized access to target systems',
                'severity': 'critical',
                'category': 'exploitation'
            })
        
        compromised_systems = result.data.get('compromised_systems', [])
        for system in compromised_systems:
            findings.append({
                'id': f"exploit_compromised_{system.get('target', 'unknown')}",
                'title': f"System Compromised: {system.get('target')}",
                'description': f"System {system.get('target')} compromised via {system.get('method')}",
                'severity': 'high',
                'category': 'exploitation'
            })
        
        return findings
    
    def _extract_attack_paths(self, result: ModuleResult) -> List[Dict[str, Any]]:
        """Extract attack paths from exploitation results."""
        attack_paths = []
        
        attack_results = result.data.get('attack_results', {})
        for attack_id, attack_data in attack_results.items():
            if attack_data.get('success', False):
                attack_paths.append({
                    'id': attack_id,
                    'method': attack_data.get('method', 'unknown'),
                    'target': attack_data.get('target', 'unknown'),
                    'steps': attack_data.get('steps', []),
                    'success': True
                })
        
        return attack_paths
    
    def _extract_persistence_findings(self, result: ModuleResult) -> List[Dict[str, Any]]:
        """Extract findings from persistence results."""
        findings = []
        
        if result.data.get('persistence_established', False):
            findings.append({
                'id': 'persistence_established',
                'title': 'Persistent Access Established',
                'description': 'Successfully established persistent access mechanisms',
                'severity': 'high',
                'category': 'persistence'
            })
        
        return findings
    
    def _extract_exfiltration_findings(self, result: ModuleResult) -> List[Dict[str, Any]]:
        """Extract findings from data exfiltration results."""
        findings = []
        
        if result.data.get('data_exfiltrated', False):
            findings.append({
                'id': 'data_exfiltration_possible',
                'title': 'Data Exfiltration Possible',
                'description': 'Sensitive data could be exfiltrated from compromised systems',
                'severity': 'critical',
                'category': 'exfiltration'
            })
        
        sensitive_files = result.data.get('sensitive_files_found', 0)
        if sensitive_files > 0:
            findings.append({
                'id': 'sensitive_data_exposed',
                'title': 'Sensitive Data Exposed',
                'description': f'Found {sensitive_files} files containing sensitive data',
                'severity': 'high',
                'category': 'data_protection'
            })
        
        return findings
    
    def _calculate_overall_risk_score(self, findings: List[Dict[str, Any]]) -> float:
        """Calculate overall risk score based on findings."""
        if not findings:
            return 0.0
        
        severity_weights = {
            'critical': 10.0,
            'high': 7.5,
            'medium': 5.0,
            'low': 2.5,
            'info': 1.0
        }
        
        total_score = 0.0
        for finding in findings:
            severity = finding.get('severity', 'info')
            weight = severity_weights.get(severity, 1.0)
            cvss_score = finding.get('cvss_score', 0.0)
            
            # Use CVSS score if available, otherwise use severity weight
            score = cvss_score if cvss_score > 0 else weight
            total_score += score
        
        # Normalize to 0-10 scale
        max_possible_score = len(findings) * 10.0
        normalized_score = min(10.0, (total_score / max_possible_score) * 10.0) if max_possible_score > 0 else 0.0
        
        return round(normalized_score, 2)
    
    def get_data_passing_summary(self) -> Dict[str, Any]:
        """Get summary of data passing between modules."""
        return self.data_passing_manager.get_data_summary()
    
    def list_exercises(self) -> List[str]:
        """Get list of all exercise IDs."""
        return list(self.exercises.keys())
    
    def _create_enhanced_execution_context(
        self, 
        exercise_id: str, 
        target_config: Dict[str, Any], 
        current_module: str,
        previous_results: List[ModuleResult]
    ) -> ExecutionContext:
        """Create enhanced execution context with transformed data."""
        # Get relevant data flows for current module
        relevant_flows = [
            flow for flow in self.data_passing_manager.data_flows 
            if flow.to_module == current_module
        ]
        
        # Transform and prepare data from previous modules
        transformed_data = {}
        for flow in relevant_flows:
            source_module = flow.from_module
            source_result = next(
                (r for r in previous_results if r.module_name == source_module), 
                None
            )
            
            if source_result and source_result.status == ModuleStatus.COMPLETED:
                # Apply data transformations
                transformed_module_data = self.data_passing_manager.transform_data(
                    source_result.data, flow.transformations
                )
                
                # Apply data mappings
                mapped_data = {}
                for source_key, target_key in flow.data_mappings.items():
                    if source_key in transformed_module_data:
                        mapped_data[target_key] = transformed_module_data[source_key]
                
                transformed_data[source_module] = mapped_data
        
        # Create context with transformed data
        return ExecutionContext(
            exercise_id=exercise_id,
            target_config=target_config,
            previous_results=transformed_data,
            security_constraints={},
            timestamp=datetime.now()
        )
    
    def _log_data_passing_status(self, module_name: str, result: ModuleResult) -> None:
        """Log data passing status after module execution."""
        data_summary = {
            'module': module_name,
            'status': result.status.value,
            'data_keys': list(result.data.keys()) if result.data else [],
            'execution_time': result.execution_time,
            'data_size': len(str(result.data)) if result.data else 0
        }
        
        self.logger.info(f"Data passing status: {data_summary}")
    
    def get_workflow_metrics(self, exercise_id: str) -> Dict[str, Any]:
        """Get workflow execution metrics."""
        if exercise_id not in self.exercises:
            return {}
        
        exercise = self.exercises[exercise_id]
        
        return {
            'exercise_id': exercise_id,
            'status': exercise.status.value,
            'total_execution_time': (exercise.end_time - exercise.start_time).total_seconds(),
            'modules_executed': len(exercise.execution_timeline),
            'findings_count': len(exercise.findings),
            'attack_paths_count': len(exercise.attack_paths),
            'recommendations_count': len(exercise.recommendations),
            'risk_score': exercise.risk_score,
            'data_passing_summary': self.data_passing_manager.get_data_summary()
        }
    
    def validate_module_integration(self) -> Dict[str, Any]:
        """Validate that all modules are properly integrated."""
        validation_results = {
            'modules_registered': len(self.module_registry._modules),
            'workflow_modules': len(self.workflow_manager.registered_modules),
            'data_flows_configured': len(self.data_passing_manager.data_flows),
            'security_filters_active': len(self.data_passing_manager.security_filters),
            'integration_status': 'healthy'
        }
        
        # Check module registration consistency
        registry_modules = set(self.module_registry._modules.keys())
        workflow_modules = set(self.workflow_manager.registered_modules.keys())
        
        if registry_modules != workflow_modules:
            validation_results['integration_status'] = 'inconsistent'
            validation_results['missing_from_workflow'] = list(registry_modules - workflow_modules)
            validation_results['missing_from_registry'] = list(workflow_modules - registry_modules)
        
        # Check data flow coverage
        expected_flows = ['reconnaissance->vulnerability', 'vulnerability->exploitation', 
                         'exploitation->persistence', 'persistence->exfiltration']
        configured_flows = [f"{flow.from_module}->{flow.to_module}" for flow in self.data_passing_manager.data_flows]
        
        missing_flows = [flow for flow in expected_flows if flow not in configured_flows]
        if missing_flows:
            validation_results['integration_status'] = 'incomplete'
            validation_results['missing_data_flows'] = missing_flows
        
        return validation_results
    
    def _create_exercise_result(
        self,
        exercise_id: str,
        target_config: TargetConfig,
        module_results: List[ModuleResult],
        start_time: datetime
    ) -> ExerciseResult:
        """Create comprehensive exercise result from module results."""
        
        # Build execution timeline
        timeline = []
        for result in module_results:
            timeline.append({
                'module': result.module_name,
                'status': result.status.value,
                'execution_time': result.execution_time,
                'timestamp': datetime.now().isoformat()
            })
        
        # Extract findings from all modules
        findings = []
        attack_paths = []
        overall_risk_score = 0.0
        
        for result in module_results:
            if result.module_name == 'vulnerability':
                # Extract vulnerability findings
                vulns = result.data.get('vulnerabilities', [])
                for vuln in vulns:
                    findings.append({
                        'id': vuln.get('id', ''),
                        'title': vuln.get('name', ''),
                        'severity': vuln.get('risk_level', 'low'),
                        'cvss_score': vuln.get('cvss_score', 0.0),
                        'description': vuln.get('description', ''),
                        'affected_asset': vuln.get('target', ''),
                        'remediation': vuln.get('remediation', '')
                    })
                
                overall_risk_score = max(overall_risk_score, result.data.get('risk_score', 0.0))
            
            elif result.module_name == 'exploitation':
                # Build attack paths
                if result.data.get('access_gained', False):
                    attack_paths.append({
                        'path_id': f"path_{len(attack_paths) + 1}",
                        'steps': self._build_attack_path_steps(module_results),
                        'success': True,
                        'impact': 'High' if result.data.get('successful_attacks', 0) > 0 else 'Medium'
                    })
        
        # Generate recommendations
        recommendations = self._generate_recommendations(findings, module_results)
        
        return ExerciseResult(
            exercise_id=exercise_id,
            target_config=target_config,
            execution_timeline=timeline,
            findings=findings,
            attack_paths=attack_paths,
            recommendations=recommendations,
            risk_score=overall_risk_score,
            status=ExerciseStatus.COMPLETED,
            start_time=start_time,
            end_time=datetime.now()
        )
    
    def _build_attack_path_steps(self, module_results: List[ModuleResult]) -> List[Dict[str, Any]]:
        """Build attack path steps from module results."""
        steps = []
        
        for result in module_results:
            if result.status == ModuleStatus.COMPLETED:
                steps.append({
                    'step': len(steps) + 1,
                    'phase': result.module_name,
                    'description': f"{result.module_name.title()} phase completed successfully",
                    'success': True,
                    'data': result.data
                })
        
        return steps
    
    def _generate_recommendations(
        self,
        findings: List[Dict[str, Any]],
        module_results: List[ModuleResult]
    ) -> List[Dict[str, Any]]:
        """Generate remediation recommendations based on findings."""
        recommendations = []
        
        # High-level recommendations based on findings
        high_severity_count = len([f for f in findings if f.get('severity') in ['high', 'critical']])
        
        if high_severity_count > 0:
            recommendations.append({
                'priority': 'High',
                'category': 'Vulnerability Management',
                'title': 'Address Critical and High Severity Vulnerabilities',
                'description': f'Found {high_severity_count} high/critical severity vulnerabilities that require immediate attention.',
                'action_items': [
                    'Patch all critical and high severity vulnerabilities',
                    'Implement vulnerability scanning process',
                    'Establish patch management procedures'
                ]
            })
        
        # Check if exploitation was successful
        exploit_result = next((r for r in module_results if r.module_name == 'exploitation'), None)
        if exploit_result and exploit_result.data.get('access_gained', False):
            recommendations.append({
                'priority': 'High',
                'category': 'Access Control',
                'title': 'Strengthen Access Controls',
                'description': 'Unauthorized access was gained during testing, indicating weak access controls.',
                'action_items': [
                    'Implement multi-factor authentication',
                    'Review and strengthen password policies',
                    'Implement network segmentation',
                    'Deploy endpoint detection and response (EDR) solutions'
                ]
            })
        
        # Check if persistence was established
        persist_result = next((r for r in module_results if r.module_name == 'persistence'), None)
        if persist_result and persist_result.data.get('persistence_established', False):
            recommendations.append({
                'priority': 'Medium',
                'category': 'Monitoring',
                'title': 'Enhance Security Monitoring',
                'description': 'Persistent access was established without detection.',
                'action_items': [
                    'Implement security information and event management (SIEM)',
                    'Deploy file integrity monitoring',
                    'Establish baseline system configurations',
                    'Implement regular security audits'
                ]
            })
        
        return recommendations
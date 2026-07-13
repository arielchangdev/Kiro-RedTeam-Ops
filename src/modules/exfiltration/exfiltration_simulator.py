"""
Exfiltration Simulator Module

This module provides the interface for the exfiltration simulator within
the red team automation framework. It implements the BaseModule interface
and integrates with the ExfiltrationSimulator service.

Requirements addressed:
- 5.2: Simulate data exfiltration without actually transmitting real data
- 5.4: Record detection mechanisms and response times if exfiltration is detected
"""

import time
from typing import Dict, Any, List
from datetime import datetime

from src.core.interfaces.base_module import BaseModule, ExecutionContext, ModuleResult, ModuleStatus
from src.core.interfaces.data_models import SecurityFinding, Severity, FindingType
from src.services.exfiltration.exfiltration_simulator import (
    ExfiltrationSimulator, ExfiltrationMethod, DetectionStatus
)


class ExfiltrationSimulatorModule(BaseModule):
    """
    Module for simulating data exfiltration attacks safely.
    
    This module wraps the ExfiltrationSimulator service and provides
    integration with the red team automation framework.
    """
    
    def __init__(self):
        super().__init__("exfiltration_simulator")
        self.simulator = ExfiltrationSimulator()
    
    def execute(self, context: ExecutionContext) -> ModuleResult:
        """
        Execute exfiltration simulation.
        
        Args:
            context: Execution context containing target and configuration
            
        Returns:
            ModuleResult: Results of the simulation
        """
        start_time = time.time()
        self.set_status(ModuleStatus.RUNNING)
        
        try:
            # Extract configuration
            target_config = context.target_config
            sensitive_data_info = self._extract_sensitive_data_info(target_config)
            
            if not sensitive_data_info:
                return ModuleResult(
                    module_name=self.name,
                    status=ModuleStatus.FAILED,
                    data={},
                    errors=["No sensitive data information found for exfiltration simulation"]
                )
            
            # Get exfiltration methods to test
            methods = self._get_exfiltration_methods(target_config)
            
            # Validate authorization before proceeding
            if not self.validate_target(str(target_config)):
                return ModuleResult(
                    module_name=self.name,
                    status=ModuleStatus.FAILED,
                    data={},
                    errors=["Target validation failed - exfiltration simulation not authorized"]
                )
            
            # Perform exfiltration simulation
            simulation_result = self.simulator.simulate_exfiltration(
                sensitive_data_info=sensitive_data_info,
                methods=methods,
                detection_timeout=target_config.get('detection_timeout', 30)
            )
            
            # Convert results to security findings
            security_findings = self._convert_to_security_findings(simulation_result, context.exercise_id)
            
            # Compile results
            execution_time = time.time() - start_time
            
            result_data = {
                "simulation_result": simulation_result.get_summary(),
                "security_findings": [finding.model_dump() for finding in security_findings],
                "exfiltration_attempts": [attempt.to_dict() for attempt in simulation_result.attempts],
                "detection_analysis": self._analyze_detection_capabilities(simulation_result),
                "risk_assessment": self._assess_exfiltration_risk(simulation_result)
            }
            
            self.set_status(ModuleStatus.COMPLETED)
            
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.COMPLETED,
                data=result_data,
                execution_time=execution_time,
                metadata={
                    "simulation_id": simulation_result.simulation_id,
                    "methods_tested": [method.value for method in methods],
                    "timestamp": datetime.now().isoformat()
                }
            )
            
        except Exception as e:
            self.set_status(ModuleStatus.FAILED)
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.FAILED,
                data={},
                errors=[f"Exfiltration simulation failed: {str(e)}"],
                execution_time=time.time() - start_time
            )
    
    def validate_target(self, target: str) -> bool:
        """
        Validate if the target is authorized for exfiltration simulation.
        
        Args:
            target: Target configuration to validate
            
        Returns:
            bool: True if target is valid and authorized
        """
        try:
            # Check if this is a test environment or authorized target
            # In a real implementation, this would check authorization documents
            
            # For now, we assume if we have sensitive data info, simulation is authorized
            # This should be enhanced with proper authorization checks
            return True
            
        except Exception as e:
            print(f"Target validation failed: {str(e)}")
            return False
    
    def cleanup(self, context: ExecutionContext) -> None:
        """
        Clean up any artifacts created during execution.
        
        Args:
            context: Execution context for cleanup
        """
        # The simulator handles its own cleanup of temporary files
        # No additional cleanup needed at the module level
        pass
    
    def _extract_sensitive_data_info(self, target_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract sensitive data information from target configuration.
        
        Args:
            target_config: Target configuration dictionary
            
        Returns:
            List of sensitive data information dictionaries
        """
        sensitive_data_info = []
        
        # Check for sensitive data from previous scanning results
        if "sensitive_data_results" in target_config:
            scan_results = target_config["sensitive_data_results"]
            
            # Extract information from scan results
            for result in scan_results:
                if "matches" in result:
                    for match in result["matches"]:
                        data_info = {
                            "data_type": match.get("data_type", "unknown"),
                            "file_path": match.get("file_path", "unknown"),
                            "estimated_size": match.get("file_size", 1024),
                            "confidence": match.get("confidence", 0.5),
                            "context": match.get("context", "")
                        }
                        sensitive_data_info.append(data_info)
        
        # Check for explicit sensitive data configuration
        if "exfiltration_targets" in target_config:
            for target in target_config["exfiltration_targets"]:
                sensitive_data_info.append(target)
        
        # If no specific data found, create test data for demonstration
        if not sensitive_data_info:
            sensitive_data_info = [
                {
                    "data_type": "test_data",
                    "file_path": "/tmp/test_sensitive.txt",
                    "estimated_size": 1024,
                    "confidence": 0.8,
                    "context": "Test sensitive data for simulation"
                }
            ]
        
        return sensitive_data_info
    
    def _get_exfiltration_methods(self, target_config: Dict[str, Any]) -> List[ExfiltrationMethod]:
        """
        Get list of exfiltration methods to test.
        
        Args:
            target_config: Target configuration dictionary
            
        Returns:
            List of ExfiltrationMethod enums
        """
        # Check if specific methods are configured
        if "exfiltration_methods" in target_config:
            method_names = target_config["exfiltration_methods"]
            methods = []
            for method_name in method_names:
                try:
                    method = ExfiltrationMethod(method_name)
                    methods.append(method)
                except ValueError:
                    print(f"Unknown exfiltration method: {method_name}")
            return methods
        
        # Default to testing common methods
        return [
            ExfiltrationMethod.HTTP_POST,
            ExfiltrationMethod.EMAIL_ATTACHMENT,
            ExfiltrationMethod.NETWORK_SHARE,
            ExfiltrationMethod.USB_COPY,
            ExfiltrationMethod.CLOUD_UPLOAD
        ]
    
    def _convert_to_security_findings(self, simulation_result, exercise_id: str) -> List[SecurityFinding]:
        """
        Convert simulation results to security findings.
        
        Args:
            simulation_result: ExfiltrationResult from the simulator
            exercise_id: ID of the current exercise
            
        Returns:
            List of SecurityFinding objects
        """
        findings = []
        
        # Create finding for overall exfiltration risk
        overall_finding = SecurityFinding(
            id=f"{exercise_id}_{simulation_result.simulation_id}_overall",
            title="Data Exfiltration Risk Assessment",
            description=self._generate_overall_description(simulation_result),
            severity=self._calculate_overall_severity(simulation_result),
            finding_type=FindingType.INFORMATION_DISCLOSURE,
            cvss_score=self._calculate_overall_cvss_score(simulation_result),
            affected_assets=self._get_affected_assets(simulation_result),
            exploit_proof=self._generate_overall_exploit_proof(simulation_result),
            remediation=self._generate_overall_remediation(simulation_result),
            references=[
                "https://attack.mitre.org/tactics/TA0010/",  # MITRE ATT&CK Exfiltration
                "https://owasp.org/www-project-top-ten/2017/A3_2017-Sensitive_Data_Exposure",
                "https://www.sans.org/white-papers/33749/"  # Data Exfiltration Detection
            ],
            module_source=self.name
        )
        findings.append(overall_finding)
        
        # Create findings for each successful exfiltration method
        successful_methods = [attempt for attempt in simulation_result.attempts if attempt.success]
        
        for attempt in successful_methods:
            method_finding = SecurityFinding(
                id=f"{exercise_id}_{attempt.attempt_id}",
                title=f"Successful Data Exfiltration via {attempt.method.value.replace('_', ' ').title()}",
                description=self._generate_method_description(attempt),
                severity=self._calculate_method_severity(attempt),
                finding_type=FindingType.INFORMATION_DISCLOSURE,
                cvss_score=self._calculate_method_cvss_score(attempt),
                affected_assets=[attempt.target_data],
                exploit_proof=self._generate_method_exploit_proof(attempt),
                remediation=self._generate_method_remediation(attempt),
                references=[
                    "https://attack.mitre.org/tactics/TA0010/",
                    f"https://attack.mitre.org/techniques/T1041/"  # Exfiltration Over C2 Channel
                ],
                module_source=self.name
            )
            findings.append(method_finding)
        
        return findings
    
    def _generate_overall_description(self, simulation_result) -> str:
        """Generate description for overall exfiltration risk finding."""
        total_attempts = len(simulation_result.attempts)
        successful = simulation_result.successful_attempts
        detected = simulation_result.detected_attempts
        
        description = f"Exfiltration simulation tested {total_attempts} different methods. "
        description += f"{successful} methods were successful in simulating data exfiltration, "
        description += f"while {detected} attempts were detected by security controls. "
        
        if successful > 0:
            description += "The successful exfiltration methods indicate potential data loss risks "
            description += "that could be exploited by malicious actors."
        
        if detected > 0:
            description += f" Detection mechanisms identified include: {', '.join(simulation_result.detection_mechanisms)}."
        
        return description
    
    def _calculate_overall_severity(self, simulation_result) -> Severity:
        """Calculate overall severity based on simulation results."""
        detection_rate = simulation_result.detected_attempts / len(simulation_result.attempts) if simulation_result.attempts else 0
        success_rate = simulation_result.successful_attempts / len(simulation_result.attempts) if simulation_result.attempts else 0
        
        if success_rate > 0.7 and detection_rate < 0.3:
            return Severity.HIGH
        elif success_rate > 0.5 and detection_rate < 0.5:
            return Severity.MEDIUM
        elif success_rate > 0.3:
            return Severity.MEDIUM
        else:
            return Severity.LOW
    
    def _calculate_overall_cvss_score(self, simulation_result) -> float:
        """Calculate CVSS score for overall exfiltration risk."""
        base_score = 6.0
        
        success_rate = simulation_result.successful_attempts / len(simulation_result.attempts) if simulation_result.attempts else 0
        detection_rate = simulation_result.detected_attempts / len(simulation_result.attempts) if simulation_result.attempts else 0
        
        # Increase score based on success rate
        score_modifier = success_rate * 3.0
        
        # Decrease score based on detection rate
        score_modifier -= detection_rate * 2.0
        
        return min(10.0, max(1.0, base_score + score_modifier))
    
    def _get_affected_assets(self, simulation_result) -> List[str]:
        """Get list of affected assets from simulation results."""
        assets = set()
        for attempt in simulation_result.attempts:
            if attempt.success:
                assets.add(attempt.target_data)
        return list(assets)
    
    def _generate_overall_exploit_proof(self, simulation_result) -> str:
        """Generate proof of concept for overall exfiltration risk."""
        proof = "Exfiltration Simulation Results:\n\n"
        
        for attempt in simulation_result.attempts[:5]:  # Show first 5 attempts
            status = "SUCCESS" if attempt.success else "FAILED"
            detection = f" (Detected by {attempt.detection_mechanism})" if attempt.detection_status == DetectionStatus.DETECTED else ""
            
            proof += f"Method: {attempt.method.value}\n"
            proof += f"Target: {attempt.target_data}\n"
            proof += f"Status: {status}{detection}\n"
            proof += f"Duration: {(attempt.end_time - attempt.start_time).total_seconds():.2f}s\n\n"
        
        if len(simulation_result.attempts) > 5:
            proof += f"... and {len(simulation_result.attempts) - 5} more attempts."
        
        return proof
    
    def _generate_overall_remediation(self, simulation_result) -> str:
        """Generate remediation steps for overall exfiltration risk."""
        remediation = "1. Implement Data Loss Prevention (DLP) solutions\n"
        remediation += "2. Deploy network monitoring and traffic analysis tools\n"
        remediation += "3. Establish endpoint detection and response (EDR) capabilities\n"
        remediation += "4. Implement file integrity monitoring (FIM)\n"
        remediation += "5. Configure email security gateways with attachment scanning\n"
        remediation += "6. Restrict USB and removable media usage\n"
        remediation += "7. Monitor and control cloud service usage\n"
        remediation += "8. Implement network segmentation and access controls\n"
        
        if simulation_result.detection_mechanisms:
            remediation += f"\nDetected methods: Enhance existing {', '.join(simulation_result.detection_mechanisms)} capabilities"
        
        return remediation
    
    def _generate_method_description(self, attempt) -> str:
        """Generate description for specific method finding."""
        description = f"Data exfiltration simulation via {attempt.method.value.replace('_', ' ')} was successful. "
        description += f"The simulation involved {attempt.target_data} ({attempt.data_size} bytes). "
        
        if attempt.detection_status == DetectionStatus.DETECTED:
            description += f"The attempt was detected by {attempt.detection_mechanism} "
            description += f"after {attempt.response_time:.2f} seconds."
        else:
            description += "The attempt was not detected by security controls."
        
        return description
    
    def _calculate_method_severity(self, attempt) -> Severity:
        """Calculate severity for specific method finding."""
        if attempt.detection_status == DetectionStatus.NOT_DETECTED:
            return Severity.HIGH
        elif attempt.detection_status == DetectionStatus.DETECTED and attempt.response_time > 10:
            return Severity.MEDIUM
        else:
            return Severity.LOW
    
    def _calculate_method_cvss_score(self, attempt) -> float:
        """Calculate CVSS score for specific method finding."""
        base_score = 7.0
        
        if attempt.detection_status == DetectionStatus.NOT_DETECTED:
            return 8.5
        elif attempt.detection_status == DetectionStatus.DETECTED:
            # Lower score based on response time
            if attempt.response_time and attempt.response_time < 5:
                return 5.0
            elif attempt.response_time and attempt.response_time < 15:
                return 6.5
            else:
                return 7.5
        
        return base_score
    
    def _generate_method_exploit_proof(self, attempt) -> str:
        """Generate proof of concept for specific method finding."""
        proof = f"Exfiltration Method: {attempt.method.value}\n"
        proof += f"Target Data: {attempt.target_data}\n"
        proof += f"Data Size: {attempt.data_size} bytes\n"
        proof += f"Start Time: {attempt.start_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        proof += f"End Time: {attempt.end_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        proof += f"Success: {'Yes' if attempt.success else 'No'}\n"
        
        if attempt.detection_status == DetectionStatus.DETECTED:
            proof += f"Detection: {attempt.detection_mechanism}\n"
            if attempt.detection_time:
                proof += f"Detection Time: {attempt.detection_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
            if attempt.response_time:
                proof += f"Response Time: {attempt.response_time:.2f} seconds\n"
        else:
            proof += "Detection: None\n"
        
        return proof
    
    def _generate_method_remediation(self, attempt) -> str:
        """Generate remediation steps for specific method finding."""
        method = attempt.method
        
        if method == ExfiltrationMethod.HTTP_POST:
            return ("1. Implement web proxy with SSL inspection\n"
                   "2. Deploy network DLP to monitor HTTP traffic\n"
                   "3. Block unauthorized external web services\n"
                   "4. Monitor for unusual outbound HTTP requests")
        
        elif method == ExfiltrationMethod.EMAIL_ATTACHMENT:
            return ("1. Configure email security gateway with attachment scanning\n"
                   "2. Implement email DLP policies\n"
                   "3. Restrict large attachment sizes\n"
                   "4. Monitor for unusual email patterns")
        
        elif method == ExfiltrationMethod.NETWORK_SHARE:
            return ("1. Implement network access controls\n"
                   "2. Monitor file share access and transfers\n"
                   "3. Restrict external network share access\n"
                   "4. Deploy file activity monitoring")
        
        elif method == ExfiltrationMethod.USB_COPY:
            return ("1. Disable USB ports or implement USB controls\n"
                   "2. Deploy endpoint DLP solutions\n"
                   "3. Monitor removable media usage\n"
                   "4. Implement device control policies")
        
        elif method == ExfiltrationMethod.CLOUD_UPLOAD:
            return ("1. Block unauthorized cloud services\n"
                   "2. Implement cloud access security broker (CASB)\n"
                   "3. Monitor cloud service usage\n"
                   "4. Deploy cloud DLP policies")
        
        else:
            return ("1. Implement comprehensive DLP solution\n"
                   "2. Deploy network and endpoint monitoring\n"
                   "3. Establish data classification policies\n"
                   "4. Monitor for unusual data access patterns")
    
    def _analyze_detection_capabilities(self, simulation_result) -> Dict[str, Any]:
        """Analyze detection capabilities based on simulation results."""
        total_attempts = len(simulation_result.attempts)
        detected = simulation_result.detected_attempts
        blocked = simulation_result.blocked_attempts
        
        return {
            "detection_rate": detected / total_attempts if total_attempts > 0 else 0,
            "blocking_rate": blocked / total_attempts if total_attempts > 0 else 0,
            "overall_protection_rate": (detected + blocked) / total_attempts if total_attempts > 0 else 0,
            "detection_mechanisms": simulation_result.detection_mechanisms,
            "average_response_time": simulation_result.average_response_time,
            "undetected_methods": [
                attempt.method.value for attempt in simulation_result.attempts 
                if attempt.success and attempt.detection_status == DetectionStatus.NOT_DETECTED
            ]
        }
    
    def _assess_exfiltration_risk(self, simulation_result) -> Dict[str, Any]:
        """Assess overall exfiltration risk based on simulation results."""
        detection_analysis = self._analyze_detection_capabilities(simulation_result)
        
        risk_level = "LOW"
        if detection_analysis["overall_protection_rate"] < 0.3:
            risk_level = "HIGH"
        elif detection_analysis["overall_protection_rate"] < 0.6:
            risk_level = "MEDIUM"
        
        return {
            "risk_level": risk_level,
            "successful_exfiltration_methods": simulation_result.successful_attempts,
            "total_data_at_risk_mb": simulation_result.total_data_simulated / (1024 * 1024),
            "detection_gaps": detection_analysis["undetected_methods"],
            "recommendations": self._generate_risk_recommendations(detection_analysis)
        }
    
    def _generate_risk_recommendations(self, detection_analysis: Dict[str, Any]) -> List[str]:
        """Generate risk-based recommendations."""
        recommendations = []
        
        if detection_analysis.get("detection_rate", 0) < 0.5:
            recommendations.append("Implement comprehensive data loss prevention (DLP) solution")
        
        if detection_analysis.get("average_response_time") and detection_analysis["average_response_time"] > 30:
            recommendations.append("Improve incident response time for data exfiltration events")
        
        if "Network Traffic Analysis" not in detection_analysis.get("detection_mechanisms", []):
            recommendations.append("Deploy network traffic analysis and monitoring tools")
        
        if "Endpoint Detection and Response (EDR)" not in detection_analysis.get("detection_mechanisms", []):
            recommendations.append("Implement endpoint detection and response (EDR) solution")
        
        if detection_analysis.get("undetected_methods"):
            recommendations.append(f"Address detection gaps for: {', '.join(detection_analysis['undetected_methods'])}")
        
        return recommendations
"""
Sensitive Data Scanner Module

This module provides the interface for the sensitive data scanner within
the red team automation framework. It implements the BaseModule interface
and integrates with the SensitiveDataScanner service.

Requirements addressed:
- 5.1: Search for sensitive data and confidential files
- 5.3: Record accessible data types and quantities
"""

import os
import time
from typing import Dict, Any, List
from datetime import datetime

from src.core.interfaces.base_module import BaseModule, ExecutionContext, ModuleResult, ModuleStatus
from src.core.interfaces.data_models import SecurityFinding, Severity, FindingType
from src.services.exfiltration.sensitive_data_scanner import SensitiveDataScanner, SensitiveDataType


class SensitiveDataScannerModule(BaseModule):
    """
    Module for scanning file systems to identify sensitive data.
    
    This module wraps the SensitiveDataScanner service and provides
    integration with the red team automation framework.
    """
    
    def __init__(self):
        super().__init__("sensitive_data_scanner")
        self.scanner = SensitiveDataScanner()
        self.scan_results = []
    
    def execute(self, context: ExecutionContext) -> ModuleResult:
        """
        Execute sensitive data scanning.
        
        Args:
            context: Execution context containing target and configuration
            
        Returns:
            ModuleResult: Results of the scanning operation
        """
        start_time = time.time()
        self.set_status(ModuleStatus.RUNNING)
        
        try:
            # Extract target configuration
            target_config = context.target_config
            scan_paths = self._get_scan_paths(target_config)
            
            if not scan_paths:
                return ModuleResult(
                    module_name=self.name,
                    status=ModuleStatus.FAILED,
                    data={},
                    errors=["No valid scan paths found in target configuration"]
                )
            
            # Perform scanning
            all_results = []
            security_findings = []
            
            for scan_path in scan_paths:
                # Validate target before scanning
                if not self.validate_target(scan_path):
                    continue
                
                # Perform the scan
                scan_result = self.scanner.scan_directory(
                    target_path=scan_path,
                    recursive=True,
                    max_depth=10
                )
                
                all_results.append(scan_result)
                self.scan_results.append(scan_result)
                
                # Convert scan results to security findings
                findings = self._convert_to_security_findings(scan_result, context.exercise_id)
                security_findings.extend(findings)
            
            # Compile results
            execution_time = time.time() - start_time
            
            result_data = {
                "scan_results": [result.get_summary() for result in all_results],
                "security_findings": [finding.model_dump() for finding in security_findings],
                "total_files_scanned": sum(r.files_scanned for r in all_results),
                "total_files_with_sensitive_data": sum(r.files_with_sensitive_data for r in all_results),
                "total_matches": sum(r.total_matches for r in all_results),
                "data_types_found": self._get_unique_data_types(all_results),
                "scan_statistics": self._compile_statistics(all_results)
            }
            
            self.set_status(ModuleStatus.COMPLETED)
            
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.COMPLETED,
                data=result_data,
                execution_time=execution_time,
                metadata={
                    "scan_count": len(all_results),
                    "paths_scanned": scan_paths,
                    "timestamp": datetime.now().isoformat()
                }
            )
            
        except Exception as e:
            self.set_status(ModuleStatus.FAILED)
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.FAILED,
                data={},
                errors=[f"Scanning failed: {str(e)}"],
                execution_time=time.time() - start_time
            )
    
    def validate_target(self, target: str) -> bool:
        """
        Validate if the target is authorized and within scope.
        
        Args:
            target: Target path to validate
            
        Returns:
            bool: True if target is valid and authorized
        """
        try:
            is_valid, errors = self.scanner.validate_scan_target(target)
            if not is_valid:
                for error in errors:
                    print(f"Target validation error: {error}")
                return False
            
            # Additional authorization checks could be added here
            # For now, we assume if the path is accessible, it's authorized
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
        # Clear scan results to free memory
        self.scan_results.clear()
        
        # No files or artifacts are created by this module,
        # so no cleanup is needed
        pass
    
    def _get_scan_paths(self, target_config: Dict[str, Any]) -> List[str]:
        """
        Extract scan paths from target configuration.
        
        Args:
            target_config: Target configuration dictionary
            
        Returns:
            List of paths to scan
        """
        scan_paths = []
        
        # Check for explicit scan paths in configuration
        if "scan_paths" in target_config:
            scan_paths.extend(target_config["scan_paths"])
        
        # Check for file system paths in previous results
        if "file_system_paths" in target_config:
            scan_paths.extend(target_config["file_system_paths"])
        
        # Default paths if none specified (for testing)
        if not scan_paths:
            # Use current directory as default for testing
            scan_paths = ["."]
        
        # Filter out invalid paths
        valid_paths = []
        for path in scan_paths:
            if os.path.exists(path) and os.path.isdir(path):
                valid_paths.append(path)
        
        return valid_paths
    
    def _convert_to_security_findings(self, scan_result, exercise_id: str) -> List[SecurityFinding]:
        """
        Convert scan results to security findings.
        
        Args:
            scan_result: ScanResult from the scanner
            exercise_id: ID of the current exercise
            
        Returns:
            List of SecurityFinding objects
        """
        findings = []
        
        # Group matches by data type for better reporting
        matches_by_type = scan_result.get_matches_by_type()
        
        for data_type, matches in matches_by_type.items():
            if not matches:
                continue
            
            # Determine severity based on data type
            severity = self._get_severity_for_data_type(data_type)
            
            # Create finding for this data type
            finding = SecurityFinding(
                id=f"{exercise_id}_{scan_result.scan_id}_{data_type.value}",
                title=f"Sensitive Data Exposure: {data_type.value.replace('_', ' ').title()}",
                description=self._generate_finding_description(data_type, matches),
                severity=severity,
                finding_type=FindingType.INFORMATION_DISCLOSURE,
                cvss_score=self._calculate_cvss_score(data_type, len(matches)),
                affected_assets=[match.file_path for match in matches[:10]],  # Limit to first 10
                exploit_proof=self._generate_exploit_proof(matches[:3]),  # Show first 3 examples
                remediation=self._generate_remediation(data_type),
                references=[
                    "https://owasp.org/www-project-top-ten/2017/A3_2017-Sensitive_Data_Exposure",
                    "https://cwe.mitre.org/data/definitions/200.html"
                ],
                module_source=self.name
            )
            
            findings.append(finding)
        
        return findings
    
    def _get_severity_for_data_type(self, data_type: SensitiveDataType) -> Severity:
        """
        Determine severity level based on data type.
        
        Args:
            data_type: Type of sensitive data
            
        Returns:
            Severity level
        """
        high_risk_types = {
            SensitiveDataType.CREDIT_CARD,
            SensitiveDataType.SSN,
            SensitiveDataType.PRIVATE_KEY,
            SensitiveDataType.DATABASE_CONNECTION,
            SensitiveDataType.API_KEY
        }
        
        medium_risk_types = {
            SensitiveDataType.PASSWORD,
            SensitiveDataType.FINANCIAL_DATA,
            SensitiveDataType.PERSONAL_ID,
            SensitiveDataType.MEDICAL_RECORD
        }
        
        if data_type in high_risk_types:
            return Severity.HIGH
        elif data_type in medium_risk_types:
            return Severity.MEDIUM
        else:
            return Severity.LOW
    
    def _calculate_cvss_score(self, data_type: SensitiveDataType, match_count: int) -> float:
        """
        Calculate CVSS score based on data type and number of matches.
        
        Args:
            data_type: Type of sensitive data
            match_count: Number of matches found
            
        Returns:
            CVSS score (0.0 to 10.0)
        """
        base_scores = {
            SensitiveDataType.CREDIT_CARD: 7.5,
            SensitiveDataType.SSN: 7.5,
            SensitiveDataType.PRIVATE_KEY: 8.5,
            SensitiveDataType.DATABASE_CONNECTION: 8.0,
            SensitiveDataType.API_KEY: 7.0,
            SensitiveDataType.PASSWORD: 6.5,
            SensitiveDataType.FINANCIAL_DATA: 7.0,
            SensitiveDataType.PERSONAL_ID: 6.0,
            SensitiveDataType.MEDICAL_RECORD: 6.5,
            SensitiveDataType.EMAIL: 4.0,
            SensitiveDataType.PHONE: 4.0,
            SensitiveDataType.CONFIDENTIAL_DOCUMENT: 5.0
        }
        
        base_score = base_scores.get(data_type, 4.0)
        
        # Increase score based on number of matches
        if match_count > 100:
            multiplier = 1.3
        elif match_count > 50:
            multiplier = 1.2
        elif match_count > 10:
            multiplier = 1.1
        else:
            multiplier = 1.0
        
        return min(10.0, base_score * multiplier)
    
    def _generate_finding_description(self, data_type: SensitiveDataType, matches) -> str:
        """
        Generate description for security finding.
        
        Args:
            data_type: Type of sensitive data
            matches: List of matches found
            
        Returns:
            Description string
        """
        match_count = len(matches)
        unique_files = len(set(match.file_path for match in matches))
        
        description = f"Found {match_count} instances of {data_type.value.replace('_', ' ')} "
        description += f"across {unique_files} file(s). "
        
        if data_type == SensitiveDataType.CREDIT_CARD:
            description += "Credit card numbers were detected in files, which could lead to financial fraud if exposed."
        elif data_type == SensitiveDataType.PRIVATE_KEY:
            description += "Private keys were found in files, which could allow unauthorized access to systems."
        elif data_type == SensitiveDataType.PASSWORD:
            description += "Passwords were found in plaintext, which poses a significant security risk."
        elif data_type == SensitiveDataType.API_KEY:
            description += "API keys were discovered, which could allow unauthorized access to external services."
        else:
            description += "This sensitive information could be exploited if accessed by unauthorized parties."
        
        return description
    
    def _generate_exploit_proof(self, matches) -> str:
        """
        Generate proof of concept for the finding.
        
        Args:
            matches: List of matches to use as examples
            
        Returns:
            Exploit proof string
        """
        if not matches:
            return "No specific examples available."
        
        proof = "Examples of sensitive data found:\n\n"
        
        for i, match in enumerate(matches[:3], 1):
            proof += f"{i}. File: {match.file_path}\n"
            proof += f"   Line {match.line_number}: {match.context}\n"
            proof += f"   Confidence: {match.confidence:.2f}\n\n"
        
        if len(matches) > 3:
            proof += f"... and {len(matches) - 3} more instances."
        
        return proof
    
    def _generate_remediation(self, data_type: SensitiveDataType) -> str:
        """
        Generate remediation steps for the data type.
        
        Args:
            data_type: Type of sensitive data
            
        Returns:
            Remediation steps
        """
        base_remediation = "1. Remove or encrypt sensitive data in files\n"
        base_remediation += "2. Implement proper access controls\n"
        base_remediation += "3. Use environment variables or secure vaults for secrets\n"
        
        specific_remediation = {
            SensitiveDataType.CREDIT_CARD: "4. Implement PCI DSS compliance measures\n5. Use tokenization for credit card data",
            SensitiveDataType.PRIVATE_KEY: "4. Store private keys in secure key management systems\n5. Use proper file permissions (600)",
            SensitiveDataType.PASSWORD: "4. Use password hashing (bcrypt, scrypt, or Argon2)\n5. Implement password policies",
            SensitiveDataType.API_KEY: "4. Rotate API keys regularly\n5. Use short-lived tokens when possible",
            SensitiveDataType.DATABASE_CONNECTION: "4. Use connection pooling with encrypted connections\n5. Store credentials in secure configuration"
        }
        
        return base_remediation + specific_remediation.get(data_type, "4. Follow data protection best practices")
    
    def _get_unique_data_types(self, scan_results) -> List[str]:
        """
        Get unique data types found across all scan results.
        
        Args:
            scan_results: List of ScanResult objects
            
        Returns:
            List of unique data type names
        """
        data_types = set()
        
        for result in scan_results:
            matches_by_type = result.get_matches_by_type()
            data_types.update(data_type.value for data_type in matches_by_type.keys())
        
        return sorted(list(data_types))
    
    def _compile_statistics(self, scan_results) -> Dict[str, Any]:
        """
        Compile statistics from all scan results.
        
        Args:
            scan_results: List of ScanResult objects
            
        Returns:
            Compiled statistics dictionary
        """
        total_matches_by_type = {}
        total_confidence_scores = []
        total_file_types = {}
        
        for result in scan_results:
            # Aggregate matches by type
            matches_by_type = result.get_matches_by_type()
            for data_type, matches in matches_by_type.items():
                type_name = data_type.value
                total_matches_by_type[type_name] = total_matches_by_type.get(type_name, 0) + len(matches)
                
                # Collect confidence scores
                total_confidence_scores.extend([match.confidence for match in matches])
            
            # Aggregate file types
            if 'file_type_distribution' in result.scan_statistics:
                for file_type, count in result.scan_statistics['file_type_distribution'].items():
                    total_file_types[file_type] = total_file_types.get(file_type, 0) + count
        
        return {
            "matches_by_type": total_matches_by_type,
            "average_confidence": sum(total_confidence_scores) / len(total_confidence_scores) if total_confidence_scores else 0,
            "file_type_distribution": total_file_types,
            "total_scan_results": len(scan_results)
        }
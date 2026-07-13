"""
Taiwan integration module.
Integrates all Taiwan-specific attack modules, vulnerability database, and compliance checking.
"""
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime
import logging
import asyncio

from src.core.interfaces.base_module import BaseModule, ModuleResult, ExecutionContext, ModuleStatus
from src.core.interfaces.data_models import SecurityFinding, Severity, FindingType
from src.modules.taiwan.taiwan_attack_modules import (
    TaiwanAttackOrchestrator, TaiwanAttackResult, TaiwanAttackType
)
from src.modules.taiwan.taiwan_vulnerability_database import (
    TaiwanVulnerabilityDatabase, TaiwanSoftwareType
)
from src.modules.taiwan.taiwan_compliance_checker import (
    TaiwanComplianceChecker, TaiwanRegulation, ComplianceAssessmentResult
)


@dataclass
class TaiwanAssessmentResult:
    """Comprehensive Taiwan assessment result."""
    target_info: Dict[str, Any]
    identified_software_types: List[TaiwanSoftwareType]
    relevant_vulnerabilities: List[Any]
    attack_results: List[TaiwanAttackResult]
    security_findings: List[SecurityFinding]
    compliance_results: List[ComplianceAssessmentResult]
    overall_risk_score: float
    taiwan_specific_recommendations: List[str]
    assessment_summary: Dict[str, Any]


class TaiwanIntegrationModule(BaseModule):
    """
    Comprehensive Taiwan integration module.
    Orchestrates all Taiwan-specific security assessment capabilities.
    """
    
    def __init__(self, name: str = "TaiwanIntegrationModule"):
        """Initialize the Taiwan integration module."""
        super().__init__(name)
        self.vuln_db = TaiwanVulnerabilityDatabase()
        self.attack_orchestrator = TaiwanAttackOrchestrator()
        self.compliance_checker = TaiwanComplianceChecker()
        self.logger = logging.getLogger(__name__)
    
    def validate_target(self, target: str) -> bool:
        """Validate target is authorized for Taiwan-specific testing."""
        # Enhanced validation for Taiwan-specific testing
        if not target:
            return False
        
        # Check for Taiwan domains or IP ranges
        taiwan_indicators = ['.tw', 'taiwan', '台灣', '臺灣']
        has_taiwan_indicator = any(indicator in target.lower() for indicator in taiwan_indicators)
        
        # For now, allow all targets but log Taiwan-specific ones
        if has_taiwan_indicator:
            self.logger.info(f"Taiwan-specific target detected: {target}")
        
        return True
    
    async def cleanup(self, context: ExecutionContext) -> None:
        """Clean up after Taiwan assessment."""
        self.logger.info("Cleaning up Taiwan assessment artifacts")
        
        # Clean up attack modules
        for attack_module in self.attack_orchestrator.attack_modules.values():
            await attack_module.cleanup(context)
    
    async def execute(self, context: ExecutionContext) -> ModuleResult:
        """Execute comprehensive Taiwan security assessment."""
        try:
            self.logger.info("Starting comprehensive Taiwan security assessment")
            
            # Validate target
            if not self.validate_target(context.target_config.domain):
                return ModuleResult(
                    module_name=self.name,
                    status=ModuleStatus.FAILED,
                    data={},
                    errors=["Target not authorized for Taiwan-specific assessment"]
                )
            
            # Perform comprehensive Taiwan assessment
            assessment_result = await self.perform_taiwan_assessment(context)
            
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.COMPLETED,
                data={
                    "assessment_type": "taiwan_comprehensive",
                    "target_domain": context.target_config.domain,
                    "identified_software_types": [st.value for st in assessment_result.identified_software_types],
                    "total_vulnerabilities": len(assessment_result.relevant_vulnerabilities),
                    "successful_attacks": len([r for r in assessment_result.attack_results if r.success]),
                    "total_attacks": len(assessment_result.attack_results),
                    "compliance_violations": sum(len(cr.violations) for cr in assessment_result.compliance_results),
                    "overall_risk_score": assessment_result.overall_risk_score,
                    "security_findings": [
                        {
                            "id": f.id,
                            "title": f.title,
                            "severity": f.severity.value if hasattr(f.severity, 'value') else f.severity,
                            "cvss_score": f.cvss_score
                        } for f in assessment_result.security_findings
                    ],
                    "taiwan_recommendations": assessment_result.taiwan_specific_recommendations,
                    "assessment_summary": assessment_result.assessment_summary
                }
            )
            
        except Exception as e:
            self.logger.error(f"Taiwan assessment failed: {str(e)}")
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.FAILED,
                data={},
                errors=[f"Taiwan assessment failed: {str(e)}"]
            )
    
    async def perform_taiwan_assessment(self, context: ExecutionContext) -> TaiwanAssessmentResult:
        """
        Perform comprehensive Taiwan security assessment.
        
        Args:
            context: Execution context
            
        Returns:
            Comprehensive Taiwan assessment result
        """
        self.logger.info("Performing comprehensive Taiwan assessment")
        
        # 1. Prepare target information
        target_info = {
            'domain': context.target_config.domain,
            'services': getattr(context, 'discovered_services', []) or [],
            'banners': getattr(context, 'service_banners', []) or [],
            'ip_ranges': context.target_config.ip_ranges,
            'target_name': context.target_config.name
        }
        
        # 2. Identify Taiwan software types
        identified_software_types = self.vuln_db.identify_software_type(target_info)
        self.logger.info(f"Identified Taiwan software types: {[st.value for st in identified_software_types]}")
        
        # 3. Get relevant vulnerabilities
        relevant_vulnerabilities = self.vuln_db.get_relevant_vulnerabilities(target_info)
        self.logger.info(f"Found {len(relevant_vulnerabilities)} relevant Taiwan vulnerabilities")
        
        # 4. Execute Taiwan-specific attacks
        attack_results = await self.attack_orchestrator.execute_taiwan_attacks(context)
        self.logger.info(f"Executed {len(attack_results)} Taiwan-specific attacks")
        
        # 5. Convert attack results to security findings
        security_findings = self._convert_attacks_to_findings(attack_results, context.target_config)
        
        # 6. Determine target sector
        target_sector = self._determine_target_sector(target_info, identified_software_types)
        
        # 7. Assess compliance
        compliance_results = self.compliance_checker.assess_compliance(
            target_info, security_findings, target_sector
        )
        self.logger.info(f"Assessed compliance with {len(compliance_results)} Taiwan regulations")
        
        # 8. Calculate overall risk score
        overall_risk_score = self._calculate_overall_risk_score(
            attack_results, security_findings, compliance_results
        )
        
        # 9. Generate Taiwan-specific recommendations
        taiwan_recommendations = self._generate_taiwan_recommendations(
            identified_software_types, attack_results, compliance_results
        )
        
        # 10. Create assessment summary
        assessment_summary = self._create_assessment_summary(
            target_info, identified_software_types, attack_results, 
            compliance_results, overall_risk_score
        )
        
        return TaiwanAssessmentResult(
            target_info=target_info,
            identified_software_types=identified_software_types,
            relevant_vulnerabilities=relevant_vulnerabilities,
            attack_results=attack_results,
            security_findings=security_findings,
            compliance_results=compliance_results,
            overall_risk_score=overall_risk_score,
            taiwan_specific_recommendations=taiwan_recommendations,
            assessment_summary=assessment_summary
        )
    
    def _convert_attacks_to_findings(self, 
                                   attack_results: List[TaiwanAttackResult],
                                   target_config) -> List[SecurityFinding]:
        """Convert Taiwan attack results to security findings."""
        findings = []
        
        for i, result in enumerate(attack_results):
            if result.success:
                # Determine severity based on risk score
                if result.risk_score >= 9.0:
                    severity = Severity.CRITICAL
                elif result.risk_score >= 7.0:
                    severity = Severity.HIGH
                elif result.risk_score >= 4.0:
                    severity = Severity.MEDIUM
                else:
                    severity = Severity.LOW
                
                finding = SecurityFinding(
                    id=f"taiwan-{result.attack_type.value}-{i}",
                    title=f"Taiwan {result.attack_type.value.replace('_', ' ').title()}",
                    description=result.taiwan_specific_impact,
                    severity=severity,
                    finding_type=FindingType.VULNERABILITY,
                    cvss_score=result.risk_score,
                    affected_assets=[target_config.domain],
                    exploit_proof='; '.join(result.evidence[:3]) if result.evidence else "Taiwan-specific attack successful",
                    remediation='; '.join(result.remediation_steps[:3]) if result.remediation_steps else "Apply Taiwan security best practices",
                    references=[],
                    module_source="taiwan_integration_module"
                )
                findings.append(finding)
        
        return findings
    
    def _determine_target_sector(self, 
                               target_info: Dict[str, Any],
                               software_types: List[TaiwanSoftwareType]) -> str:
        """Determine the target sector based on domain and software types."""
        domain = target_info.get('domain', '').lower()
        
        # Check domain patterns first
        if 'gov.tw' in domain or '政府' in domain:
            return 'government'
        elif any(keyword in domain for keyword in ['bank', 'financial', '銀行', '金融']):
            return 'banking'
        elif any(keyword in domain for keyword in ['hospital', 'clinic', 'medical', '醫院', '診所']):
            return 'healthcare'
        elif any(keyword in domain for keyword in ['edu', 'school', 'university', '學校', '大學']):
            return 'education'
        elif any(keyword in domain for keyword in ['telecom', 'mobile', '電信']):
            return 'telecom'
        elif any(keyword in domain for keyword in ['manufacturing', 'factory', '製造', '工廠']):
            return 'manufacturing'
        
        # Check software types
        if TaiwanSoftwareType.GOVERNMENT_SYSTEM in software_types:
            return 'government'
        elif TaiwanSoftwareType.BANKING_SYSTEM in software_types:
            return 'banking'
        elif TaiwanSoftwareType.HEALTHCARE_SYSTEM in software_types:
            return 'healthcare'
        elif TaiwanSoftwareType.EDUCATION_SYSTEM in software_types:
            return 'education'
        elif TaiwanSoftwareType.TELECOM_INFRASTRUCTURE in software_types:
            return 'telecom'
        elif TaiwanSoftwareType.MANUFACTURING_ERP in software_types:
            return 'manufacturing'
        
        return 'general'
    
    def _calculate_overall_risk_score(self,
                                    attack_results: List[TaiwanAttackResult],
                                    security_findings: List[SecurityFinding],
                                    compliance_results: List[ComplianceAssessmentResult]) -> float:
        """Calculate overall risk score for Taiwan assessment."""
        if not attack_results and not security_findings:
            return 0.0
        
        # Calculate attack risk score
        successful_attacks = [r for r in attack_results if r.success]
        attack_risk = sum(r.risk_score for r in successful_attacks) / len(attack_results) if attack_results else 0.0
        
        # Calculate findings risk score
        findings_risk = sum(f.cvss_score for f in security_findings) / len(security_findings) if security_findings else 0.0
        
        # Calculate compliance risk score
        compliance_risk = 0.0
        if compliance_results:
            total_violations = sum(len(cr.violations) for cr in compliance_results)
            critical_violations = sum(
                len([v for v in cr.violations if v.severity == Severity.CRITICAL])
                for cr in compliance_results
            )
            compliance_risk = min(10.0, (total_violations * 2.0) + (critical_violations * 3.0))
        
        # Weighted average with Taiwan-specific emphasis
        overall_risk = (attack_risk * 0.4) + (findings_risk * 0.3) + (compliance_risk * 0.3)
        
        return min(10.0, overall_risk)
    
    def _generate_taiwan_recommendations(self,
                                       software_types: List[TaiwanSoftwareType],
                                       attack_results: List[TaiwanAttackResult],
                                       compliance_results: List[ComplianceAssessmentResult]) -> List[str]:
        """Generate Taiwan-specific security recommendations."""
        recommendations = []
        
        # General Taiwan recommendations
        recommendations.extend([
            "建立符合台灣法規的資安管理制度",
            "定期進行台灣特定威脅評估",
            "實施本土化安全控制措施",
            "建立與台灣CERT的聯繫機制"
        ])
        
        # Software type specific recommendations
        if TaiwanSoftwareType.GOVERNMENT_SYSTEM in software_types:
            recommendations.extend([
                "符合資通安全管理法要求",
                "建立政府資安責任等級分級制度",
                "實施政府機關資安事件通報機制"
            ])
        
        if TaiwanSoftwareType.BANKING_SYSTEM in software_types:
            recommendations.extend([
                "符合金管會資安規範",
                "建立金融業資安聯防機制",
                "實施客戶資料保護措施"
            ])
        
        if TaiwanSoftwareType.HEALTHCARE_SYSTEM in software_types:
            recommendations.extend([
                "符合醫療法及個資法要求",
                "建立病患資料保護機制",
                "實施醫療資訊系統安全管理"
            ])
        
        # Attack-based recommendations
        successful_attacks = [r for r in attack_results if r.success]
        if successful_attacks:
            high_risk_attacks = [r for r in successful_attacks if r.risk_score >= 8.0]
            if high_risk_attacks:
                recommendations.insert(0, "立即處理高風險安全漏洞")
        
        # Compliance-based recommendations
        critical_violations = []
        for cr in compliance_results:
            critical_violations.extend([v for v in cr.violations if v.severity == Severity.CRITICAL])
        
        if critical_violations:
            recommendations.insert(0, "緊急修復法規合規性問題")
        
        return recommendations
    
    def _create_assessment_summary(self,
                                 target_info: Dict[str, Any],
                                 software_types: List[TaiwanSoftwareType],
                                 attack_results: List[TaiwanAttackResult],
                                 compliance_results: List[ComplianceAssessmentResult],
                                 overall_risk_score: float) -> Dict[str, Any]:
        """Create comprehensive assessment summary."""
        successful_attacks = [r for r in attack_results if r.success]
        total_violations = sum(len(cr.violations) for cr in compliance_results)
        critical_violations = sum(
            len([v for v in cr.violations if v.severity == Severity.CRITICAL])
            for cr in compliance_results
        )
        
        return {
            "target_domain": target_info.get('domain'),
            "target_name": target_info.get('target_name'),
            "assessment_date": datetime.now().isoformat(),
            "identified_software_types": [st.value for st in software_types],
            "total_attacks_executed": len(attack_results),
            "successful_attacks": len(successful_attacks),
            "attack_success_rate": len(successful_attacks) / len(attack_results) * 100 if attack_results else 0,
            "regulations_assessed": len(compliance_results),
            "total_compliance_violations": total_violations,
            "critical_compliance_violations": critical_violations,
            "overall_risk_score": overall_risk_score,
            "risk_level": self._get_risk_level(overall_risk_score),
            "taiwan_specific_assessment": True,
            "localization_support": "Traditional Chinese (繁體中文)"
        }
    
    def _get_risk_level(self, risk_score: float) -> str:
        """Get risk level description based on score."""
        if risk_score >= 9.0:
            return "極高風險 (Critical)"
        elif risk_score >= 7.0:
            return "高風險 (High)"
        elif risk_score >= 4.0:
            return "中風險 (Medium)"
        elif risk_score >= 1.0:
            return "低風險 (Low)"
        else:
            return "極低風險 (Minimal)"
    
    def get_taiwan_statistics(self) -> Dict[str, Any]:
        """Get Taiwan module statistics."""
        vuln_stats = self.vuln_db.get_statistics()
        
        return {
            "vulnerability_database": vuln_stats,
            "attack_modules": len(self.attack_orchestrator.attack_modules),
            "supported_software_types": len(TaiwanSoftwareType),
            "supported_regulations": len(TaiwanRegulation),
            "localization": "Traditional Chinese (繁體中文)",
            "last_updated": datetime.now().isoformat()
        }
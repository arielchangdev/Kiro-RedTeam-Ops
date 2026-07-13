"""
Remediation recommendation service for generating vulnerability-based remediation guidance.
Provides Taiwan-localized remediation recommendations based on security findings.
"""
from typing import Dict, Any, List, Optional, Set, Tuple
from datetime import datetime
from dataclasses import dataclass
from enum import Enum
import logging
import re
import json
from pathlib import Path

from src.core.interfaces.data_models import (
    SecurityFinding, Recommendation, Severity, FindingType, ExerciseResult
)


logger = logging.getLogger(__name__)


class RemediationCategory(str, Enum):
    """Categories of remediation recommendations."""
    PATCH_MANAGEMENT = "patch_management"
    CONFIGURATION = "configuration"
    ACCESS_CONTROL = "access_control"
    NETWORK_SECURITY = "network_security"
    MONITORING = "monitoring"
    TRAINING = "training"
    POLICY = "policy"
    INFRASTRUCTURE = "infrastructure"


class ImplementationComplexity(str, Enum):
    """Implementation complexity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class RemediationTemplate:
    """Template for generating remediation recommendations."""
    id: str
    title_template: str
    description_template: str
    category: RemediationCategory
    complexity: ImplementationComplexity
    cost_estimate: str
    implementation_steps: List[str]
    compliance_frameworks: List[str]
    taiwan_specific: bool = False
    cve_patterns: List[str] = None
    service_patterns: List[str] = None
    port_patterns: List[int] = None


class TaiwanComplianceFramework(str, Enum):
    """Taiwan-specific compliance frameworks."""
    PERSONAL_DATA_PROTECTION = "個人資料保護法"
    CYBERSECURITY_MANAGEMENT = "資通安全管理法"
    FINANCIAL_SECURITY = "金融業資安規範"
    GOVERNMENT_SECURITY = "政府資安規範"
    ISO27001_TW = "ISO 27001 台灣實施指引"


class RemediationRecommendationService:
    """Service for generating vulnerability-based remediation recommendations."""
    
    def __init__(self, templates_path: Optional[str] = None):
        """Initialize remediation service."""
        self.templates_path = Path(templates_path) if templates_path else Path("data/remediation_templates")
        self.templates_path.mkdir(parents=True, exist_ok=True)
        
        # Load remediation templates
        self.remediation_templates = self._load_remediation_templates()
        
        # Taiwan-specific vulnerability patterns
        self.taiwan_patterns = self._load_taiwan_patterns()
        
        # Common software patterns in Taiwan
        self.taiwan_software_patterns = self._load_taiwan_software_patterns()
        
        logger.info(f"Remediation service initialized with {len(self.remediation_templates)} templates")
    
    def generate_recommendations(
        self, 
        findings: List[SecurityFinding],
        target_config: Optional[Dict[str, Any]] = None
    ) -> List[Recommendation]:
        """Generate remediation recommendations based on security findings."""
        try:
            recommendations = []
            processed_patterns = set()
            
            # Group findings by type and severity for better recommendations
            grouped_findings = self._group_findings(findings)
            
            # Generate specific recommendations for each finding
            for finding in findings:
                specific_recs = self._generate_finding_recommendations(
                    finding, target_config, processed_patterns
                )
                recommendations.extend(specific_recs)
            
            # Generate strategic recommendations based on finding patterns
            strategic_recs = self._generate_strategic_recommendations(
                grouped_findings, target_config
            )
            recommendations.extend(strategic_recs)
            
            # Add Taiwan-specific compliance recommendations
            compliance_recs = self._generate_compliance_recommendations(
                findings, target_config
            )
            recommendations.extend(compliance_recs)
            
            # Deduplicate and prioritize recommendations
            final_recommendations = self._deduplicate_and_prioritize(recommendations)
            
            logger.info(f"Generated {len(final_recommendations)} remediation recommendations")
            return final_recommendations
            
        except Exception as e:
            logger.error(f"Failed to generate recommendations: {str(e)}")
            raise
    
    def _generate_finding_recommendations(
        self, 
        finding: SecurityFinding,
        target_config: Optional[Dict[str, Any]],
        processed_patterns: Set[str]
    ) -> List[Recommendation]:
        """Generate specific recommendations for a security finding."""
        recommendations = []
        
        # Match finding to remediation templates
        matching_templates = self._match_finding_to_templates(finding)
        
        for template in matching_templates:
            # Skip if we've already processed this pattern
            pattern_key = f"{template.id}_{finding.finding_type}"
            if pattern_key in processed_patterns:
                continue
            processed_patterns.add(pattern_key)
            
            # Generate recommendation from template
            recommendation = self._create_recommendation_from_template(
                template, finding, target_config
            )
            recommendations.append(recommendation)
        
        # Generate custom recommendation if no templates match
        if not matching_templates:
            custom_rec = self._generate_custom_recommendation(finding, target_config)
            if custom_rec:
                recommendations.append(custom_rec)
        
        return recommendations
    
    def _generate_strategic_recommendations(
        self,
        grouped_findings: Dict[str, List[SecurityFinding]],
        target_config: Optional[Dict[str, Any]]
    ) -> List[Recommendation]:
        """Generate strategic recommendations based on finding patterns."""
        recommendations = []
        
        # Analyze patterns across findings
        patterns = self._analyze_finding_patterns(grouped_findings)
        
        # Generate recommendations for systemic issues
        if patterns.get("multiple_unpatched_services", 0) >= 3:
            recommendations.append(self._create_patch_management_recommendation())
        
        if patterns.get("weak_authentication", 0) >= 2:
            recommendations.append(self._create_authentication_strengthening_recommendation())
        
        if patterns.get("network_exposure", 0) >= 3:
            recommendations.append(self._create_network_segmentation_recommendation())
        
        if patterns.get("configuration_issues", 0) >= 2:
            recommendations.append(self._create_configuration_management_recommendation())
        
        # Taiwan-specific strategic recommendations
        if self._has_taiwan_specific_issues(grouped_findings):
            recommendations.extend(self._create_taiwan_strategic_recommendations())
        
        return recommendations
    
    def _generate_compliance_recommendations(
        self,
        findings: List[SecurityFinding],
        target_config: Optional[Dict[str, Any]]
    ) -> List[Recommendation]:
        """Generate Taiwan compliance-specific recommendations."""
        recommendations = []
        
        # Determine applicable compliance frameworks
        applicable_frameworks = self._determine_applicable_frameworks(target_config)
        
        # Generate recommendations for each framework
        for framework in applicable_frameworks:
            framework_recs = self._generate_framework_recommendations(
                framework, findings, target_config
            )
            recommendations.extend(framework_recs)
        
        return recommendations
    
    def _match_finding_to_templates(self, finding: SecurityFinding) -> List[RemediationTemplate]:
        """Match a security finding to appropriate remediation templates."""
        matching_templates = []
        
        # First, try to find specific matches based on keywords
        title_desc = (finding.title + " " + finding.description).lower()
        
        # Prioritize specific vulnerability templates
        for template in self.remediation_templates:
            if self._is_specific_match(template, finding, title_desc):
                matching_templates.append((template, 10))  # High priority
        
        # Then find general matches
        for template in self.remediation_templates:
            if template not in [t[0] for t in matching_templates]:  # Avoid duplicates
                if self._template_matches_finding(template, finding):
                    matching_templates.append((template, 5))  # Medium priority
        
        # Sort by priority score, then by Taiwan-specific, then by complexity
        matching_templates.sort(
            key=lambda t: (-t[1], not t[0].taiwan_specific, t[0].complexity.value)
        )
        
        # Return just the templates (without scores)
        return [t[0] for t in matching_templates[:3]]  # Limit to top 3 matches
    
    def _is_specific_match(self, template: RemediationTemplate, finding: SecurityFinding, title_desc: str) -> bool:
        """Check for specific template matches based on keywords."""
        # SQL injection specific match
        if template.id == "sql_injection":
            return any(keyword in title_desc for keyword in ["sql", "injection", "注入", "sqli"])
        
        # Weak password specific match
        if template.id == "weak_passwords":
            return (finding.finding_type == FindingType.WEAK_CREDENTIAL and 
                    any(keyword in title_desc for keyword in ["password", "credential", "密碼", "認證", "auth"]))
        
        # XSS specific match
        if template.id == "xss_vulnerability":
            return any(keyword in title_desc for keyword in ["xss", "cross", "script", "跨站"])
        
        # SSL/TLS specific match
        if template.id == "weak_ssl_tls":
            return any(keyword in title_desc for keyword in ["ssl", "tls", "certificate", "憑證", "https"])
        
        # Open ports specific match
        if template.id == "open_ports":
            return (finding.finding_type == FindingType.MISCONFIGURATION and 
                    any(keyword in title_desc for keyword in ["port", "ssh", "rdp", "端口", "開放"]))
        
        # Missing patches specific match
        if template.id == "missing_patches":
            return any(keyword in title_desc for keyword in ["patch", "update", "cve", "更新", "修補"])
        
        return False
    
    def _template_matches_finding(self, template: RemediationTemplate, finding: SecurityFinding) -> bool:
        """Check if a template matches a security finding."""
        # Check CVE patterns
        if template.cve_patterns:
            for pattern in template.cve_patterns:
                if re.search(pattern, finding.description, re.IGNORECASE) or re.search(pattern, finding.title, re.IGNORECASE):
                    return True
        
        # Check service patterns
        if template.service_patterns:
            for pattern in template.service_patterns:
                if re.search(pattern, finding.description, re.IGNORECASE) or re.search(pattern, finding.title, re.IGNORECASE):
                    return True
        
        # Check port patterns
        if template.port_patterns:
            for port in template.port_patterns:
                if str(port) in finding.description or str(port) in finding.title:
                    return True
        
        # Check specific keywords in title and description
        title_desc = (finding.title + " " + finding.description).lower()
        
        # SQL injection template matching
        if template.id == "sql_injection":
            if any(keyword in title_desc for keyword in ["sql", "injection", "注入", "sqli"]):
                return True
        
        # Weak password template matching
        if template.id == "weak_passwords":
            if any(keyword in title_desc for keyword in ["password", "credential", "密碼", "認證", "auth"]):
                return True
        
        # XSS template matching
        if template.id == "xss_vulnerability":
            if any(keyword in title_desc for keyword in ["xss", "cross", "script", "跨站"]):
                return True
        
        # Check finding type compatibility
        finding_type_mapping = {
            FindingType.VULNERABILITY: [RemediationCategory.PATCH_MANAGEMENT, RemediationCategory.CONFIGURATION],
            FindingType.MISCONFIGURATION: [RemediationCategory.CONFIGURATION, RemediationCategory.POLICY, RemediationCategory.NETWORK_SECURITY],
            FindingType.WEAK_CREDENTIAL: [RemediationCategory.ACCESS_CONTROL, RemediationCategory.POLICY],
            FindingType.INFORMATION_DISCLOSURE: [RemediationCategory.CONFIGURATION, RemediationCategory.MONITORING],
            FindingType.ACCESS_CONTROL: [RemediationCategory.ACCESS_CONTROL, RemediationCategory.NETWORK_SECURITY]
        }
        
        compatible_categories = finding_type_mapping.get(finding.finding_type, [])
        return template.category in compatible_categories
    
    def _create_recommendation_from_template(
        self,
        template: RemediationTemplate,
        finding: SecurityFinding,
        target_config: Optional[Dict[str, Any]]
    ) -> Recommendation:
        """Create a recommendation from a template and finding."""
        # Generate unique ID
        rec_id = f"rec_{finding.id}_{template.id}"
        
        # Format title and description
        title = self._format_template_string(template.title_template, finding, target_config)
        description = self._format_template_string(template.description_template, finding, target_config)
        
        # Determine priority based on finding severity
        priority = self._map_severity_to_priority(finding.severity)
        
        # Add Taiwan-specific implementation steps if applicable
        implementation_steps = template.implementation_steps.copy()
        if template.taiwan_specific:
            implementation_steps.extend(self._get_taiwan_specific_steps(template.category))
        
        return Recommendation(
            id=rec_id,
            title=title,
            description=description,
            priority=priority,
            effort_level=template.complexity.value,
            cost_estimate=template.cost_estimate,
            implementation_steps=implementation_steps,
            related_findings=[finding.id],
            compliance_frameworks=template.compliance_frameworks
        )
    
    def _generate_custom_recommendation(
        self,
        finding: SecurityFinding,
        target_config: Optional[Dict[str, Any]]
    ) -> Optional[Recommendation]:
        """Generate a custom recommendation when no templates match."""
        # Basic recommendation based on finding type
        rec_id = f"custom_{finding.id}"
        
        if finding.finding_type == FindingType.VULNERABILITY:
            title = f"修復 {finding.title} 漏洞"
            description = f"針對發現的 {finding.title} 漏洞進行修復。{finding.remediation}"
            category = RemediationCategory.PATCH_MANAGEMENT
        elif finding.finding_type == FindingType.MISCONFIGURATION:
            title = f"修正 {finding.title} 設定問題"
            description = f"修正發現的設定問題：{finding.remediation}"
            category = RemediationCategory.CONFIGURATION
        else:
            title = f"處理 {finding.title} 安全問題"
            description = f"處理發現的安全問題：{finding.remediation}"
            category = RemediationCategory.POLICY
        
        # Basic implementation steps
        implementation_steps = [
            "1. 評估問題的影響範圍和風險等級",
            "2. 制定修復計畫和時程",
            "3. 在測試環境中驗證修復方案",
            "4. 實施修復措施",
            "5. 驗證修復效果並進行測試",
            "6. 更新相關文件和程序"
        ]
        
        return Recommendation(
            id=rec_id,
            title=title,
            description=description,
            priority=self._map_severity_to_priority(finding.severity),
            effort_level="medium",
            cost_estimate="medium",
            implementation_steps=implementation_steps,
            related_findings=[finding.id],
            compliance_frameworks=[]
        )
    
    def _load_remediation_templates(self) -> List[RemediationTemplate]:
        """Load remediation templates."""
        templates = []
        
        # Web application security templates
        templates.extend(self._get_web_security_templates())
        
        # Network security templates
        templates.extend(self._get_network_security_templates())
        
        # System security templates
        templates.extend(self._get_system_security_templates())
        
        # Taiwan-specific templates
        templates.extend(self._get_taiwan_specific_templates())
        
        return templates
    
    def _get_web_security_templates(self) -> List[RemediationTemplate]:
        """Get web application security remediation templates."""
        return [
            RemediationTemplate(
                id="sql_injection",
                title_template="修復 SQL 注入漏洞",
                description_template="發現的 SQL 注入漏洞需要立即修復，以防止資料庫遭到未授權存取。",
                category=RemediationCategory.CONFIGURATION,
                complexity=ImplementationComplexity.HIGH,
                cost_estimate="medium",
                implementation_steps=[
                    "1. 使用參數化查詢或預備語句",
                    "2. 實施輸入驗證和過濾",
                    "3. 使用最小權限原則設定資料庫帳戶",
                    "4. 啟用 Web 應用程式防火牆 (WAF)",
                    "5. 進行程式碼審查和安全測試",
                    "6. 定期更新和修補應用程式框架"
                ],
                compliance_frameworks=[TaiwanComplianceFramework.PERSONAL_DATA_PROTECTION.value],
                cve_patterns=["sql.injection", "sqli", "database.injection"],
                service_patterns=["web", "http", "application"]
            ),
            RemediationTemplate(
                id="xss_vulnerability",
                title_template="修復跨站腳本攻擊 (XSS) 漏洞",
                description_template="發現的 XSS 漏洞可能導致使用者資料洩露和會話劫持。",
                category=RemediationCategory.CONFIGURATION,
                complexity=ImplementationComplexity.MEDIUM,
                cost_estimate="low",
                implementation_steps=[
                    "1. 實施輸出編碼和轉義",
                    "2. 使用內容安全政策 (CSP)",
                    "3. 驗證和過濾所有使用者輸入",
                    "4. 使用安全的 JavaScript 框架",
                    "5. 定期進行安全掃描和測試"
                ],
                compliance_frameworks=[TaiwanComplianceFramework.PERSONAL_DATA_PROTECTION.value],
                cve_patterns=["xss", "cross.site.scripting", "script.injection"],
                service_patterns=["web", "http", "javascript"]
            )
        ]
    
    def _get_network_security_templates(self) -> List[RemediationTemplate]:
        """Get network security remediation templates."""
        return [
            RemediationTemplate(
                id="open_ports",
                title_template="關閉不必要的開放端口",
                description_template="發現多個不必要的開放端口，增加攻擊面和安全風險。",
                category=RemediationCategory.NETWORK_SECURITY,
                complexity=ImplementationComplexity.LOW,
                cost_estimate="low",
                implementation_steps=[
                    "1. 識別所有開放的端口和服務",
                    "2. 評估每個服務的業務必要性",
                    "3. 關閉不必要的服務和端口",
                    "4. 實施防火牆規則限制存取",
                    "5. 定期監控和審查網路服務",
                    "6. 建立端口管理政策"
                ],
                compliance_frameworks=[
                    TaiwanComplianceFramework.CYBERSECURITY_MANAGEMENT.value,
                    TaiwanComplianceFramework.ISO27001_TW.value
                ],
                port_patterns=[21, 23, 135, 139, 445, 1433, 3389],
                service_patterns=["ftp", "telnet", "smb", "rdp", "sql"]
            ),
            RemediationTemplate(
                id="weak_ssl_tls",
                title_template="強化 SSL/TLS 設定",
                description_template="發現弱的 SSL/TLS 設定，可能導致通訊被攔截或竄改。",
                category=RemediationCategory.CONFIGURATION,
                complexity=ImplementationComplexity.MEDIUM,
                cost_estimate="low",
                implementation_steps=[
                    "1. 停用 SSL 2.0/3.0 和 TLS 1.0/1.1",
                    "2. 啟用 TLS 1.2 和 TLS 1.3",
                    "3. 使用強加密套件",
                    "4. 實施 HTTP Strict Transport Security (HSTS)",
                    "5. 定期更新 SSL 憑證",
                    "6. 進行 SSL 設定安全掃描"
                ],
                compliance_frameworks=[
                    TaiwanComplianceFramework.FINANCIAL_SECURITY.value,
                    TaiwanComplianceFramework.PERSONAL_DATA_PROTECTION.value
                ],
                cve_patterns=["ssl", "tls", "weak.cipher", "certificate"],
                service_patterns=["https", "ssl", "tls"]
            )
        ]
    
    def _get_system_security_templates(self) -> List[RemediationTemplate]:
        """Get system security remediation templates."""
        return [
            RemediationTemplate(
                id="missing_patches",
                title_template="安裝安全更新和修補程式",
                description_template="發現系統缺少重要的安全更新，存在已知漏洞風險。",
                category=RemediationCategory.PATCH_MANAGEMENT,
                complexity=ImplementationComplexity.MEDIUM,
                cost_estimate="low",
                implementation_steps=[
                    "1. 建立修補程式管理政策",
                    "2. 定期掃描和識別缺少的更新",
                    "3. 在測試環境中驗證修補程式",
                    "4. 排程並安裝安全更新",
                    "5. 監控修補程式安裝狀態",
                    "6. 建立緊急修補程式流程"
                ],
                compliance_frameworks=[
                    TaiwanComplianceFramework.CYBERSECURITY_MANAGEMENT.value,
                    TaiwanComplianceFramework.ISO27001_TW.value
                ],
                cve_patterns=["cve-", "patch", "update", "vulnerability"],
                service_patterns=["windows", "linux", "apache", "nginx", "iis"]
            ),
            RemediationTemplate(
                id="weak_passwords",
                title_template="強化密碼政策和認證機制",
                description_template="發現弱密碼或不安全的認證機制，容易遭受暴力破解攻擊。",
                category=RemediationCategory.ACCESS_CONTROL,
                complexity=ImplementationComplexity.MEDIUM,
                cost_estimate="medium",
                implementation_steps=[
                    "1. 實施強密碼政策",
                    "2. 啟用多因子認證 (MFA)",
                    "3. 定期強制更換密碼",
                    "4. 使用密碼管理工具",
                    "5. 監控登入嘗試和異常活動",
                    "6. 提供安全意識培訓"
                ],
                compliance_frameworks=[
                    TaiwanComplianceFramework.PERSONAL_DATA_PROTECTION.value,
                    TaiwanComplianceFramework.FINANCIAL_SECURITY.value
                ],
                cve_patterns=["weak.password", "brute.force", "authentication"],
                service_patterns=["login", "auth", "password", "credential"]
            )
        ]
    
    def _get_taiwan_specific_templates(self) -> List[RemediationTemplate]:
        """Get Taiwan-specific remediation templates."""
        return [
            RemediationTemplate(
                id="taiwan_banking_security",
                title_template="符合金融業資安規範要求",
                description_template="根據台灣金融業資安規範，需要加強相關安全控制措施。",
                category=RemediationCategory.POLICY,
                complexity=ImplementationComplexity.HIGH,
                cost_estimate="high",
                implementation_steps=[
                    "1. 建立資安治理架構",
                    "2. 實施風險管理制度",
                    "3. 加強身分認證和存取控制",
                    "4. 建立資安監控中心 (SOC)",
                    "5. 定期進行滲透測試",
                    "6. 建立資安事件應變機制",
                    "7. 提供員工資安教育訓練"
                ],
                compliance_frameworks=[TaiwanComplianceFramework.FINANCIAL_SECURITY.value],
                taiwan_specific=True,
                service_patterns=["banking", "financial", "payment"]
            ),
            RemediationTemplate(
                id="taiwan_personal_data_protection",
                title_template="符合個人資料保護法要求",
                description_template="根據台灣個人資料保護法，需要加強個人資料保護措施。",
                category=RemediationCategory.POLICY,
                complexity=ImplementationComplexity.MEDIUM,
                cost_estimate="medium",
                implementation_steps=[
                    "1. 建立個人資料清冊",
                    "2. 實施資料分類和標記",
                    "3. 加強資料存取控制",
                    "4. 實施資料加密保護",
                    "5. 建立資料外洩通報機制",
                    "6. 定期進行個資保護稽核",
                    "7. 提供個資保護教育訓練"
                ],
                compliance_frameworks=[TaiwanComplianceFramework.PERSONAL_DATA_PROTECTION.value],
                taiwan_specific=True,
                cve_patterns=["personal.data", "privacy", "data.leak"],
                service_patterns=["database", "personal", "customer"]
            )
        ]    

    def _load_taiwan_patterns(self) -> Dict[str, List[str]]:
        """Load Taiwan-specific vulnerability patterns."""
        return {
            "government_systems": [
                "政府", "公部門", "機關", "ministry", "government"
            ],
            "financial_systems": [
                "銀行", "金融", "證券", "保險", "bank", "financial", "securities"
            ],
            "healthcare_systems": [
                "醫院", "診所", "健保", "醫療", "hospital", "clinic", "healthcare"
            ],
            "education_systems": [
                "學校", "大學", "教育", "school", "university", "education"
            ],
            "critical_infrastructure": [
                "電力", "水利", "交通", "電信", "power", "water", "transport", "telecom"
            ]
        }
    
    def _load_taiwan_software_patterns(self) -> Dict[str, List[str]]:
        """Load common software patterns in Taiwan."""
        return {
            "web_servers": [
                "apache", "nginx", "iis", "tomcat", "weblogic"
            ],
            "databases": [
                "oracle", "mysql", "mssql", "postgresql", "mongodb"
            ],
            "operating_systems": [
                "windows server", "centos", "ubuntu", "red hat", "suse"
            ],
            "applications": [
                "sap", "oracle erp", "microsoft exchange", "sharepoint", "citrix"
            ],
            "security_tools": [
                "fortinet", "palo alto", "checkpoint", "trend micro", "symantec"
            ]
        }
    
    def _group_findings(self, findings: List[SecurityFinding]) -> Dict[str, List[SecurityFinding]]:
        """Group findings by type and characteristics."""
        grouped = {
            "vulnerabilities": [],
            "misconfigurations": [],
            "weak_credentials": [],
            "information_disclosure": [],
            "access_control": [],
            "high_severity": [],
            "critical_severity": []
        }
        
        for finding in findings:
            # Group by type
            if finding.finding_type == FindingType.VULNERABILITY:
                grouped["vulnerabilities"].append(finding)
            elif finding.finding_type == FindingType.MISCONFIGURATION:
                grouped["misconfigurations"].append(finding)
            elif finding.finding_type == FindingType.WEAK_CREDENTIAL:
                grouped["weak_credentials"].append(finding)
            elif finding.finding_type == FindingType.INFORMATION_DISCLOSURE:
                grouped["information_disclosure"].append(finding)
            elif finding.finding_type == FindingType.ACCESS_CONTROL:
                grouped["access_control"].append(finding)
            
            # Group by severity
            if finding.severity == Severity.CRITICAL:
                grouped["critical_severity"].append(finding)
            elif finding.severity == Severity.HIGH:
                grouped["high_severity"].append(finding)
        
        return grouped
    
    def _analyze_finding_patterns(self, grouped_findings: Dict[str, List[SecurityFinding]]) -> Dict[str, int]:
        """Analyze patterns across findings."""
        patterns = {
            "multiple_unpatched_services": 0,
            "weak_authentication": 0,
            "network_exposure": 0,
            "configuration_issues": 0,
            "data_exposure": 0
        }
        
        # Count unpatched services
        for finding in grouped_findings["vulnerabilities"]:
            if any(keyword in finding.description.lower() for keyword in ["patch", "update", "cve"]):
                patterns["multiple_unpatched_services"] += 1
        
        # Count authentication issues
        for finding in grouped_findings["weak_credentials"]:
            patterns["weak_authentication"] += 1
        
        # Count network exposure issues
        for finding in grouped_findings["vulnerabilities"] + grouped_findings["misconfigurations"]:
            if any(keyword in finding.description.lower() for keyword in ["port", "service", "network", "remote"]):
                patterns["network_exposure"] += 1
        
        # Count configuration issues
        patterns["configuration_issues"] = len(grouped_findings["misconfigurations"])
        
        # Count data exposure issues
        patterns["data_exposure"] = len(grouped_findings["information_disclosure"])
        
        return patterns
    
    def _create_patch_management_recommendation(self) -> Recommendation:
        """Create patch management recommendation."""
        return Recommendation(
            id="strategic_patch_management",
            title="建立完整的修補程式管理制度",
            description="發現多個未修補的服務和系統，建議建立系統性的修補程式管理制度，以降低安全風險。",
            priority=Severity.HIGH,
            effort_level="high",
            cost_estimate="medium",
            implementation_steps=[
                "1. 建立資產清冊和漏洞管理系統",
                "2. 制定修補程式管理政策和流程",
                "3. 建立測試環境驗證修補程式",
                "4. 實施自動化修補程式部署",
                "5. 建立緊急修補程式流程",
                "6. 定期進行漏洞掃描和風險評估",
                "7. 建立修補程式狀態監控和報告機制"
            ],
            related_findings=[],
            compliance_frameworks=[
                TaiwanComplianceFramework.CYBERSECURITY_MANAGEMENT.value,
                TaiwanComplianceFramework.ISO27001_TW.value
            ]
        )
    
    def _create_authentication_strengthening_recommendation(self) -> Recommendation:
        """Create authentication strengthening recommendation."""
        return Recommendation(
            id="strategic_authentication",
            title="強化身分認證和存取控制機制",
            description="發現多個認證相關的安全問題，建議全面檢視和強化身分認證機制。",
            priority=Severity.HIGH,
            effort_level="medium",
            cost_estimate="medium",
            implementation_steps=[
                "1. 實施多因子認證 (MFA) 機制",
                "2. 建立強密碼政策和定期更換制度",
                "3. 實施單一登入 (SSO) 解決方案",
                "4. 建立特權帳戶管理 (PAM) 系統",
                "5. 實施零信任網路架構",
                "6. 定期進行存取權限審查",
                "7. 建立異常登入監控和告警機制"
            ],
            related_findings=[],
            compliance_frameworks=[
                TaiwanComplianceFramework.PERSONAL_DATA_PROTECTION.value,
                TaiwanComplianceFramework.FINANCIAL_SECURITY.value
            ]
        )
    
    def _create_network_segmentation_recommendation(self) -> Recommendation:
        """Create network segmentation recommendation."""
        return Recommendation(
            id="strategic_network_segmentation",
            title="實施網路分段和微分段架構",
            description="發現多個網路暴露問題，建議實施網路分段以降低攻擊面和橫向移動風險。",
            priority=Severity.MEDIUM,
            effort_level="high",
            cost_estimate="high",
            implementation_steps=[
                "1. 進行網路架構評估和設計",
                "2. 實施網路分段和 VLAN 隔離",
                "3. 部署下一代防火牆 (NGFW)",
                "4. 實施微分段和零信任網路",
                "5. 建立網路存取控制 (NAC) 系統",
                "6. 實施網路監控和流量分析",
                "7. 定期進行網路安全評估"
            ],
            related_findings=[],
            compliance_frameworks=[
                TaiwanComplianceFramework.CYBERSECURITY_MANAGEMENT.value,
                TaiwanComplianceFramework.ISO27001_TW.value
            ]
        )
    
    def _create_configuration_management_recommendation(self) -> Recommendation:
        """Create configuration management recommendation."""
        return Recommendation(
            id="strategic_configuration_management",
            title="建立安全設定管理和基準線制度",
            description="發現多個設定相關的安全問題，建議建立統一的安全設定管理制度。",
            priority=Severity.MEDIUM,
            effort_level="medium",
            cost_estimate="medium",
            implementation_steps=[
                "1. 建立安全設定基準線 (Security Baseline)",
                "2. 實施設定管理工具和自動化",
                "3. 建立設定變更管理流程",
                "4. 實施設定合規性監控",
                "5. 定期進行設定安全掃描",
                "6. 建立設定異常告警機制",
                "7. 提供安全設定培訓和指引"
            ],
            related_findings=[],
            compliance_frameworks=[
                TaiwanComplianceFramework.ISO27001_TW.value
            ]
        )
    
    def _has_taiwan_specific_issues(self, grouped_findings: Dict[str, List[SecurityFinding]]) -> bool:
        """Check if there are Taiwan-specific security issues."""
        all_findings = []
        for findings_list in grouped_findings.values():
            all_findings.extend(findings_list)
        
        for finding in all_findings:
            description_lower = finding.description.lower()
            for category, patterns in self.taiwan_patterns.items():
                if any(pattern in description_lower for pattern in patterns):
                    return True
        
        return False
    
    def _create_taiwan_strategic_recommendations(self) -> List[Recommendation]:
        """Create Taiwan-specific strategic recommendations."""
        recommendations = []
        
        # Taiwan cybersecurity law compliance
        recommendations.append(Recommendation(
            id="taiwan_cybersecurity_compliance",
            title="符合台灣資通安全管理法規範",
            description="根據台灣資通安全管理法要求，建立完整的資安管理制度和技術措施。",
            priority=Severity.HIGH,
            effort_level="high",
            cost_estimate="high",
            implementation_steps=[
                "1. 建立資安長 (CISO) 制度和組織架構",
                "2. 制定資安政策和管理程序",
                "3. 實施資安風險評估和管理",
                "4. 建立資安事件通報和應變機制",
                "5. 實施資安教育訓練計畫",
                "6. 建立資安稽核和檢查制度",
                "7. 定期進行資安健診和改善"
            ],
            related_findings=[],
            compliance_frameworks=[TaiwanComplianceFramework.CYBERSECURITY_MANAGEMENT.value]
        ))
        
        # Personal data protection
        recommendations.append(Recommendation(
            id="taiwan_personal_data_protection",
            title="強化個人資料保護措施",
            description="根據台灣個人資料保護法要求，加強個人資料的蒐集、處理和利用安全措施。",
            priority=Severity.MEDIUM,
            effort_level="medium",
            cost_estimate="medium",
            implementation_steps=[
                "1. 建立個人資料保護管理制度",
                "2. 進行個人資料盤點和分類",
                "3. 實施個人資料加密和去識別化",
                "4. 建立個人資料存取控制機制",
                "5. 實施個人資料外洩監控和通報",
                "6. 定期進行個資保護稽核",
                "7. 提供個資保護教育訓練"
            ],
            related_findings=[],
            compliance_frameworks=[TaiwanComplianceFramework.PERSONAL_DATA_PROTECTION.value]
        ))
        
        return recommendations
    
    def _determine_applicable_frameworks(self, target_config: Optional[Dict[str, Any]]) -> List[TaiwanComplianceFramework]:
        """Determine applicable Taiwan compliance frameworks."""
        frameworks = []
        
        # Always applicable
        frameworks.append(TaiwanComplianceFramework.CYBERSECURITY_MANAGEMENT)
        frameworks.append(TaiwanComplianceFramework.PERSONAL_DATA_PROTECTION)
        frameworks.append(TaiwanComplianceFramework.ISO27001_TW)
        
        if target_config:
            domain = target_config.get("domain", "").lower()
            name = target_config.get("name", "").lower()
            
            # Check for financial sector
            if any(keyword in domain or keyword in name for keyword in ["bank", "financial", "securities", "insurance"]):
                frameworks.append(TaiwanComplianceFramework.FINANCIAL_SECURITY)
            
            # Check for government sector
            if any(keyword in domain or keyword in name for keyword in ["gov", "government", "ministry"]):
                frameworks.append(TaiwanComplianceFramework.GOVERNMENT_SECURITY)
        
        return frameworks
    
    def _generate_framework_recommendations(
        self,
        framework: TaiwanComplianceFramework,
        findings: List[SecurityFinding],
        target_config: Optional[Dict[str, Any]]
    ) -> List[Recommendation]:
        """Generate recommendations for a specific compliance framework."""
        recommendations = []
        
        if framework == TaiwanComplianceFramework.FINANCIAL_SECURITY:
            recommendations.extend(self._generate_financial_recommendations(findings))
        elif framework == TaiwanComplianceFramework.GOVERNMENT_SECURITY:
            recommendations.extend(self._generate_government_recommendations(findings))
        elif framework == TaiwanComplianceFramework.PERSONAL_DATA_PROTECTION:
            recommendations.extend(self._generate_privacy_recommendations(findings))
        
        return recommendations
    
    def _generate_financial_recommendations(self, findings: List[SecurityFinding]) -> List[Recommendation]:
        """Generate financial sector specific recommendations."""
        recommendations = []
        
        # Check for financial-specific issues
        has_payment_issues = any("payment" in f.description.lower() or "transaction" in f.description.lower() for f in findings)
        has_customer_data_issues = any("customer" in f.description.lower() or "account" in f.description.lower() for f in findings)
        
        if has_payment_issues:
            recommendations.append(Recommendation(
                id="financial_payment_security",
                title="強化支付系統安全措施",
                description="根據金融業資安規範，加強支付系統的安全控制措施。",
                priority=Severity.CRITICAL,
                effort_level="high",
                cost_estimate="high",
                implementation_steps=[
                    "1. 實施支付卡產業資料安全標準 (PCI DSS)",
                    "2. 加強支付交易加密和認證",
                    "3. 實施交易監控和異常偵測",
                    "4. 建立支付系統隔離和分段",
                    "5. 定期進行支付系統滲透測試",
                    "6. 建立支付安全事件應變機制"
                ],
                related_findings=[],
                compliance_frameworks=[TaiwanComplianceFramework.FINANCIAL_SECURITY.value]
            ))
        
        if has_customer_data_issues:
            recommendations.append(Recommendation(
                id="financial_customer_data_protection",
                title="強化客戶資料保護措施",
                description="加強金融客戶資料的保護和存取控制措施。",
                priority=Severity.HIGH,
                effort_level="medium",
                cost_estimate="medium",
                implementation_steps=[
                    "1. 實施客戶資料分類和標記",
                    "2. 加強客戶資料加密保護",
                    "3. 實施客戶資料存取控制和稽核",
                    "4. 建立客戶資料外洩監控機制",
                    "5. 定期進行客戶資料保護評估",
                    "6. 提供客戶資料保護培訓"
                ],
                related_findings=[],
                compliance_frameworks=[TaiwanComplianceFramework.FINANCIAL_SECURITY.value]
            ))
        
        return recommendations
    
    def _generate_government_recommendations(self, findings: List[SecurityFinding]) -> List[Recommendation]:
        """Generate government sector specific recommendations."""
        recommendations = []
        
        recommendations.append(Recommendation(
            id="government_security_framework",
            title="建立政府資安防護框架",
            description="根據政府資安規範要求，建立完整的資安防護體系。",
            priority=Severity.HIGH,
            effort_level="high",
            cost_estimate="high",
            implementation_steps=[
                "1. 建立政府資安防護基準",
                "2. 實施政府組態基準 (GCB)",
                "3. 建立資安監控中心 (G-SOC)",
                "4. 實施政府憑證管理機制",
                "5. 建立跨機關資安聯防機制",
                "6. 定期進行政府資安演練",
                "7. 建立資安事件通報機制"
            ],
            related_findings=[],
            compliance_frameworks=[TaiwanComplianceFramework.GOVERNMENT_SECURITY.value]
        ))
        
        return recommendations
    
    def _generate_privacy_recommendations(self, findings: List[SecurityFinding]) -> List[Recommendation]:
        """Generate privacy protection specific recommendations."""
        recommendations = []
        
        has_data_exposure = any(f.finding_type == FindingType.INFORMATION_DISCLOSURE for f in findings)
        
        if has_data_exposure:
            recommendations.append(Recommendation(
                id="privacy_data_protection_enhancement",
                title="加強個人資料保護技術措施",
                description="針對發現的資料暴露問題，加強個人資料保護技術措施。",
                priority=Severity.HIGH,
                effort_level="medium",
                cost_estimate="medium",
                implementation_steps=[
                    "1. 實施個人資料去識別化技術",
                    "2. 加強個人資料傳輸加密",
                    "3. 實施個人資料存取日誌記錄",
                    "4. 建立個人資料外洩偵測機制",
                    "5. 實施資料最小化原則",
                    "6. 建立個人資料刪除機制",
                    "7. 定期進行個資保護技術評估"
                ],
                related_findings=[f.id for f in findings if f.finding_type == FindingType.INFORMATION_DISCLOSURE],
                compliance_frameworks=[TaiwanComplianceFramework.PERSONAL_DATA_PROTECTION.value]
            ))
        
        return recommendations
    
    def _format_template_string(
        self,
        template_string: str,
        finding: SecurityFinding,
        target_config: Optional[Dict[str, Any]]
    ) -> str:
        """Format template string with finding and target information."""
        # Simple template formatting - in production would use more sophisticated templating
        formatted = template_string
        
        # Replace placeholders
        formatted = formatted.replace("{finding_title}", finding.title)
        formatted = formatted.replace("{severity}", finding.severity.value if hasattr(finding.severity, 'value') else str(finding.severity))
        
        if target_config:
            formatted = formatted.replace("{target_name}", target_config.get("name", "目標系統"))
            formatted = formatted.replace("{target_domain}", target_config.get("domain", ""))
        
        return formatted
    
    def _map_severity_to_priority(self, severity: Severity) -> Severity:
        """Map finding severity to recommendation priority."""
        # Direct mapping for now - could be more sophisticated
        return severity
    
    def _get_taiwan_specific_steps(self, category: RemediationCategory) -> List[str]:
        """Get Taiwan-specific implementation steps for a category."""
        taiwan_steps = {
            RemediationCategory.PATCH_MANAGEMENT: [
                "8. 建立與台灣資安中心 (TWCERT/CC) 的漏洞通報機制",
                "9. 參考台灣資安產業標準和最佳實務"
            ],
            RemediationCategory.ACCESS_CONTROL: [
                "8. 符合台灣身分認證相關法規要求",
                "9. 整合台灣政府 PKI 憑證系統"
            ],
            RemediationCategory.MONITORING: [
                "8. 建立與台灣資安聯防機制的整合",
                "9. 參與台灣資安威脅情資分享"
            ],
            RemediationCategory.POLICY: [
                "8. 符合台灣相關法規和標準要求",
                "9. 建立本土化的資安管理制度"
            ]
        }
        
        return taiwan_steps.get(category, [])
    
    def _deduplicate_and_prioritize(self, recommendations: List[Recommendation]) -> List[Recommendation]:
        """Deduplicate and prioritize recommendations."""
        # Remove duplicates based on title similarity
        unique_recommendations = []
        seen_titles = set()
        
        for rec in recommendations:
            title_key = rec.title.lower().strip()
            if title_key not in seen_titles:
                seen_titles.add(title_key)
                unique_recommendations.append(rec)
        
        # Sort by priority and effort
        priority_order = {
            Severity.CRITICAL: 0,
            Severity.HIGH: 1,
            Severity.MEDIUM: 2,
            Severity.LOW: 3,
            Severity.INFO: 4
        }
        
        effort_order = {"low": 0, "medium": 1, "high": 2}
        
        def get_sort_key(rec):
            # Handle both Severity enum and string values
            if hasattr(rec.priority, 'value'):
                priority_val = priority_order.get(rec.priority, 5)
            else:
                try:
                    priority_enum = Severity(str(rec.priority).lower())
                    priority_val = priority_order.get(priority_enum, 5)
                except (ValueError, AttributeError):
                    priority_val = 5
            
            effort_val = effort_order.get(rec.effort_level, 2)
            return (priority_val, effort_val)
        
        unique_recommendations.sort(key=get_sort_key)
        
        return unique_recommendations
    
    def generate_remediation_summary(self, recommendations: List[Recommendation]) -> Dict[str, Any]:
        """Generate a summary of remediation recommendations."""
        if not recommendations:
            return {
                "total_recommendations": 0,
                "priority_distribution": {},
                "effort_distribution": {},
                "cost_distribution": {},
                "implementation_timeline": {},
                "compliance_coverage": {}
            }
        
        # Priority distribution
        priority_dist = {}
        for rec in recommendations:
            priority = rec.priority.value if hasattr(rec.priority, 'value') else str(rec.priority)
            priority_dist[priority] = priority_dist.get(priority, 0) + 1
        
        # Effort distribution
        effort_dist = {}
        for rec in recommendations:
            effort_dist[rec.effort_level] = effort_dist.get(rec.effort_level, 0) + 1
        
        # Cost distribution
        cost_dist = {}
        for rec in recommendations:
            cost_dist[rec.cost_estimate] = cost_dist.get(rec.cost_estimate, 0) + 1
        
        # Implementation timeline
        timeline = {"immediate": 0, "short_term": 0, "medium_term": 0, "long_term": 0}
        for rec in recommendations:
            priority = rec.priority.value if hasattr(rec.priority, 'value') else str(rec.priority)
            if priority == "critical" and rec.effort_level == "low":
                timeline["immediate"] += 1
            elif priority in ["critical", "high"] or rec.effort_level == "medium":
                timeline["short_term"] += 1
            elif priority == "medium":
                timeline["medium_term"] += 1
            else:
                timeline["long_term"] += 1
        
        # Compliance coverage
        compliance_coverage = {}
        for rec in recommendations:
            for framework in rec.compliance_frameworks:
                compliance_coverage[framework] = compliance_coverage.get(framework, 0) + 1
        
        return {
            "total_recommendations": len(recommendations),
            "priority_distribution": priority_dist,
            "effort_distribution": effort_dist,
            "cost_distribution": cost_dist,
            "implementation_timeline": timeline,
            "compliance_coverage": compliance_coverage
        }
    
    def export_recommendations_to_json(self, recommendations: List[Recommendation], output_path: str) -> None:
        """Export recommendations to JSON file."""
        try:
            recommendations_data = []
            for rec in recommendations:
                rec_data = rec.model_dump()
                recommendations_data.append(rec_data)
            
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(recommendations_data, f, ensure_ascii=False, indent=2, default=str)
            
            logger.info(f"Recommendations exported to: {output_path}")
            
        except Exception as e:
            logger.error(f"Failed to export recommendations: {str(e)}")
            raise
    
    def load_recommendations_from_json(self, input_path: str) -> List[Recommendation]:
        """Load recommendations from JSON file."""
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                recommendations_data = json.load(f)
            
            recommendations = []
            for rec_data in recommendations_data:
                recommendation = Recommendation(**rec_data)
                recommendations.append(recommendation)
            
            logger.info(f"Loaded {len(recommendations)} recommendations from: {input_path}")
            return recommendations
            
        except Exception as e:
            logger.error(f"Failed to load recommendations: {str(e)}")
            raise
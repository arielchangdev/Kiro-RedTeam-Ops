"""
OSINT (Open Source Intelligence) module for red team automation.
Performs public information gathering and sensitive information leak detection.
"""
from typing import Dict, Any, List
from datetime import datetime
import logging

from src.core.interfaces.base_module import BaseModule, ModuleResult, ModuleStatus, ExecutionContext
from src.services.reconnaissance.osint_service import OSINTService


class OSINTModule(BaseModule):
    """
    OSINT module that gathers public information and detects sensitive data leaks.
    """
    
    __version__ = "1.0.0"
    __dependencies__ = []
    
    def __init__(self, name: str):
        super().__init__(name)
        self.logger = logging.getLogger(__name__)
        self.osint_service = OSINTService()
    
    def execute(self, context: ExecutionContext) -> ModuleResult:
        """
        Execute OSINT gathering against target.
        
        Args:
            context: Execution context with target configuration
            
        Returns:
            ModuleResult: OSINT findings
        """
        self.set_status(ModuleStatus.RUNNING)
        start_time = datetime.now()
        
        try:
            target_config = context.target_config
            
            # Extract target information
            domain = target_config.get('domain', '')
            company_name = target_config.get('company_name', '')
            email_domains = target_config.get('email_domains', [])
            
            if not domain and not company_name:
                raise ValueError("No target domain or company name specified in target configuration")
            
            findings = {
                'target_domain': domain,
                'company_name': company_name,
                'domain_intelligence': {},
                'social_footprint': {},
                'leaked_data': [],
                'data_leaks': [],
                'employee_intelligence': {},
                'technology_intelligence': {},
                'security_assessment': {},
                'summary': {
                    'total_leaks_found': 0,
                    'critical_exposures': 0,
                    'social_profiles_found': 0,
                    'technologies_identified': 0,
                    'security_issues': 0
                }
            }
            
            # Validate target authorization
            if domain and not self.validate_target(domain):
                raise ValueError(f"Target {domain} is not authorized for OSINT gathering")
            
            # Gather domain intelligence
            if domain:
                self.logger.info(f"Gathering domain intelligence for: {domain}")
                findings['domain_intelligence'] = self.osint_service.gather_domain_intelligence(domain)
                
                # Analyze social footprint
                self.logger.info(f"Analyzing social footprint for: {domain}")
                findings['social_footprint'] = self.osint_service.analyze_social_footprint(domain)
                
                # Search for leaked data
                self.logger.info(f"Searching for leaked data related to: {domain}")
                findings['leaked_data'] = self.osint_service.search_leaked_data(domain, 'domain')
                
                # Detect data leaks
                self.logger.info(f"Detecting data leaks for: {domain}")
                findings['data_leaks'] = self.osint_service.detect_data_leaks(domain)
            
            # Search for company-specific information
            if company_name:
                self.logger.info(f"Gathering company intelligence for: {company_name}")
                company_social = self.osint_service.analyze_social_footprint(company_name)
                findings['social_footprint']['company'] = company_social
                
                company_leaks = self.osint_service.search_leaked_data(company_name, 'company')
                findings['leaked_data'].extend(company_leaks)
            
            # Search email domains for leaked credentials
            for email_domain in email_domains:
                if self.validate_target(email_domain):
                    self.logger.info(f"Searching leaked credentials for email domain: {email_domain}")
                    email_leaks = self.osint_service.search_leaked_data(email_domain, 'email')
                    findings['leaked_data'].extend(email_leaks)
                else:
                    self.logger.warning(f"Skipping unauthorized email domain: {email_domain}")
            
            # Extract intelligence summaries
            findings['employee_intelligence'] = self._extract_employee_intelligence(findings)
            findings['technology_intelligence'] = self._extract_technology_intelligence(findings)
            findings['security_assessment'] = self._assess_security_posture(findings)
            
            # Calculate summary statistics
            findings['summary'] = self._calculate_summary(findings)
            
            self.set_status(ModuleStatus.COMPLETED)
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.COMPLETED,
                data=findings,
                execution_time=execution_time,
                metadata={
                    'target_domain': domain,
                    'total_leaks_found': findings['summary']['total_leaks_found'],
                    'critical_exposures': findings['summary']['critical_exposures'],
                    'social_profiles_found': findings['summary']['social_profiles_found'],
                    'security_issues': findings['summary']['security_issues']
                }
            )
            
        except Exception as e:
            self.logger.error(f"OSINT gathering failed: {str(e)}")
            self.set_status(ModuleStatus.FAILED)
            
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.FAILED,
                data={},
                errors=[str(e)],
                execution_time=(datetime.now() - start_time).total_seconds()
            )
    
    def validate_target(self, target: str) -> bool:
        """
        Validate if target is authorized for OSINT gathering.
        
        Args:
            target: Target to validate (domain, company name, etc.)
            
        Returns:
            bool: True if target is authorized
        """
        if not target or len(target.strip()) == 0:
            return False
        
        # Check for forbidden domains and organizations
        forbidden_targets = [
            'government.tw',
            'mil.tw',
            'gov.tw',
            '.gov',
            '.mil',
            'police',
            'military',
            'intelligence',
            'national security'
        ]
        
        target_lower = target.lower()
        
        for forbidden in forbidden_targets:
            if forbidden in target_lower:
                self.logger.warning(f"Target {target} contains forbidden term {forbidden}")
                return False
        
        # Check for sensitive organizations
        sensitive_orgs = [
            'cia', 'fbi', 'nsa', 'dhs', 'pentagon',
            'ministry of defense', 'ministry of interior',
            'national police', 'intelligence bureau'
        ]
        
        for sensitive in sensitive_orgs:
            if sensitive in target_lower:
                self.logger.warning(f"Target {target} appears to be a sensitive organization")
                return False
        
        return True
    
    def cleanup(self, context: ExecutionContext) -> None:
        """
        Clean up any artifacts from OSINT gathering.
        
        Args:
            context: Execution context for cleanup
        """
        # OSINT gathering typically doesn't create persistent artifacts
        # but we should clear any cached data and log the cleanup
        self.logger.info(f"Cleanup completed for {self.name}")
    
    def _extract_employee_intelligence(self, findings: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract employee intelligence from gathered data.
        
        Args:
            findings: OSINT findings
            
        Returns:
            Employee intelligence summary
        """
        employee_intel = {
            'total_employees_found': 0,
            'key_personnel': [],
            'email_patterns': [],
            'departments': [],
            'contact_information': [],
            'social_media_presence': {}
        }
        
        try:
            # Extract from domain intelligence
            domain_intel = findings.get('domain_intelligence', {})
            if 'employee_information' in domain_intel:
                emp_info = domain_intel['employee_information']
                employee_intel['total_employees_found'] = len(emp_info.get('linkedin_employees', []))
                employee_intel['key_personnel'] = emp_info.get('key_personnel', [])
                employee_intel['email_patterns'] = emp_info.get('email_patterns', [])
                employee_intel['contact_information'] = emp_info.get('contact_information', [])
            
            # Extract from social footprint
            social_footprint = findings.get('social_footprint', {})
            if 'profiles_found' in social_footprint:
                employee_intel['social_media_presence'] = {
                    'profiles_count': len(social_footprint['profiles_found']),
                    'platforms': list(set([p.get('platform', '') for p in social_footprint['profiles_found']]))
                }
            
        except Exception as e:
            self.logger.debug(f"Employee intelligence extraction failed: {e}")
        
        return employee_intel
    
    def _extract_technology_intelligence(self, findings: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract technology intelligence from gathered data.
        
        Args:
            findings: OSINT findings
            
        Returns:
            Technology intelligence summary
        """
        tech_intel = {
            'web_technologies': {},
            'infrastructure': {},
            'third_party_services': [],
            'security_technologies': {},
            'development_tools': [],
            'cloud_services': []
        }
        
        try:
            # Extract from domain intelligence
            domain_intel = findings.get('domain_intelligence', {})
            
            if 'technology_stack' in domain_intel:
                tech_stack = domain_intel['technology_stack']
                tech_intel['web_technologies'] = {
                    'web_server': tech_stack.get('web_server', 'Unknown'),
                    'programming_languages': tech_stack.get('programming_languages', []),
                    'frameworks': tech_stack.get('frameworks', []),
                    'cms': tech_stack.get('cms', 'Unknown')
                }
                
                tech_intel['third_party_services'] = tech_stack.get('third_party_services', [])
                tech_intel['cloud_services'] = tech_stack.get('cdn', [])
            
            if 'web_presence' in domain_intel:
                web_presence = domain_intel['web_presence']
                if 'main_site' in web_presence:
                    main_site = web_presence['main_site']
                    tech_intel['web_technologies'].update(main_site.get('technologies', {}))
            
            # Extract security technologies
            if 'security_headers' in domain_intel:
                security_headers = domain_intel['security_headers']
                tech_intel['security_technologies'] = {
                    'security_headers': security_headers.get('headers_present', {}),
                    'security_score': security_headers.get('security_score', 0)
                }
            
        except Exception as e:
            self.logger.debug(f"Technology intelligence extraction failed: {e}")
        
        return tech_intel
    
    def _assess_security_posture(self, findings: Dict[str, Any]) -> Dict[str, Any]:
        """
        Assess security posture based on OSINT findings.
        
        Args:
            findings: OSINT findings
            
        Returns:
            Security assessment
        """
        assessment = {
            'overall_risk': 'low',
            'risk_factors': [],
            'security_strengths': [],
            'recommendations': [],
            'critical_issues': [],
            'information_leakage_risk': 'low',
            'social_engineering_risk': 'low'
        }
        
        try:
            risk_score = 0
            
            # Assess data leaks
            data_leaks = findings.get('data_leaks', [])
            critical_leaks = [leak for leak in data_leaks if leak.get('risk') == 'critical']
            high_leaks = [leak for leak in data_leaks if leak.get('risk') == 'high']
            
            if critical_leaks:
                risk_score += len(critical_leaks) * 3
                assessment['critical_issues'].extend([f"Critical data leak: {leak.get('type', 'Unknown')}" for leak in critical_leaks])
                assessment['risk_factors'].append('Critical data leaks detected')
            
            if high_leaks:
                risk_score += len(high_leaks) * 2
                assessment['risk_factors'].append('High-risk data leaks detected')
            
            # Assess leaked credentials
            leaked_data = findings.get('leaked_data', [])
            if leaked_data:
                risk_score += len(leaked_data)
                assessment['risk_factors'].append('Leaked credentials found')
                assessment['information_leakage_risk'] = 'high'
            
            # Assess social media exposure
            social_footprint = findings.get('social_footprint', {})
            profiles_found = social_footprint.get('profiles_found', [])
            if len(profiles_found) > 5:
                risk_score += 1
                assessment['social_engineering_risk'] = 'medium'
                assessment['risk_factors'].append('High social media exposure')
            
            # Assess security headers
            domain_intel = findings.get('domain_intelligence', {})
            security_headers = domain_intel.get('security_headers', {})
            security_score = security_headers.get('security_score', 0)
            
            if security_score < 50:
                risk_score += 2
                assessment['risk_factors'].append('Poor security header implementation')
            elif security_score > 80:
                assessment['security_strengths'].append('Good security header implementation')
            
            # Assess sensitive exposures
            sensitive_exposures = domain_intel.get('sensitive_exposures', {})
            exposed_files = sensitive_exposures.get('exposed_files', [])
            if exposed_files:
                risk_score += len(exposed_files) * 2
                assessment['critical_issues'].extend([f"Sensitive file exposed: {exp.get('file', 'Unknown')}" for exp in exposed_files])
            
            # Calculate overall risk
            if risk_score >= 10:
                assessment['overall_risk'] = 'critical'
            elif risk_score >= 6:
                assessment['overall_risk'] = 'high'
            elif risk_score >= 3:
                assessment['overall_risk'] = 'medium'
            else:
                assessment['overall_risk'] = 'low'
            
            # Generate recommendations
            assessment['recommendations'] = self._generate_security_recommendations(assessment, findings)
            
        except Exception as e:
            self.logger.debug(f"Security assessment failed: {e}")
        
        return assessment
    
    def _generate_security_recommendations(self, assessment: Dict[str, Any], findings: Dict[str, Any]) -> List[str]:
        """
        Generate security recommendations based on assessment.
        
        Args:
            assessment: Security assessment
            findings: OSINT findings
            
        Returns:
            List of security recommendations
        """
        recommendations = []
        
        # Recommendations based on risk factors
        risk_factors = assessment.get('risk_factors', [])
        
        if 'Critical data leaks detected' in risk_factors:
            recommendations.append('Immediately secure or remove exposed sensitive files')
            recommendations.append('Conduct thorough security audit of web applications')
        
        if 'Leaked credentials found' in risk_factors:
            recommendations.append('Force password reset for all affected accounts')
            recommendations.append('Implement multi-factor authentication')
            recommendations.append('Monitor for unauthorized access attempts')
        
        if 'High social media exposure' in risk_factors:
            recommendations.append('Provide social engineering awareness training to employees')
            recommendations.append('Review and limit public information sharing on social media')
        
        if 'Poor security header implementation' in risk_factors:
            recommendations.append('Implement proper security headers (HSTS, CSP, X-Frame-Options)')
            recommendations.append('Regular security header audits')
        
        # General recommendations
        domain_intel = findings.get('domain_intelligence', {})
        
        # Robots.txt recommendations
        robots_info = domain_intel.get('web_presence', {}).get('robots_txt', {})
        interesting_paths = robots_info.get('interesting_paths', [])
        if interesting_paths:
            recommendations.append('Review robots.txt for sensitive path disclosure')
        
        # Certificate recommendations
        cert_info = domain_intel.get('certificate_info', {})
        if cert_info.get('expired_certificates'):
            recommendations.append('Update expired SSL certificates')
        
        return recommendations
    
    def _calculate_summary(self, findings: Dict[str, Any]) -> Dict[str, int]:
        """
        Calculate summary statistics from OSINT findings.
        
        Args:
            findings: OSINT findings
            
        Returns:
            Summary statistics
        """
        summary = {
            'total_leaks_found': 0,
            'critical_exposures': 0,
            'social_profiles_found': 0,
            'technologies_identified': 0,
            'security_issues': 0
        }
        
        try:
            # Count data leaks
            data_leaks = findings.get('data_leaks', [])
            summary['total_leaks_found'] = len(data_leaks)
            summary['critical_exposures'] = len([leak for leak in data_leaks if leak.get('risk') == 'critical'])
            
            # Count leaked data
            leaked_data = findings.get('leaked_data', [])
            summary['total_leaks_found'] += len(leaked_data)
            
            # Count social profiles
            social_footprint = findings.get('social_footprint', {})
            profiles_found = social_footprint.get('profiles_found', [])
            summary['social_profiles_found'] = len(profiles_found)
            
            # Count technologies
            tech_intel = findings.get('technology_intelligence', {})
            web_tech = tech_intel.get('web_technologies', {})
            frameworks = web_tech.get('frameworks', [])
            languages = web_tech.get('programming_languages', [])
            summary['technologies_identified'] = len(frameworks) + len(languages)
            
            # Count security issues
            security_assessment = findings.get('security_assessment', {})
            critical_issues = security_assessment.get('critical_issues', [])
            risk_factors = security_assessment.get('risk_factors', [])
            summary['security_issues'] = len(critical_issues) + len(risk_factors)
            
        except Exception as e:
            self.logger.debug(f"Summary calculation failed: {e}")
        
        return summary
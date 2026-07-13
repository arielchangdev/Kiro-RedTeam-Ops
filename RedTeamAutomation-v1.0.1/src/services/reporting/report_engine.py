"""
Report engine core for generating security assessment reports.
Provides template-based report generation with dynamic content.
"""
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from abc import ABC, abstractmethod
from pathlib import Path
import json
import logging
from jinja2 import Environment, FileSystemLoader, Template, select_autoescape
from dataclasses import dataclass

from src.core.interfaces.data_models import (
    ExerciseResult, SecurityFinding, AttackPath, Recommendation,
    Severity, TargetConfig, ExecutionStep
)
from src.services.reporting.pdf_generator import PDFReportService, PDFConfig
from src.services.reporting.remediation_service import RemediationRecommendationService


logger = logging.getLogger(__name__)


@dataclass
class ReportTemplate:
    """Report template configuration."""
    name: str
    template_path: str
    output_format: str  # 'html', 'json', 'markdown'
    description: str
    variables: Dict[str, Any]
    sections: List[str]
    localization: str = 'zh_TW'


class ReportSection(ABC):
    """Abstract base class for report sections."""
    
    @abstractmethod
    def generate_content(self, exercise_result: ExerciseResult, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate content for this section."""
        pass
    
    @abstractmethod
    def get_section_name(self) -> str:
        """Get the section name."""
        pass


class ExecutiveSummarySection(ReportSection):
    """Executive summary section generator."""
    
    def generate_content(self, exercise_result: ExerciseResult, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate executive summary content."""
        summary = exercise_result.generate_executive_summary()
        
        # Add risk assessment
        risk_level = self._get_risk_level(exercise_result.risk_score)
        
        # Calculate key metrics
        total_findings = len(exercise_result.findings)
        critical_high_findings = len([
            f for f in exercise_result.findings 
            if f.severity in [Severity.CRITICAL, Severity.HIGH]
        ])
        
        return {
            "summary": summary,
            "risk_level": risk_level,
            "key_metrics": {
                "total_findings": total_findings,
                "critical_high_findings": critical_high_findings,
                "risk_score": exercise_result.risk_score,
                "success_rate_percentage": round(exercise_result.success_rate * 100, 1),
                "coverage_percentage": exercise_result.coverage_percentage,
                "duration_hours": round(summary["duration_hours"], 2)
            },
            "recommendations_count": len(exercise_result.recommendations),
            "attack_paths_discovered": len(exercise_result.attack_paths)
        }
    
    def get_section_name(self) -> str:
        return "executive_summary"
    
    def _get_risk_level(self, risk_score: float) -> str:
        """Convert risk score to risk level."""
        if risk_score >= 8.0:
            return "極高風險"
        elif risk_score >= 6.0:
            return "高風險"
        elif risk_score >= 4.0:
            return "中等風險"
        elif risk_score >= 2.0:
            return "低風險"
        else:
            return "極低風險"


class FindingsSection(ReportSection):
    """Security findings section generator."""
    
    def generate_content(self, exercise_result: ExerciseResult, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate findings section content."""
        findings_by_severity = exercise_result.get_findings_by_severity()
        
        # Sort findings within each severity by CVSS score
        for severity in findings_by_severity:
            findings_by_severity[severity].sort(
                key=lambda f: f.cvss_score or 0.0, 
                reverse=True
            )
        
        # Generate finding summaries
        finding_summaries = []
        for finding in exercise_result.findings:
            summary = {
                "id": finding.id,
                "title": finding.title,
                "severity": finding.severity,
                "cvss_score": finding.cvss_score,
                "affected_assets_count": len(finding.affected_assets),
                "has_exploit_proof": bool(finding.exploit_proof),
                "module_source": finding.module_source,
                "discovered_at": finding.discovered_at.strftime("%Y-%m-%d %H:%M:%S")
            }
            finding_summaries.append(summary)
        
        return {
            "findings_by_severity": {
                severity.value: [f.model_dump() for f in findings] 
                for severity, findings in findings_by_severity.items()
            },
            "finding_summaries": finding_summaries,
            "total_findings": len(exercise_result.findings),
            "severity_distribution": {
                severity.value: len(findings) 
                for severity, findings in findings_by_severity.items()
            }
        }
    
    def get_section_name(self) -> str:
        return "findings"


class AttackPathsSection(ReportSection):
    """Attack paths section generator."""
    
    def generate_content(self, exercise_result: ExerciseResult, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate attack paths section content."""
        # Sort attack paths by success probability and impact
        sorted_paths = sorted(
            exercise_result.attack_paths,
            key=lambda p: (p.success_probability, p.impact_level == Severity.CRITICAL),
            reverse=True
        )
        
        path_summaries = []
        for path in sorted_paths:
            summary = {
                "id": path.id,
                "name": path.name,
                "steps_count": len(path.steps),
                "success_probability_percentage": round(path.success_probability * 100, 1),
                "impact_level": path.impact_level,
                "required_privileges": path.required_privileges,
                "detection_difficulty": path.detection_difficulty
            }
            path_summaries.append(summary)
        
        return {
            "attack_paths": [path.model_dump() for path in sorted_paths],
            "path_summaries": path_summaries,
            "total_paths": len(exercise_result.attack_paths),
            "high_probability_paths": len([
                p for p in exercise_result.attack_paths 
                if p.success_probability >= 0.7
            ])
        }
    
    def get_section_name(self) -> str:
        return "attack_paths"


class RecommendationsSection(ReportSection):
    """Recommendations section generator."""
    
    def generate_content(self, exercise_result: ExerciseResult, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate recommendations section content."""
        # Get remediation service from context if available
        remediation_service = context.get('remediation_service')
        
        # Generate additional recommendations if remediation service is available
        all_recommendations = exercise_result.recommendations.copy()
        if remediation_service and exercise_result.findings:
            target_config = {
                "name": exercise_result.target_config.name,
                "domain": exercise_result.target_config.domain
            }
            additional_recs = remediation_service.generate_recommendations(
                exercise_result.findings, target_config
            )
            # Add only new recommendations (avoid duplicates)
            existing_titles = {rec.title for rec in all_recommendations}
            for rec in additional_recs:
                if rec.title not in existing_titles:
                    all_recommendations.append(rec)
        
        # Sort recommendations by priority
        priority_order = {
            Severity.CRITICAL: 0,
            Severity.HIGH: 1,
            Severity.MEDIUM: 2,
            Severity.LOW: 3,
            Severity.INFO: 4
        }
        
        def get_priority_order(priority):
            """Get priority order for sorting, handling both enum and string values."""
            if hasattr(priority, 'value'):
                return priority_order.get(priority, 5)
            else:
                # Handle string values by converting to enum
                priority_str = str(priority).upper()
                try:
                    severity_enum = Severity(priority_str)
                    return priority_order.get(severity_enum, 5)
                except (ValueError, AttributeError):
                    return 5
        
        sorted_recommendations = sorted(
            all_recommendations,
            key=lambda r: get_priority_order(r.priority)
        )
        
        # Group by priority
        recommendations_by_priority = {}
        for rec in sorted_recommendations:
            # Handle both Severity enum and string values
            if hasattr(rec.priority, 'value'):
                priority = rec.priority.value
            else:
                priority = str(rec.priority).lower()
            
            if priority not in recommendations_by_priority:
                recommendations_by_priority[priority] = []
            recommendations_by_priority[priority].append(rec.model_dump())
        
        # Generate implementation timeline
        implementation_timeline = self._generate_implementation_timeline(sorted_recommendations)
        
        # Generate remediation summary if service available
        remediation_summary = {}
        if remediation_service:
            remediation_summary = remediation_service.generate_remediation_summary(sorted_recommendations)
        
        return {
            "recommendations": [rec.model_dump() for rec in sorted_recommendations],
            "recommendations_by_priority": recommendations_by_priority,
            "total_recommendations": len(sorted_recommendations),
            "implementation_timeline": implementation_timeline,
            "effort_distribution": self._calculate_effort_distribution(sorted_recommendations),
            "remediation_summary": remediation_summary
        }
    
    def get_section_name(self) -> str:
        return "recommendations"
    
    def _generate_implementation_timeline(self, recommendations: List[Recommendation]) -> Dict[str, List[str]]:
        """Generate implementation timeline based on priority and effort."""
        timeline = {
            "immediate": [],  # Critical, low effort
            "short_term": [],  # High priority or medium effort
            "medium_term": [],  # Medium priority
            "long_term": []  # Low priority or high effort
        }
        
        for rec in recommendations:
            # Handle both Severity enum and string values
            priority = rec.priority
            if hasattr(priority, 'value'):
                priority_str = priority.value.lower()
            else:
                priority_str = str(priority).lower()
            
            if priority_str == "critical" and rec.effort_level == "low":
                timeline["immediate"].append(rec.title)
            elif priority_str in ["critical", "high"] or rec.effort_level == "medium":
                timeline["short_term"].append(rec.title)
            elif priority_str == "medium":
                timeline["medium_term"].append(rec.title)
            else:
                timeline["long_term"].append(rec.title)
        
        return timeline
    
    def _calculate_effort_distribution(self, recommendations: List[Recommendation]) -> Dict[str, int]:
        """Calculate effort distribution."""
        distribution = {"low": 0, "medium": 0, "high": 0}
        for rec in recommendations:
            distribution[rec.effort_level] += 1
        return distribution


class TechnicalDetailsSection(ReportSection):
    """Technical details section generator."""
    
    def generate_content(self, exercise_result: ExerciseResult, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate technical details content."""
        # Timeline analysis
        timeline_analysis = self._analyze_timeline(exercise_result.execution_timeline)
        
        # Module performance
        module_performance = self._analyze_module_performance(exercise_result.execution_timeline)
        
        # Target analysis
        target_analysis = self._analyze_target_coverage(exercise_result)
        
        return {
            "execution_timeline": [step.model_dump() for step in exercise_result.execution_timeline],
            "timeline_analysis": timeline_analysis,
            "module_performance": module_performance,
            "target_analysis": target_analysis,
            "modules_executed": exercise_result.modules_executed,
            "total_execution_steps": len(exercise_result.execution_timeline)
        }
    
    def get_section_name(self) -> str:
        return "technical_details"
    
    def _analyze_timeline(self, timeline: List[ExecutionStep]) -> Dict[str, Any]:
        """Analyze execution timeline."""
        if not timeline:
            return {}
        
        total_duration = sum(step.duration for step in timeline)
        successful_steps = len([step for step in timeline if step.status == "success"])
        failed_steps = len([step for step in timeline if step.status == "failure"])
        
        return {
            "total_duration_seconds": total_duration,
            "total_steps": len(timeline),
            "successful_steps": successful_steps,
            "failed_steps": failed_steps,
            "success_rate": successful_steps / len(timeline) if timeline else 0,
            "average_step_duration": total_duration / len(timeline) if timeline else 0
        }
    
    def _analyze_module_performance(self, timeline: List[ExecutionStep]) -> Dict[str, Any]:
        """Analyze module performance."""
        module_stats = {}
        
        for step in timeline:
            module = step.module_name
            if module not in module_stats:
                module_stats[module] = {
                    "total_steps": 0,
                    "successful_steps": 0,
                    "total_duration": 0.0,
                    "average_duration": 0.0
                }
            
            module_stats[module]["total_steps"] += 1
            module_stats[module]["total_duration"] += step.duration
            
            if step.status == "success":
                module_stats[module]["successful_steps"] += 1
        
        # Calculate averages and success rates
        for module, stats in module_stats.items():
            stats["success_rate"] = stats["successful_steps"] / stats["total_steps"]
            stats["average_duration"] = stats["total_duration"] / stats["total_steps"]
        
        return module_stats
    
    def _analyze_target_coverage(self, exercise_result: ExerciseResult) -> Dict[str, Any]:
        """Analyze target coverage."""
        target_config = exercise_result.target_config
        
        # Count unique assets discovered
        discovered_assets = set()
        for finding in exercise_result.findings:
            discovered_assets.update(finding.affected_assets)
        
        return {
            "target_domain": target_config.domain,
            "ip_ranges_count": len(target_config.ip_ranges),
            "excluded_ips_count": len(target_config.excluded_ips),
            "discovered_assets_count": len(discovered_assets),
            "discovered_assets": list(discovered_assets),
            "coverage_percentage": exercise_result.coverage_percentage
        }


class ReportEngine:
    """Core report generation engine."""
    
    def __init__(self, templates_dir: str = "templates/reports", pdf_config: Optional[PDFConfig] = None):
        """Initialize report engine."""
        self.templates_dir = Path(templates_dir)
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize Jinja2 environment
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            autoescape=select_autoescape(['html', 'xml'])
        )
        
        # Initialize PDF service
        self.pdf_service = PDFReportService(pdf_config)
        
        # Initialize remediation service
        self.remediation_service = RemediationRecommendationService()
        
        # Register section generators
        self.section_generators = {
            "executive_summary": ExecutiveSummarySection(),
            "findings": FindingsSection(),
            "attack_paths": AttackPathsSection(),
            "recommendations": RecommendationsSection(),
            "technical_details": TechnicalDetailsSection()
        }
        
        # Default templates
        self.default_templates = {
            "comprehensive": ReportTemplate(
                name="comprehensive",
                template_path="comprehensive_report.html",
                output_format="html",
                description="完整的安全評估報告",
                variables={},
                sections=["executive_summary", "findings", "attack_paths", "recommendations", "technical_details"],
                localization="zh_TW"
            ),
            "executive": ReportTemplate(
                name="executive",
                template_path="executive_report.html", 
                output_format="html",
                description="管理層摘要報告",
                variables={},
                sections=["executive_summary", "recommendations"],
                localization="zh_TW"
            ),
            "technical": ReportTemplate(
                name="technical",
                template_path="technical_report.html",
                output_format="html", 
                description="技術詳細報告",
                variables={},
                sections=["findings", "attack_paths", "technical_details"],
                localization="zh_TW"
            )
        }
        
        logger.info(f"Report engine initialized with templates directory: {self.templates_dir}")
    
    def generate_report(
        self, 
        exercise_result: ExerciseResult, 
        template_name: str = "comprehensive",
        custom_variables: Optional[Dict[str, Any]] = None,
        output_path: Optional[str] = None,
        output_format: str = "html"
    ) -> Dict[str, Any]:
        """Generate a report from exercise results."""
        try:
            # Get template configuration
            template_config = self.get_template_config(template_name)
            
            # Generate report context
            context = self._build_report_context(
                exercise_result, 
                template_config, 
                custom_variables or {}
            )
            
            # Add remediation service to context for sections that need it
            context["remediation_service"] = self.remediation_service
            
            # Generate content for each section
            section_content = {}
            for section_name in template_config.sections:
                if section_name in self.section_generators:
                    generator = self.section_generators[section_name]
                    section_content[section_name] = generator.generate_content(exercise_result, context)
                else:
                    logger.warning(f"Unknown section: {section_name}")
            
            # Build final report data
            report_data = {
                "metadata": {
                    "template_name": template_name,
                    "generated_at": datetime.now().isoformat(),
                    "exercise_id": exercise_result.exercise_id,
                    "target_name": exercise_result.target_config.name,
                    "report_version": "1.0"
                },
                "context": context,
                "sections": section_content
            }
            
            # Render and save report based on output format
            if output_path:
                if output_format.lower() == "pdf":
                    # Generate PDF directly from report data
                    pdf_path = self.pdf_service.generate_pdf_report(
                        report_data, output_path, template_name
                    )
                    report_data["pdf_path"] = pdf_path
                elif output_format.lower() == "html":
                    # Render HTML template
                    rendered_content = self._render_html_template(template_config, report_data)
                    self._save_report(rendered_content, output_path)
                    report_data["rendered_content"] = rendered_content
                elif output_format.lower() == "pdf_from_html":
                    # Generate PDF from HTML template
                    rendered_content = self._render_html_template(template_config, report_data)
                    pdf_path = output_path.replace('.html', '.pdf') if output_path.endswith('.html') else output_path
                    self.pdf_service.generate_pdf_from_html(rendered_content, pdf_path)
                    report_data["rendered_content"] = rendered_content
                    report_data["pdf_path"] = pdf_path
            
            logger.info(f"Report generated successfully for exercise {exercise_result.exercise_id}")
            return report_data
            
        except Exception as e:
            logger.error(f"Failed to generate report: {str(e)}")
            raise
    
    def get_template_config(self, template_name: str) -> ReportTemplate:
        """Get template configuration."""
        if template_name in self.default_templates:
            return self.default_templates[template_name]
        else:
            raise ValueError(f"Unknown template: {template_name}")
    
    def register_section_generator(self, section_name: str, generator: ReportSection):
        """Register a custom section generator."""
        self.section_generators[section_name] = generator
        logger.info(f"Registered section generator: {section_name}")
    
    def register_template(self, template: ReportTemplate):
        """Register a custom template."""
        self.default_templates[template.name] = template
        logger.info(f"Registered template: {template.name}")
    
    def list_available_templates(self) -> List[str]:
        """List available report templates."""
        return list(self.default_templates.keys())
    
    def list_available_sections(self) -> List[str]:
        """List available report sections."""
        return list(self.section_generators.keys())
    
    def _build_report_context(
        self, 
        exercise_result: ExerciseResult, 
        template_config: ReportTemplate,
        custom_variables: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Build report generation context."""
        context = {
            "exercise_result": exercise_result,
            "template_config": template_config,
            "generation_time": datetime.now(),
            "localization": template_config.localization,
            **template_config.variables,
            **custom_variables
        }
        
        # Add localized strings
        if template_config.localization == "zh_TW":
            context["strings"] = self._get_chinese_strings()
        
        return context
    
    def _render_html_template(self, template_config: ReportTemplate, report_data: Dict[str, Any]) -> str:
        """Render HTML template."""
        try:
            template = self.jinja_env.get_template(template_config.template_path)
            return template.render(**report_data)
        except Exception as e:
            logger.error(f"Failed to render template {template_config.template_path}: {str(e)}")
            # Return basic HTML if template rendering fails
            return self._generate_fallback_html(report_data)
    
    def _generate_fallback_html(self, report_data: Dict[str, Any]) -> str:
        """Generate fallback HTML when template rendering fails."""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>安全評估報告</title>
            <meta charset="utf-8">
        </head>
        <body>
            <h1>安全評估報告</h1>
            <p>報告生成時間: {report_data['metadata']['generated_at']}</p>
            <p>演練ID: {report_data['metadata']['exercise_id']}</p>
            <p>目標: {report_data['metadata']['target_name']}</p>
            <pre>{json.dumps(report_data, indent=2, ensure_ascii=False)}</pre>
        </body>
        </html>
        """
        return html
    
    def _save_report(self, content: str, output_path: str):
        """Save report to file."""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"Report saved to: {output_path}")
    
    def generate_pdf_report(
        self,
        exercise_result: ExerciseResult,
        output_path: str,
        template_name: str = "comprehensive",
        custom_variables: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate PDF report directly."""
        try:
            # Generate report data
            report_data = self.generate_report(
                exercise_result=exercise_result,
                template_name=template_name,
                custom_variables=custom_variables,
                output_format="data_only"
            )
            
            # Generate PDF
            pdf_path = self.pdf_service.generate_pdf_report(
                report_data, output_path, template_name
            )
            
            logger.info(f"PDF report generated: {pdf_path}")
            return pdf_path
            
        except Exception as e:
            logger.error(f"Failed to generate PDF report: {str(e)}")
            raise
    
    def generate_pdf_from_html_template(
        self,
        exercise_result: ExerciseResult,
        output_path: str,
        template_name: str = "comprehensive",
        custom_variables: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate PDF from HTML template."""
        try:
            # Generate HTML content
            report_data = self.generate_report(
                exercise_result=exercise_result,
                template_name=template_name,
                custom_variables=custom_variables,
                output_format="data_only"
            )
            
            # Render HTML template
            template_config = self.get_template_config(template_name)
            html_content = self._render_html_template(template_config, report_data)
            
            # Generate PDF from HTML
            pdf_path = self.pdf_service.generate_pdf_from_html(html_content, output_path)
            
            logger.info(f"PDF report generated from HTML: {pdf_path}")
            return pdf_path
            
        except Exception as e:
            logger.error(f"Failed to generate PDF from HTML: {str(e)}")
            raise
    
    def get_supported_pdf_formats(self) -> List[str]:
        """Get supported PDF report formats."""
        return self.pdf_service.get_supported_formats()
    
    def validate_pdf_configuration(self) -> bool:
        """Validate PDF generation configuration."""
        return self.pdf_service.validate_config()
    
    def _get_chinese_strings(self) -> Dict[str, str]:
        """Get Chinese localization strings."""
        return {
            "report_title": "紅隊演練安全評估報告",
            "executive_summary": "執行摘要",
            "security_findings": "安全發現",
            "attack_paths": "攻擊路徑",
            "recommendations": "修復建議",
            "technical_details": "技術詳情",
            "risk_score": "風險評分",
            "severity": "嚴重程度",
            "critical": "極高",
            "high": "高",
            "medium": "中等",
            "low": "低",
            "info": "資訊",
            "affected_assets": "受影響資產",
            "remediation": "修復方法",
            "implementation_effort": "實作難度",
            "cost_estimate": "成本估計",
            "priority": "優先順序",
            "generated_at": "報告生成時間",
            "target_information": "目標資訊",
            "exercise_duration": "演練時長",
            "success_rate": "成功率",
            "coverage": "覆蓋率"
        }
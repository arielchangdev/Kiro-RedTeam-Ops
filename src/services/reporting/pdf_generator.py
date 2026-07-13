"""
PDF generator service for security assessment reports.
Supports Traditional Chinese and various report formats.
"""
import io
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
from dataclasses import dataclass

# ReportLab imports for PDF generation
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.lib.colors import Color, black, red, orange, yellow, green, blue
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, 
    PageBreak, Image, KeepTogether, NextPageTemplate
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors

# WeasyPrint for HTML to PDF conversion
try:
    from weasyprint import HTML, CSS
    WEASYPRINT_AVAILABLE = True
except (ImportError, OSError) as e:
    WEASYPRINT_AVAILABLE = False
    logging.warning(f"WeasyPrint not available: {e}. HTML to PDF conversion will be limited.")

from src.core.interfaces.data_models import (
    ExerciseResult, SecurityFinding, AttackPath, Recommendation, Severity
)


logger = logging.getLogger(__name__)


@dataclass
class PDFConfig:
    """PDF generation configuration."""
    page_size: tuple = A4
    margin_top: float = 2.5 * cm
    margin_bottom: float = 2.5 * cm
    margin_left: float = 2.0 * cm
    margin_right: float = 2.0 * cm
    font_name: str = "NotoSansCJK"
    font_size: int = 12
    title_font_size: int = 18
    header_font_size: int = 14
    include_watermark: bool = False
    watermark_text: str = "機密文件"
    language: str = "zh_TW"


class ChineseFontManager:
    """Manages Chinese font registration for PDF generation."""
    
    def __init__(self):
        self.fonts_registered = False
        self.available_fonts = {}
    
    def register_chinese_fonts(self):
        """Register Chinese fonts for PDF generation."""
        if self.fonts_registered:
            return
        
        try:
            # Try to register Noto Sans CJK font (commonly available)
            font_paths = [
                "/System/Library/Fonts/PingFang.ttc",  # macOS
                "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",  # Linux
                "C:/Windows/Fonts/msyh.ttc",  # Windows (Microsoft YaHei)
                "C:/Windows/Fonts/simsun.ttc",  # Windows (SimSun)
            ]
            
            font_registered = False
            for font_path in font_paths:
                if Path(font_path).exists():
                    try:
                        pdfmetrics.registerFont(TTFont('NotoSansCJK', font_path))
                        self.available_fonts['NotoSansCJK'] = font_path
                        font_registered = True
                        logger.info(f"Registered Chinese font: {font_path}")
                        break
                    except Exception as e:
                        logger.warning(f"Failed to register font {font_path}: {e}")
                        continue
            
            if not font_registered:
                # Fallback to built-in fonts
                logger.warning("No Chinese fonts found, using built-in fonts")
                self.available_fonts['Helvetica'] = "built-in"
            
            self.fonts_registered = True
            
        except Exception as e:
            logger.error(f"Failed to register Chinese fonts: {e}")
            self.available_fonts['Helvetica'] = "built-in"
            self.fonts_registered = True
    
    def get_font_name(self) -> str:
        """Get the best available font name."""
        if 'NotoSansCJK' in self.available_fonts:
            return 'NotoSansCJK'
        return 'Helvetica'


class PDFStyleManager:
    """Manages PDF styles for different content types."""
    
    def __init__(self, config: PDFConfig, font_manager: ChineseFontManager):
        self.config = config
        self.font_manager = font_manager
        self.styles = self._create_styles()
    
    def _create_styles(self) -> Dict[str, ParagraphStyle]:
        """Create paragraph styles for PDF generation."""
        font_name = self.font_manager.get_font_name()
        
        styles = {
            'Title': ParagraphStyle(
                'Title',
                fontName=font_name,
                fontSize=self.config.title_font_size,
                alignment=TA_CENTER,
                spaceAfter=20,
                textColor=colors.black
            ),
            'Heading1': ParagraphStyle(
                'Heading1',
                fontName=font_name,
                fontSize=self.config.header_font_size,
                alignment=TA_LEFT,
                spaceAfter=12,
                spaceBefore=20,
                textColor=colors.black,
                borderWidth=1,
                borderColor=colors.black,
                borderPadding=5
            ),
            'Heading2': ParagraphStyle(
                'Heading2',
                fontName=font_name,
                fontSize=self.config.font_size + 2,
                alignment=TA_LEFT,
                spaceAfter=8,
                spaceBefore=12,
                textColor=colors.darkblue
            ),
            'Normal': ParagraphStyle(
                'Normal',
                fontName=font_name,
                fontSize=self.config.font_size,
                alignment=TA_LEFT,
                spaceAfter=6,
                leading=self.config.font_size * 1.2
            ),
            'Critical': ParagraphStyle(
                'Critical',
                fontName=font_name,
                fontSize=self.config.font_size,
                alignment=TA_LEFT,
                spaceAfter=6,
                textColor=colors.red,
                backColor=colors.Color(1, 0.9, 0.9)
            ),
            'High': ParagraphStyle(
                'High',
                fontName=font_name,
                fontSize=self.config.font_size,
                alignment=TA_LEFT,
                spaceAfter=6,
                textColor=colors.Color(0.8, 0.2, 0),
                backColor=colors.Color(1, 0.95, 0.9)
            ),
            'Medium': ParagraphStyle(
                'Medium',
                fontName=font_name,
                fontSize=self.config.font_size,
                alignment=TA_LEFT,
                spaceAfter=6,
                textColor=colors.Color(0.8, 0.6, 0),
                backColor=colors.Color(1, 1, 0.9)
            ),
            'Low': ParagraphStyle(
                'Low',
                fontName=font_name,
                fontSize=self.config.font_size,
                alignment=TA_LEFT,
                spaceAfter=6,
                textColor=colors.Color(0, 0.6, 0),
                backColor=colors.Color(0.9, 1, 0.9)
            ),
            'Code': ParagraphStyle(
                'Code',
                fontName='Courier',
                fontSize=self.config.font_size - 1,
                alignment=TA_LEFT,
                spaceAfter=6,
                backColor=colors.Color(0.95, 0.95, 0.95),
                borderWidth=1,
                borderColor=colors.grey,
                borderPadding=5
            )
        }
        
        return styles
    
    def get_severity_style(self, severity: Union[Severity, str]) -> ParagraphStyle:
        """Get style based on severity level."""
        if isinstance(severity, Severity):
            severity_str = severity.value.lower()
        else:
            severity_str = str(severity).lower()
        
        style_map = {
            'critical': 'Critical',
            'high': 'High', 
            'medium': 'Medium',
            'low': 'Low',
            'info': 'Normal'
        }
        
        style_name = style_map.get(severity_str, 'Normal')
        return self.styles[style_name]


class PDFGenerator:
    """Main PDF generator class."""
    
    def __init__(self, config: Optional[PDFConfig] = None):
        """Initialize PDF generator."""
        self.config = config or PDFConfig()
        self.font_manager = ChineseFontManager()
        self.font_manager.register_chinese_fonts()
        self.style_manager = PDFStyleManager(self.config, self.font_manager)
        
        # Chinese strings for localization
        self.strings = self._get_chinese_strings()
        
        logger.info("PDF generator initialized")
    
    def generate_pdf_from_report_data(
        self, 
        report_data: Dict[str, Any], 
        output_path: str,
        template_type: str = "comprehensive"
    ) -> str:
        """Generate PDF from report data."""
        try:
            # Create PDF document
            doc = SimpleDocTemplate(
                output_path,
                pagesize=self.config.page_size,
                topMargin=self.config.margin_top,
                bottomMargin=self.config.margin_bottom,
                leftMargin=self.config.margin_left,
                rightMargin=self.config.margin_right
            )
            
            # Build PDF content
            story = []
            
            # Add title page
            story.extend(self._create_title_page(report_data))
            story.append(PageBreak())
            
            # Add table of contents
            story.extend(self._create_table_of_contents(report_data, template_type))
            story.append(PageBreak())
            
            # Add report sections based on template type
            if template_type == "comprehensive":
                story.extend(self._create_comprehensive_content(report_data))
            elif template_type == "executive":
                story.extend(self._create_executive_content(report_data))
            elif template_type == "technical":
                story.extend(self._create_technical_content(report_data))
            
            # Build PDF
            doc.build(story)
            
            logger.info(f"PDF report generated successfully: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to generate PDF: {str(e)}")
            raise
    
    def generate_pdf_from_html(self, html_content: str, output_path: str) -> str:
        """Generate PDF from HTML content using WeasyPrint."""
        if not WEASYPRINT_AVAILABLE:
            raise RuntimeError("WeasyPrint is not available for HTML to PDF conversion")
        
        try:
            # Create CSS for Chinese font support
            css_content = """
            @page {
                size: A4;
                margin: 2.5cm 2cm;
            }
            body {
                font-family: "Microsoft YaHei", "SimSun", "Noto Sans CJK SC", sans-serif;
                font-size: 12pt;
                line-height: 1.4;
            }
            h1, h2, h3 {
                color: #333;
                page-break-after: avoid;
            }
            .critical { color: #d32f2f; background-color: #ffebee; }
            .high { color: #f57c00; background-color: #fff3e0; }
            .medium { color: #fbc02d; background-color: #fffde7; }
            .low { color: #388e3c; background-color: #e8f5e8; }
            table { border-collapse: collapse; width: 100%; }
            th, td { border: 1px solid #ddd; padding: 8px; }
            th { background-color: #f5f5f5; }
            """
            
            # Generate PDF
            HTML(string=html_content).write_pdf(
                output_path,
                stylesheets=[CSS(string=css_content)]
            )
            
            logger.info(f"PDF generated from HTML: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to generate PDF from HTML: {str(e)}")
            raise
    
    def _create_title_page(self, report_data: Dict[str, Any]) -> List:
        """Create title page content."""
        story = []
        styles = self.style_manager.styles
        
        # Main title
        title = Paragraph(self.strings["report_title"], styles['Title'])
        story.append(title)
        story.append(Spacer(1, 0.5 * inch))
        
        # Metadata table
        metadata = report_data.get('metadata', {})
        target_name = metadata.get('target_name', 'Unknown')
        generated_at = metadata.get('generated_at', datetime.now().isoformat())
        exercise_id = metadata.get('exercise_id', 'Unknown')
        
        info_data = [
            [self.strings["target_information"], target_name],
            [self.strings["exercise_id"], exercise_id],
            [self.strings["generated_at"], generated_at[:19].replace('T', ' ')],
            ["報告版本", metadata.get('report_version', '1.0')]
        ]
        
        info_table = Table(info_data, colWidths=[3*inch, 4*inch])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), self.font_manager.get_font_name()),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(info_table)
        story.append(Spacer(1, 1 * inch))
        
        # Disclaimer
        disclaimer = Paragraph(
            "本報告包含機密資訊，僅供授權人員查閱。未經許可不得複製或分發。",
            styles['Normal']
        )
        story.append(disclaimer)
        
        return story
    
    def _create_table_of_contents(self, report_data: Dict[str, Any], template_type: str) -> List:
        """Create table of contents."""
        story = []
        styles = self.style_manager.styles
        
        # TOC title
        toc_title = Paragraph("目錄", styles['Heading1'])
        story.append(toc_title)
        story.append(Spacer(1, 0.3 * inch))
        
        # TOC entries based on template type
        toc_entries = []
        if template_type == "comprehensive":
            toc_entries = [
                "1. 執行摘要",
                "2. 安全發現",
                "3. 攻擊路徑分析",
                "4. 修復建議",
                "5. 技術詳情"
            ]
        elif template_type == "executive":
            toc_entries = [
                "1. 執行摘要",
                "2. 修復建議"
            ]
        elif template_type == "technical":
            toc_entries = [
                "1. 安全發現",
                "2. 攻擊路徑分析", 
                "3. 技術詳情"
            ]
        
        for entry in toc_entries:
            toc_item = Paragraph(entry, styles['Normal'])
            story.append(toc_item)
            story.append(Spacer(1, 6))
        
        return story
    
    def _create_comprehensive_content(self, report_data: Dict[str, Any]) -> List:
        """Create comprehensive report content."""
        story = []
        sections = report_data.get('sections', {})
        
        # Executive Summary
        if 'executive_summary' in sections:
            story.extend(self._create_executive_summary_section(sections['executive_summary']))
            story.append(PageBreak())
        
        # Security Findings
        if 'findings' in sections:
            story.extend(self._create_findings_section(sections['findings']))
            story.append(PageBreak())
        
        # Attack Paths
        if 'attack_paths' in sections:
            story.extend(self._create_attack_paths_section(sections['attack_paths']))
            story.append(PageBreak())
        
        # Recommendations
        if 'recommendations' in sections:
            story.extend(self._create_recommendations_section(sections['recommendations']))
            story.append(PageBreak())
        
        # Technical Details
        if 'technical_details' in sections:
            story.extend(self._create_technical_details_section(sections['technical_details']))
        
        return story
    
    def _create_executive_content(self, report_data: Dict[str, Any]) -> List:
        """Create executive report content."""
        story = []
        sections = report_data.get('sections', {})
        
        if 'executive_summary' in sections:
            story.extend(self._create_executive_summary_section(sections['executive_summary']))
            story.append(PageBreak())
        
        if 'recommendations' in sections:
            story.extend(self._create_recommendations_section(sections['recommendations']))
        
        return story
    
    def _create_technical_content(self, report_data: Dict[str, Any]) -> List:
        """Create technical report content."""
        story = []
        sections = report_data.get('sections', {})
        
        if 'findings' in sections:
            story.extend(self._create_findings_section(sections['findings']))
            story.append(PageBreak())
        
        if 'attack_paths' in sections:
            story.extend(self._create_attack_paths_section(sections['attack_paths']))
            story.append(PageBreak())
        
        if 'technical_details' in sections:
            story.extend(self._create_technical_details_section(sections['technical_details']))
        
        return story
    
    def _create_executive_summary_section(self, section_data: Dict[str, Any]) -> List:
        """Create executive summary section."""
        story = []
        styles = self.style_manager.styles
        
        # Section title
        title = Paragraph("1. 執行摘要", styles['Heading1'])
        story.append(title)
        
        # Key metrics
        key_metrics = section_data.get('key_metrics', {})
        
        metrics_data = [
            ["項目", "數值"],
            ["總發現數量", str(key_metrics.get('total_findings', 0))],
            ["高危發現數量", str(key_metrics.get('critical_high_findings', 0))],
            ["風險評分", f"{key_metrics.get('risk_score', 0):.1f}/10"],
            ["成功率", f"{key_metrics.get('success_rate_percentage', 0):.1f}%"],
            ["覆蓋率", f"{key_metrics.get('coverage_percentage', 0):.1f}%"]
        ]
        
        metrics_table = Table(metrics_data, colWidths=[3*inch, 2*inch])
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), self.font_manager.get_font_name()),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(metrics_table)
        story.append(Spacer(1, 0.3 * inch))
        
        # Risk level
        risk_level = section_data.get('risk_level', '未知')
        risk_para = Paragraph(f"整體風險等級: {risk_level}", styles['Heading2'])
        story.append(risk_para)
        
        return story
    
    def _create_findings_section(self, section_data: Dict[str, Any]) -> List:
        """Create security findings section."""
        story = []
        styles = self.style_manager.styles
        
        # Section title
        title = Paragraph("安全發現", styles['Heading1'])
        story.append(title)
        
        # Findings by severity
        findings_by_severity = section_data.get('findings_by_severity', {})
        
        for severity, findings in findings_by_severity.items():
            if not findings:
                continue
                
            # Severity header
            severity_title = Paragraph(f"{self._get_severity_chinese(severity)} ({len(findings)}項)", styles['Heading2'])
            story.append(severity_title)
            
            # Findings list
            for finding in findings:
                finding_content = self._create_finding_content(finding, severity)
                story.extend(finding_content)
                story.append(Spacer(1, 0.2 * inch))
        
        return story
    
    def _create_finding_content(self, finding: Dict[str, Any], severity: str) -> List:
        """Create content for a single finding."""
        story = []
        styles = self.style_manager.styles
        severity_style = self.style_manager.get_severity_style(severity)
        
        # Finding title
        title = Paragraph(finding.get('title', 'Unknown Finding'), severity_style)
        story.append(title)
        
        # Finding details
        details = [
            f"CVSS評分: {finding.get('cvss_score', 'N/A')}",
            f"受影響資產: {len(finding.get('affected_assets', []))}個",
            f"發現時間: {finding.get('discovered_at', 'Unknown')}"
        ]
        
        for detail in details:
            detail_para = Paragraph(detail, styles['Normal'])
            story.append(detail_para)
        
        # Description
        if finding.get('description'):
            desc_para = Paragraph(f"描述: {finding['description']}", styles['Normal'])
            story.append(desc_para)
        
        # Remediation
        if finding.get('remediation'):
            remediation_para = Paragraph(f"修復建議: {finding['remediation']}", styles['Normal'])
            story.append(remediation_para)
        
        return story
    
    def _create_attack_paths_section(self, section_data: Dict[str, Any]) -> List:
        """Create attack paths section."""
        story = []
        styles = self.style_manager.styles
        
        # Section title
        title = Paragraph("攻擊路徑分析", styles['Heading1'])
        story.append(title)
        
        # Attack paths summary
        total_paths = section_data.get('total_paths', 0)
        high_prob_paths = section_data.get('high_probability_paths', 0)
        
        summary_para = Paragraph(
            f"發現 {total_paths} 條攻擊路徑，其中 {high_prob_paths} 條為高成功率路徑。",
            styles['Normal']
        )
        story.append(summary_para)
        story.append(Spacer(1, 0.2 * inch))
        
        # Attack paths details
        path_summaries = section_data.get('path_summaries', [])
        for i, path in enumerate(path_summaries, 1):
            path_title = Paragraph(f"路徑 {i}: {path.get('name', 'Unknown Path')}", styles['Heading2'])
            story.append(path_title)
            
            path_details = [
                f"步驟數量: {path.get('steps_count', 0)}",
                f"成功機率: {path.get('success_probability_percentage', 0)}%",
                f"影響等級: {path.get('impact_level', 'Unknown')}",
                f"所需權限: {path.get('required_privileges', 'Unknown')}"
            ]
            
            for detail in path_details:
                detail_para = Paragraph(detail, styles['Normal'])
                story.append(detail_para)
            
            story.append(Spacer(1, 0.2 * inch))
        
        return story
    
    def _create_recommendations_section(self, section_data: Dict[str, Any]) -> List:
        """Create recommendations section."""
        story = []
        styles = self.style_manager.styles
        
        # Section title
        title = Paragraph("修復建議", styles['Heading1'])
        story.append(title)
        
        # Implementation timeline
        timeline = section_data.get('implementation_timeline', {})
        
        timeline_data = [
            ["時程", "建議項目"],
            ["立即執行", str(len(timeline.get('immediate', [])))],
            ["短期 (1-3個月)", str(len(timeline.get('short_term', [])))],
            ["中期 (3-6個月)", str(len(timeline.get('medium_term', [])))],
            ["長期 (6個月以上)", str(len(timeline.get('long_term', [])))]
        ]
        
        timeline_table = Table(timeline_data, colWidths=[2*inch, 3*inch])
        timeline_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), self.font_manager.get_font_name()),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(timeline_table)
        story.append(Spacer(1, 0.3 * inch))
        
        # Detailed recommendations
        recommendations = section_data.get('recommendations', [])
        for i, rec in enumerate(recommendations[:10], 1):  # Limit to top 10
            rec_title = Paragraph(f"建議 {i}: {rec.get('title', 'Unknown')}", styles['Heading2'])
            story.append(rec_title)
            
            rec_details = [
                f"優先順序: {rec.get('priority', 'Unknown')}",
                f"實作難度: {rec.get('effort_level', 'Unknown')}",
                f"預估成本: {rec.get('cost_estimate', 'Unknown')}"
            ]
            
            for detail in rec_details:
                detail_para = Paragraph(detail, styles['Normal'])
                story.append(detail_para)
            
            if rec.get('description'):
                desc_para = Paragraph(f"說明: {rec['description']}", styles['Normal'])
                story.append(desc_para)
            
            story.append(Spacer(1, 0.2 * inch))
        
        return story
    
    def _create_technical_details_section(self, section_data: Dict[str, Any]) -> List:
        """Create technical details section."""
        story = []
        styles = self.style_manager.styles
        
        # Section title
        title = Paragraph("技術詳情", styles['Heading1'])
        story.append(title)
        
        # Timeline analysis
        timeline_analysis = section_data.get('timeline_analysis', {})
        
        analysis_data = [
            ["項目", "數值"],
            ["總執行時間", f"{timeline_analysis.get('total_duration_seconds', 0):.1f} 秒"],
            ["總步驟數", str(timeline_analysis.get('total_steps', 0))],
            ["成功步驟", str(timeline_analysis.get('successful_steps', 0))],
            ["失敗步驟", str(timeline_analysis.get('failed_steps', 0))],
            ["成功率", f"{timeline_analysis.get('success_rate', 0)*100:.1f}%"]
        ]
        
        analysis_table = Table(analysis_data, colWidths=[3*inch, 2*inch])
        analysis_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), self.font_manager.get_font_name()),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(analysis_table)
        story.append(Spacer(1, 0.3 * inch))
        
        # Module performance
        module_performance = section_data.get('module_performance', {})
        if module_performance:
            perf_title = Paragraph("模組效能分析", styles['Heading2'])
            story.append(perf_title)
            
            for module, stats in module_performance.items():
                module_para = Paragraph(
                    f"{module}: 成功率 {stats.get('success_rate', 0)*100:.1f}%, "
                    f"平均執行時間 {stats.get('average_duration', 0):.1f}秒",
                    styles['Normal']
                )
                story.append(module_para)
        
        return story
    
    def _get_severity_chinese(self, severity: str) -> str:
        """Get Chinese translation for severity."""
        severity_map = {
            'critical': '極高風險',
            'high': '高風險',
            'medium': '中等風險', 
            'low': '低風險',
            'info': '資訊'
        }
        return severity_map.get(severity.lower(), severity)
    
    def _get_chinese_strings(self) -> Dict[str, str]:
        """Get Chinese localization strings."""
        return {
            "report_title": "紅隊演練安全評估報告",
            "executive_summary": "執行摘要",
            "security_findings": "安全發現",
            "attack_paths": "攻擊路徑",
            "recommendations": "修復建議",
            "technical_details": "技術詳情",
            "target_information": "目標資訊",
            "exercise_id": "演練編號",
            "generated_at": "報告生成時間",
            "risk_score": "風險評分",
            "severity": "嚴重程度",
            "affected_assets": "受影響資產",
            "remediation": "修復方法"
        }


class PDFReportService:
    """Service class for PDF report generation."""
    
    def __init__(self, config: Optional[PDFConfig] = None):
        """Initialize PDF report service."""
        self.pdf_generator = PDFGenerator(config)
        logger.info("PDF report service initialized")
    
    def generate_pdf_report(
        self,
        report_data: Dict[str, Any],
        output_path: str,
        template_type: str = "comprehensive"
    ) -> str:
        """Generate PDF report from report data."""
        return self.pdf_generator.generate_pdf_from_report_data(
            report_data, output_path, template_type
        )
    
    def generate_pdf_from_html(self, html_content: str, output_path: str) -> str:
        """Generate PDF from HTML content."""
        return self.pdf_generator.generate_pdf_from_html(html_content, output_path)
    
    def get_supported_formats(self) -> List[str]:
        """Get list of supported PDF formats."""
        return ["comprehensive", "executive", "technical"]
    
    def validate_config(self) -> bool:
        """Validate PDF generation configuration."""
        try:
            # Test font availability
            self.pdf_generator.font_manager.register_chinese_fonts()
            return True
        except Exception as e:
            logger.error(f"PDF configuration validation failed: {e}")
            return False
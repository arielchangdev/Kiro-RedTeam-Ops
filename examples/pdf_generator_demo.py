#!/usr/bin/env python3
"""
PDF Generator Demo Script

This script demonstrates the PDF generation capabilities of the red team automation system.
It shows how to generate PDF reports with Traditional Chinese support.
"""
import sys
import os
from pathlib import Path
from datetime import datetime, timedelta
import tempfile

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.services.reporting.pdf_generator import PDFReportService, PDFConfig
from src.services.reporting.report_engine import ReportEngine
from src.core.interfaces.data_models import (
    ExerciseResult, SecurityFinding, AttackPath, Recommendation,
    Severity, TargetConfig, ExecutionStep, FindingType
)


def create_sample_exercise_result() -> ExerciseResult:
    """Create a comprehensive sample exercise result for demonstration."""
    
    # Create target configuration
    target_config = TargetConfig(
        id="demo-target-001",
        name="示範目標系統 (台灣中小企業)",
        domain="demo-company.com.tw",
        ip_ranges=["192.168.1.0/24", "10.0.0.0/16"],
        excluded_ips=["192.168.1.1", "192.168.1.254"],
        authorized_by="資安部門主管 王小明",
        authorization_document="授權書-2024-001.pdf",
        test_scope={
            "web_applications": True,
            "network_infrastructure": True,
            "email_systems": True,
            "database_systems": True
        },
        created_at=datetime.now() - timedelta(days=1),
        updated_at=datetime.now()
    )
    
    # Create security findings
    findings = [
        SecurityFinding(
            id="finding-001",
            title="嚴重SQL注入漏洞 - 客戶資料庫",
            description="在客戶管理系統的登入頁面發現嚴重的SQL注入漏洞，攻擊者可以繞過身份驗證並存取敏感的客戶資料。此漏洞可能導致大量個人資料外洩，違反個人資料保護法。",
            severity=Severity.CRITICAL,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=9.8,
            affected_assets=["web-server-01.demo-company.com.tw", "db-server-01.internal"],
            exploit_proof="POST /login.php HTTP/1.1\nusername=admin' OR 1=1 --&password=anything",
            remediation="1. 立即使用參數化查詢重寫所有SQL語句\n2. 實施輸入驗證和清理\n3. 啟用Web應用程式防火牆\n4. 定期進行程式碼安全審查",
            references=["CWE-89", "OWASP-A03-2021"],
            module_source="web_vulnerability_scanner",
            discovered_at=datetime.now() - timedelta(hours=8)
        ),
        SecurityFinding(
            id="finding-002", 
            title="未加密的管理員密碼傳輸",
            description="管理員登入系統使用HTTP協定傳輸密碼，未使用SSL/TLS加密。攻擊者可以透過網路監聽截取管理員憑證。",
            severity=Severity.HIGH,
            finding_type=FindingType.MISCONFIGURATION,
            cvss_score=7.5,
            affected_assets=["admin-portal.demo-company.com.tw"],
            exploit_proof="Wireshark capture showing plaintext password transmission",
            remediation="1. 強制所有管理介面使用HTTPS\n2. 實施HTTP Strict Transport Security (HSTS)\n3. 更新所有管理員密碼",
            references=["CWE-319", "OWASP-A02-2021"],
            module_source="network_scanner",
            discovered_at=datetime.now() - timedelta(hours=6)
        ),
        SecurityFinding(
            id="finding-003",
            title="過期的作業系統和軟體版本",
            description="發現多台伺服器運行過期的Windows Server 2012和未更新的Apache版本，存在已知的安全漏洞。",
            severity=Severity.MEDIUM,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=6.1,
            affected_assets=["file-server-01", "web-server-02", "backup-server-01"],
            exploit_proof="Nmap scan results showing outdated service versions",
            remediation="1. 立即安裝所有安全更新\n2. 建立定期更新排程\n3. 實施漏洞管理程序",
            references=["CVE-2023-1234", "CVE-2023-5678"],
            module_source="vulnerability_scanner",
            discovered_at=datetime.now() - timedelta(hours=4)
        ),
        SecurityFinding(
            id="finding-004",
            title="弱密碼政策",
            description="系統允許使用簡單密碼，發現多個帳戶使用常見密碼如'123456'、'password'等。",
            severity=Severity.LOW,
            finding_type=FindingType.WEAK_CREDENTIAL,
            cvss_score=3.1,
            affected_assets=["domain-controller-01", "user-accounts"],
            exploit_proof="Password cracking results showing 15% of accounts compromised",
            remediation="1. 實施強密碼政策\n2. 強制定期更換密碼\n3. 啟用帳戶鎖定機制\n4. 考慮實施多因子認證",
            references=["CWE-521"],
            module_source="password_auditor",
            discovered_at=datetime.now() - timedelta(hours=2)
        )
    ]
    
    # Create attack paths
    attack_paths = [
        AttackPath(
            id="path-001",
            name="網頁應用程式到資料庫的攻擊路徑",
            description="攻擊者透過SQL注入漏洞獲得初始存取權限，然後橫向移動到資料庫伺服器，最終獲得敏感客戶資料的完整存取權限。",
            steps=[
                {"action": "scan_website", "description": "掃描目標網站尋找漏洞"},
                {"action": "exploit_sqli", "description": "利用SQL注入漏洞繞過登入驗證"},
                {"action": "upload_webshell", "description": "透過Web Shell上傳獲得伺服器存取權限"},
                {"action": "internal_recon", "description": "進行內網偵察發現資料庫伺服器"},
                {"action": "lateral_movement", "description": "利用共享憑證橫向移動到資料庫"},
                {"action": "privilege_escalation", "description": "提升權限獲得資料庫管理員存取權限"},
                {"action": "data_exfiltration", "description": "外洩客戶敏感資料"}
            ],
            success_probability=0.85,
            impact_level=Severity.CRITICAL,
            required_privileges="無需初始權限",
            detection_difficulty="低 - 容易被WAF和IDS檢測"
        ),
        AttackPath(
            id="path-002",
            name="網路層攻擊路徑",
            description="攻擊者透過網路掃描發現開放服務，利用未修補的漏洞獲得系統存取權限。",
            steps=[
                {"action": "network_scan", "description": "網路掃描發現開放端口和服務"},
                {"action": "version_detection", "description": "識別過期軟體版本"},
                {"action": "exploit_search", "description": "搜尋對應的公開漏洞利用程式"},
                {"action": "remote_code_execution", "description": "執行遠端程式碼執行攻擊"},
                {"action": "establish_persistence", "description": "建立持久化後門"},
                {"action": "privilege_escalation", "description": "進行權限提升"}
            ],
            success_probability=0.65,
            impact_level=Severity.HIGH,
            required_privileges="網路存取權限",
            detection_difficulty="中等 - 可能被網路監控檢測"
        )
    ]
    
    # Create recommendations
    recommendations = [
        Recommendation(
            id="rec-001",
            title="立即修復SQL注入漏洞",
            description="這是最高優先級的安全問題，必須立即處理以防止資料外洩。建議暫時關閉受影響的系統直到修復完成。",
            priority=Severity.CRITICAL,
            effort_level="medium",
            cost_estimate="medium",
            implementation_steps=[
                "1. 立即備份現有資料庫",
                "2. 暫時關閉受影響的Web應用程式",
                "3. 審查並重寫所有SQL查詢使用參數化語句",
                "4. 實施輸入驗證和清理機制",
                "5. 部署Web應用程式防火牆",
                "6. 進行滲透測試驗證修復效果",
                "7. 恢復服務並持續監控"
            ],
            expected_outcome="完全消除SQL注入風險，保護客戶資料安全"
        ),
        Recommendation(
            id="rec-002",
            title="實施全面的SSL/TLS加密",
            description="確保所有敏感資料傳輸都經過加密保護，特別是管理介面和用戶登入頁面。",
            priority=Severity.HIGH,
            effort_level="low",
            cost_estimate="low",
            implementation_steps=[
                "1. 購買或申請SSL憑證",
                "2. 在所有Web伺服器上安裝SSL憑證",
                "3. 設定強制HTTPS重定向",
                "4. 實施HSTS標頭",
                "5. 測試所有應用程式功能",
                "6. 更新所有內部連結使用HTTPS"
            ],
            expected_outcome="保護所有資料傳輸，防止中間人攻擊"
        ),
        Recommendation(
            id="rec-003",
            title="建立系統更新管理程序",
            description="建立定期的系統更新和漏洞管理流程，確保所有系統保持最新的安全修補程式。",
            priority=Severity.MEDIUM,
            effort_level="high",
            cost_estimate="high",
            implementation_steps=[
                "1. 盤點所有系統和軟體版本",
                "2. 建立更新測試環境",
                "3. 制定更新排程和程序",
                "4. 實施自動化更新工具",
                "5. 建立漏洞監控機制",
                "6. 培訓IT人員相關程序"
            ],
            expected_outcome="降低因未修補漏洞導致的安全風險"
        ),
        Recommendation(
            id="rec-004",
            title="強化身份認證機制",
            description="實施強密碼政策和多因子認證，提升帳戶安全性。",
            priority=Severity.MEDIUM,
            effort_level="medium",
            cost_estimate="medium",
            implementation_steps=[
                "1. 制定並實施強密碼政策",
                "2. 強制所有用戶更新密碼",
                "3. 部署多因子認證系統",
                "4. 實施帳戶鎖定機制",
                "5. 建立密碼定期更換提醒",
                "6. 提供用戶安全意識培訓"
            ],
            expected_outcome="大幅降低帳戶被破解的風險"
        )
    ]
    
    # Create execution timeline
    execution_timeline = [
        ExecutionStep(
            step_id="step-001",
            module_name="reconnaissance",
            action="domain_enumeration",
            target="demo-company.com.tw",
            duration=900.0,
            status="success",
            result_summary="Found 15 subdomains and identified 8 services",
            details={"subdomains_found": 15, "services_identified": 8}
        ),
        ExecutionStep(
            step_id="step-002",
            module_name="reconnaissance",
            action="port_scanning",
            target="192.168.1.0/24",
            duration=1800.0,
            status="success",
            result_summary="Scanned 256 hosts, found 5 open ports",
            details={"open_ports": [22, 80, 443, 3389, 1433], "hosts_scanned": 256}
        ),
        ExecutionStep(
            step_id="step-003",
            module_name="vulnerability_scanner",
            action="web_application_scan",
            target="https://demo-company.com.tw",
            duration=7200.0,
            status="success",
            result_summary="Scanned 150 pages, found 4 vulnerabilities",
            details={"vulnerabilities_found": 4, "pages_scanned": 150}
        ),
        ExecutionStep(
            step_id="step-004",
            module_name="exploitation",
            action="sql_injection_exploit",
            target="login.php",
            duration=1800.0,
            status="success",
            result_summary="Successfully exploited SQL injection, gained access",
            details={"access_gained": True, "data_extracted": "user_credentials"}
        ),
        ExecutionStep(
            step_id="step-005",
            module_name="post_exploitation",
            action="privilege_escalation",
            target="web-server-01",
            duration=1800.0,
            status="success",
            result_summary="Escalated to admin privileges, established persistence",
            details={"admin_access": True, "persistence_established": True}
        )
    ]
    
    # Create exercise result
    exercise_result = ExerciseResult(
        exercise_id="demo-exercise-2024-001",
        target_config=target_config,
        execution_timeline=execution_timeline,
        findings=findings,
        attack_paths=attack_paths,
        recommendations=recommendations,
        risk_score=7.8,
        status="completed",
        modules_executed=[
            "reconnaissance", "vulnerability_scanner", 
            "exploitation", "post_exploitation", "reporting"
        ],
        coverage_percentage=87.5,
        success_rate=0.92,
        created_at=datetime.now() - timedelta(days=1),
        updated_at=datetime.now()
    )
    
    return exercise_result


def demo_pdf_generation():
    """Demonstrate PDF generation capabilities."""
    print("🔴 紅隊演練自動化系統 - PDF報告生成示範")
    print("=" * 60)
    
    # Create sample data
    print("📊 建立示範資料...")
    exercise_result = create_sample_exercise_result()
    print(f"✅ 已建立演練結果: {exercise_result.exercise_id}")
    print(f"   目標: {exercise_result.target_config.name}")
    print(f"   發現: {len(exercise_result.findings)} 個安全問題")
    print(f"   攻擊路徑: {len(exercise_result.attack_paths)} 條")
    print(f"   建議: {len(exercise_result.recommendations)} 項")
    print()
    
    # Test PDF configuration
    print("🔧 測試PDF設定...")
    pdf_config = PDFConfig(
        font_size=12,
        title_font_size=18,
        language="zh_TW",
        include_watermark=True,
        watermark_text="示範報告"
    )
    
    pdf_service = PDFReportService(pdf_config)
    config_valid = pdf_service.validate_config()
    print(f"✅ PDF設定驗證: {'通過' if config_valid else '失敗'}")
    
    supported_formats = pdf_service.get_supported_formats()
    print(f"📋 支援的報告格式: {', '.join(supported_formats)}")
    print()
    
    # Initialize report engine with PDF support
    print("🏗️  初始化報告引擎...")
    report_engine = ReportEngine(pdf_config=pdf_config)
    print("✅ 報告引擎已初始化")
    print()
    
    # Generate different types of PDF reports
    output_dir = Path("demo_reports")
    output_dir.mkdir(exist_ok=True)
    
    report_types = [
        ("comprehensive", "完整報告"),
        ("executive", "管理層報告"),
        ("technical", "技術報告")
    ]
    
    generated_reports = []
    
    for report_type, description in report_types:
        print(f"📄 生成{description} ({report_type})...")
        
        try:
            # Generate PDF report
            pdf_path = output_dir / f"demo_{report_type}_report.pdf"
            result_path = report_engine.generate_pdf_report(
                exercise_result=exercise_result,
                output_path=str(pdf_path),
                template_name=report_type
            )
            
            print(f"✅ {description}已生成: {result_path}")
            generated_reports.append((description, result_path))
            
            # Check file size
            if Path(result_path).exists():
                file_size = Path(result_path).stat().st_size
                print(f"   檔案大小: {file_size:,} bytes")
            
        except Exception as e:
            print(f"❌ 生成{description}失敗: {str(e)}")
        
        print()
    
    # Test HTML to PDF conversion
    print("🌐 測試HTML轉PDF功能...")
    try:
        html_pdf_path = output_dir / "demo_html_to_pdf_report.pdf"
        result_path = report_engine.generate_pdf_from_html_template(
            exercise_result=exercise_result,
            output_path=str(html_pdf_path),
            template_name="comprehensive"
        )
        
        print(f"✅ HTML轉PDF報告已生成: {result_path}")
        generated_reports.append(("HTML轉PDF報告", result_path))
        
        if Path(result_path).exists():
            file_size = Path(result_path).stat().st_size
            print(f"   檔案大小: {file_size:,} bytes")
            
    except Exception as e:
        print(f"❌ HTML轉PDF失敗: {str(e)}")
    
    print()
    
    # Summary
    print("📋 生成報告摘要:")
    print("-" * 40)
    for description, path in generated_reports:
        status = "✅" if Path(path).exists() else "❌"
        print(f"{status} {description}: {path}")
    
    print()
    print("🎉 PDF報告生成示範完成！")
    print(f"📁 所有報告已儲存至: {output_dir.absolute()}")
    
    # Display sample content info
    print("\n📊 報告內容摘要:")
    print(f"   風險評分: {exercise_result.risk_score}/10")
    print(f"   成功率: {exercise_result.success_rate*100:.1f}%")
    print(f"   覆蓋率: {exercise_result.coverage_percentage:.1f}%")
    print(f"   執行時長: {sum(step.duration for step in exercise_result.execution_timeline)/3600:.1f} 小時")
    
    return generated_reports


def demo_direct_pdf_generation():
    """Demonstrate direct PDF generation without report engine."""
    print("\n" + "=" * 60)
    print("🔧 直接PDF生成示範 (不透過報告引擎)")
    print("=" * 60)
    
    # Create sample report data
    sample_report_data = {
        'metadata': {
            'template_name': 'comprehensive',
            'generated_at': datetime.now().isoformat(),
            'exercise_id': 'direct-demo-001',
            'target_name': '直接生成示範目標',
            'report_version': '1.0'
        },
        'sections': {
            'executive_summary': {
                'key_metrics': {
                    'total_findings': 5,
                    'critical_high_findings': 2,
                    'risk_score': 8.2,
                    'success_rate_percentage': 88.0,
                    'coverage_percentage': 92.0
                },
                'risk_level': '極高風險'
            },
            'findings': {
                'findings_by_severity': {
                    'critical': [
                        {
                            'id': 'direct-finding-001',
                            'title': '遠端程式碼執行漏洞',
                            'description': '發現可被遠端利用的程式碼執行漏洞',
                            'cvss_score': 9.9,
                            'affected_assets': ['critical-server-01'],
                            'discovered_at': datetime.now().isoformat(),
                            'remediation': '立即安裝安全修補程式'
                        }
                    ],
                    'high': [
                        {
                            'id': 'direct-finding-002',
                            'title': '權限提升漏洞',
                            'description': '本地使用者可提升至管理員權限',
                            'cvss_score': 7.8,
                            'affected_assets': ['workstation-group'],
                            'discovered_at': datetime.now().isoformat(),
                            'remediation': '更新作業系統並限制使用者權限'
                        }
                    ],
                    'medium': [],
                    'low': []
                },
                'total_findings': 2
            }
        }
    }
    
    # Test direct PDF generation
    print("📄 直接生成PDF報告...")
    
    try:
        pdf_service = PDFReportService()
        output_path = "demo_reports/direct_generation_demo.pdf"
        
        result_path = pdf_service.generate_pdf_report(
            sample_report_data,
            output_path,
            "comprehensive"
        )
        
        print(f"✅ 直接PDF生成成功: {result_path}")
        
        if Path(result_path).exists():
            file_size = Path(result_path).stat().st_size
            print(f"   檔案大小: {file_size:,} bytes")
        
    except Exception as e:
        print(f"❌ 直接PDF生成失敗: {str(e)}")
    
    print("🎉 直接PDF生成示範完成！")


if __name__ == "__main__":
    try:
        # Run main demo
        generated_reports = demo_pdf_generation()
        
        # Run direct generation demo
        demo_direct_pdf_generation()
        
        print("\n" + "=" * 60)
        print("✨ 所有PDF生成示範已完成！")
        print("📚 功能特色:")
        print("   • 支援繁體中文字型和格式")
        print("   • 多種報告模板 (完整/管理層/技術)")
        print("   • HTML轉PDF功能")
        print("   • 可自訂PDF設定")
        print("   • 完整的錯誤處理")
        print("   • 台灣本地化內容")
        
    except KeyboardInterrupt:
        print("\n⏹️  示範已中斷")
    except Exception as e:
        print(f"\n❌ 示範執行錯誤: {str(e)}")
        import traceback
        traceback.print_exc()
#!/usr/bin/env python3
"""
Demo script for the remediation recommendation service.
Demonstrates vulnerability-based remediation recommendation generation with Taiwan localization.
"""
import sys
import os
from pathlib import Path
from datetime import datetime
import json

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.services.reporting.remediation_service import RemediationRecommendationService
from src.core.interfaces.data_models import (
    SecurityFinding, Severity, FindingType, ExerciseResult, TargetConfig, TestScope
)


def create_sample_findings():
    """Create sample security findings for demonstration."""
    findings = [
        SecurityFinding(
            id="finding_001",
            title="SQL 注入漏洞",
            description="在登入表單中發現 SQL 注入漏洞，攻擊者可能透過此漏洞存取資料庫資料",
            severity=Severity.CRITICAL,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=9.8,
            affected_assets=["web-server-01", "database-01"],
            exploit_proof="' OR '1'='1' --",
            remediation="使用參數化查詢防止 SQL 注入攻擊",
            references=["CVE-2023-1234", "OWASP-A03"],
            module_source="web_vulnerability_scanner"
        ),
        SecurityFinding(
            id="finding_002",
            title="弱密碼政策",
            description="系統允許使用簡單密碼，如 '123456' 或 'password'",
            severity=Severity.HIGH,
            finding_type=FindingType.WEAK_CREDENTIAL,
            cvss_score=7.5,
            affected_assets=["auth-server-01", "user-portal"],
            remediation="實施強密碼政策，要求複雜密碼組合",
            references=["NIST-800-63B"],
            module_source="authentication_scanner"
        ),
        SecurityFinding(
            id="finding_003",
            title="未加密的個人資料傳輸",
            description="發現客戶個人資料透過 HTTP 明文傳輸，違反個資法要求",
            severity=Severity.HIGH,
            finding_type=FindingType.INFORMATION_DISCLOSURE,
            cvss_score=8.1,
            affected_assets=["api-server-01", "customer-database"],
            remediation="啟用 HTTPS 加密傳輸並實施 HSTS",
            references=["個人資料保護法第27條"],
            module_source="network_scanner"
        ),
        SecurityFinding(
            id="finding_004",
            title="開放的管理端口",
            description="發現 SSH (22)、RDP (3389) 等管理端口對外開放",
            severity=Severity.MEDIUM,
            finding_type=FindingType.MISCONFIGURATION,
            cvss_score=5.3,
            affected_assets=["server-01", "server-02", "server-03"],
            remediation="限制管理端口存取，僅允許特定 IP 範圍",
            references=["CIS Controls v8"],
            module_source="port_scanner"
        ),
        SecurityFinding(
            id="finding_005",
            title="過期的 SSL 憑證",
            description="網站使用過期的 SSL 憑證，影響客戶信任度",
            severity=Severity.MEDIUM,
            finding_type=FindingType.MISCONFIGURATION,
            cvss_score=4.3,
            affected_assets=["web-server-01"],
            remediation="更新 SSL 憑證並建立自動續約機制",
            references=["RFC 5280"],
            module_source="ssl_scanner"
        ),
        SecurityFinding(
            id="finding_006",
            title="缺少安全更新",
            description="多個系統缺少重要的安全更新，存在已知漏洞風險",
            severity=Severity.HIGH,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=7.8,
            affected_assets=["server-01", "server-02", "web-server-01"],
            remediation="安裝最新的安全更新和修補程式",
            references=["CVE-2023-5678", "CVE-2023-9012"],
            module_source="patch_scanner"
        )
    ]
    
    return findings


def create_sample_target_configs():
    """Create sample target configurations for different sectors."""
    configs = {
        "financial": {
            "name": "台灣第一銀行測試環境",
            "domain": "firstbank.com.tw",
            "type": "financial",
            "sector": "banking"
        },
        "government": {
            "name": "數位發展部資訊系統",
            "domain": "moda.gov.tw",
            "type": "government",
            "sector": "public"
        },
        "healthcare": {
            "name": "台大醫院資訊系統",
            "domain": "ntuh.gov.tw",
            "type": "healthcare",
            "sector": "medical"
        },
        "general": {
            "name": "一般企業系統",
            "domain": "company.com.tw",
            "type": "enterprise",
            "sector": "general"
        }
    }
    
    return configs


def demonstrate_basic_recommendations():
    """Demonstrate basic remediation recommendation generation."""
    print("=" * 80)
    print("基本修復建議生成示範")
    print("=" * 80)
    
    # Initialize service
    service = RemediationRecommendationService()
    
    # Create sample findings
    findings = create_sample_findings()
    
    print(f"輸入安全發現數量: {len(findings)}")
    print("\n安全發現清單:")
    for i, finding in enumerate(findings, 1):
        severity = finding.severity.value if hasattr(finding.severity, 'value') else str(finding.severity)
        finding_type = finding.finding_type.value if hasattr(finding.finding_type, 'value') else str(finding.finding_type)
        print(f"{i}. {finding.title} ({severity}) - {finding_type}")
    
    # Generate recommendations
    recommendations = service.generate_recommendations(findings)
    
    print(f"\n生成修復建議數量: {len(recommendations)}")
    print("\n修復建議清單:")
    for i, rec in enumerate(recommendations, 1):
        priority = rec.priority.value if hasattr(rec.priority, 'value') else str(rec.priority)
        print(f"\n{i}. {rec.title}")
        print(f"   優先順序: {priority}")
        print(f"   實作難度: {rec.effort_level}")
        print(f"   成本估計: {rec.cost_estimate}")
        print(f"   相關發現: {len(rec.related_findings)} 個")
        print(f"   合規框架: {', '.join(rec.compliance_frameworks) if rec.compliance_frameworks else '無'}")
        print(f"   實作步驟: {len(rec.implementation_steps)} 個步驟")


def demonstrate_sector_specific_recommendations():
    """Demonstrate sector-specific recommendations."""
    print("\n" + "=" * 80)
    print("行業別特定修復建議示範")
    print("=" * 80)
    
    service = RemediationRecommendationService()
    findings = create_sample_findings()
    target_configs = create_sample_target_configs()
    
    for sector, config in target_configs.items():
        print(f"\n--- {config['name']} ({sector.upper()}) ---")
        
        recommendations = service.generate_recommendations(findings, config)
        
        # Filter for sector-specific recommendations
        sector_recs = [
            rec for rec in recommendations 
            if any(framework in ["個人資料保護法", "金融業資安規範", "政府資安規範", "資通安全管理法"] 
                   for framework in rec.compliance_frameworks)
        ]
        
        print(f"總修復建議: {len(recommendations)} 個")
        print(f"行業特定建議: {len(sector_recs)} 個")
        
        if sector_recs:
            print("\n行業特定建議:")
            for rec in sector_recs[:3]:  # Show top 3
                priority = rec.priority.value if hasattr(rec.priority, 'value') else str(rec.priority)
                print(f"  • {rec.title} ({priority})")
                if rec.compliance_frameworks:
                    print(f"    合規框架: {', '.join(rec.compliance_frameworks)}")


def demonstrate_taiwan_localization():
    """Demonstrate Taiwan-specific localization features."""
    print("\n" + "=" * 80)
    print("台灣本地化功能示範")
    print("=" * 80)
    
    service = RemediationRecommendationService()
    
    # Create Taiwan-specific findings
    taiwan_findings = [
        SecurityFinding(
            id="tw_finding_001",
            title="政府機關系統漏洞",
            description="在政府機關網站發現安全漏洞，可能影響民眾個人資料安全",
            severity=Severity.CRITICAL,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=9.2,
            affected_assets=["gov-portal", "citizen-database"],
            remediation="依據政府資安規範進行修復",
            references=["政府組態基準 GCB"],
            module_source="gov_scanner"
        ),
        SecurityFinding(
            id="tw_finding_002",
            title="金融交易系統弱點",
            description="銀行網路銀行系統存在認證繞過漏洞",
            severity=Severity.CRITICAL,
            finding_type=FindingType.ACCESS_CONTROL,
            cvss_score=9.5,
            affected_assets=["banking-portal", "transaction-server"],
            remediation="符合金融業資安規範要求進行強化",
            references=["金管會資安規範"],
            module_source="banking_scanner"
        )
    ]
    
    # Generate recommendations with Taiwan context
    taiwan_config = {
        "name": "台灣政府機關",
        "domain": "gov.tw",
        "type": "government"
    }
    
    recommendations = service.generate_recommendations(taiwan_findings, taiwan_config)
    
    print("台灣特定修復建議:")
    for rec in recommendations:
        if any("台灣" in framework or "政府" in framework or "金融" in framework 
               for framework in rec.compliance_frameworks):
            priority = rec.priority.value if hasattr(rec.priority, 'value') else str(rec.priority)
            print(f"\n• {rec.title} ({priority})")
            print(f"  描述: {rec.description}")
            print(f"  合規框架: {', '.join(rec.compliance_frameworks)}")
            
            # Show Taiwan-specific implementation steps
            taiwan_steps = [step for step in rec.implementation_steps 
                          if "台灣" in step or "TWCERT" in step or "政府" in step]
            if taiwan_steps:
                print("  台灣特定實作步驟:")
                for step in taiwan_steps:
                    print(f"    - {step}")


def demonstrate_remediation_summary():
    """Demonstrate remediation summary generation."""
    print("\n" + "=" * 80)
    print("修復建議摘要示範")
    print("=" * 80)
    
    service = RemediationRecommendationService()
    findings = create_sample_findings()
    recommendations = service.generate_recommendations(findings)
    
    # Generate summary
    summary = service.generate_remediation_summary(recommendations)
    
    print("修復建議摘要:")
    print(f"總建議數量: {summary['total_recommendations']}")
    
    print("\n優先順序分布:")
    for priority, count in summary['priority_distribution'].items():
        print(f"  {priority}: {count} 個")
    
    print("\n實作難度分布:")
    for effort, count in summary['effort_distribution'].items():
        print(f"  {effort}: {count} 個")
    
    print("\n成本估計分布:")
    for cost, count in summary['cost_distribution'].items():
        print(f"  {cost}: {count} 個")
    
    print("\n實作時程分布:")
    for timeline, count in summary['implementation_timeline'].items():
        timeline_names = {
            "immediate": "立即執行",
            "short_term": "短期 (1-3個月)",
            "medium_term": "中期 (3-6個月)",
            "long_term": "長期 (6個月以上)"
        }
        print(f"  {timeline_names.get(timeline, timeline)}: {count} 個")
    
    print("\n合規框架覆蓋:")
    for framework, count in summary['compliance_coverage'].items():
        print(f"  {framework}: {count} 個建議")


def demonstrate_export_import():
    """Demonstrate recommendation export and import."""
    print("\n" + "=" * 80)
    print("修復建議匯出/匯入示範")
    print("=" * 80)
    
    service = RemediationRecommendationService()
    findings = create_sample_findings()
    recommendations = service.generate_recommendations(findings)
    
    # Export to JSON
    output_path = "demo_recommendations.json"
    service.export_recommendations_to_json(recommendations, output_path)
    print(f"修復建議已匯出至: {output_path}")
    
    # Import from JSON
    imported_recommendations = service.load_recommendations_from_json(output_path)
    print(f"成功匯入 {len(imported_recommendations)} 個修復建議")
    
    # Verify data integrity
    if len(recommendations) == len(imported_recommendations):
        print("✓ 資料完整性驗證通過")
    else:
        print("✗ 資料完整性驗證失敗")
    
    # Clean up
    if os.path.exists(output_path):
        os.remove(output_path)
        print(f"清理暫存檔案: {output_path}")


def main():
    """Main demonstration function."""
    print("台灣紅隊演練自動化系統 - 修復建議服務示範")
    print("Red Team Automation System - Remediation Service Demo")
    print("=" * 80)
    
    try:
        # Basic recommendations
        demonstrate_basic_recommendations()
        
        # Sector-specific recommendations
        demonstrate_sector_specific_recommendations()
        
        # Taiwan localization
        demonstrate_taiwan_localization()
        
        # Remediation summary
        demonstrate_remediation_summary()
        
        # Export/Import
        demonstrate_export_import()
        
        print("\n" + "=" * 80)
        print("示範完成！")
        print("Demo completed successfully!")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n錯誤: {str(e)}")
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
"""
安全合規性驗證測試
測試系統是否符合各種安全標準和法規要求
"""
import pytest
import json
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
from typing import Dict, List, Any

from src.core.config.security import SecurityTestingConfig
from src.modules.taiwan.taiwan_compliance_checker import TaiwanComplianceChecker


class TestISO27001Compliance:
    """ISO 27001合規性測試"""
    
    def setup_method(self):
        """測試設置"""
        self.security_config = SecurityTestingConfig()
        self.compliance_checker = TaiwanComplianceChecker()
    
    def test_information_security_policy(self):
        """測試資訊安全政策 (A.5.1.1)"""
        # 檢查是否有資訊安全政策文件
        policy_exists = self.compliance_checker.check_security_policy_exists()
        assert policy_exists is True, "缺少資訊安全政策"
        
        # 檢查政策是否定期審查
        last_review = self.compliance_checker.get_policy_last_review_date()
        assert last_review is not None, "政策未進行審查"
        
        # 檢查審查是否在一年內
        one_year_ago = datetime.now() - timedelta(days=365)
        assert last_review > one_year_ago, "政策審查過期"
    
    def test_risk_management(self):
        """測試風險管理 (A.6.1.1)"""
        # 檢查風險評估程序
        risk_assessment_exists = self.compliance_checker.check_risk_assessment_procedure()
        assert risk_assessment_exists is True, "缺少風險評估程序"
        
        # 檢查風險登記簿
        risk_register = self.compliance_checker.get_risk_register()
        assert risk_register is not None, "缺少風險登記簿"
        assert len(risk_register) > 0, "風險登記簿為空"
        
        # 檢查風險處理計畫
        for risk in risk_register:
            assert 'treatment_plan' in risk, f"風險 {risk['id']} 缺少處理計畫"
            assert risk['treatment_plan'] is not None
    
    def test_asset_management(self):
        """測試資產管理 (A.8.1.1)"""
        # 檢查資產清單
        asset_inventory = self.compliance_checker.get_asset_inventory()
        assert asset_inventory is not None, "缺少資產清單"
        
        # 檢查資產分類
        for asset in asset_inventory:
            assert 'classification' in asset, f"資產 {asset['id']} 未分類"
            assert asset['classification'] in ['public', 'internal', 'confidential', 'restricted']
            
            # 檢查資產擁有者
            assert 'owner' in asset, f"資產 {asset['id']} 未指定擁有者"
            assert asset['owner'] is not None
    
    def test_access_control(self):
        """測試存取控制 (A.9.1.1)"""
        # 檢查存取控制政策
        access_policy = self.compliance_checker.get_access_control_policy()
        assert access_policy is not None, "缺少存取控制政策"
        
        # 檢查使用者存取審查
        user_access_review = self.compliance_checker.get_user_access_review()
        assert user_access_review is not None, "缺少使用者存取審查"
        
        # 檢查特權存取管理
        privileged_access_controls = self.compliance_checker.check_privileged_access_controls()
        assert privileged_access_controls is True, "特權存取控制不足"
    
    def test_cryptography(self):
        """測試密碼學 (A.10.1.1)"""
        # 檢查加密政策
        crypto_policy = self.compliance_checker.get_cryptography_policy()
        assert crypto_policy is not None, "缺少加密政策"
        
        # 檢查金鑰管理
        key_management = self.compliance_checker.check_key_management()
        assert key_management['key_generation'] is True, "金鑰生成程序不當"
        assert key_management['key_storage'] is True, "金鑰儲存不安全"
        assert key_management['key_rotation'] is True, "缺少金鑰輪換"
        
        # 檢查加密強度
        encryption_strength = self.compliance_checker.check_encryption_strength()
        assert encryption_strength >= 256, "加密強度不足"
    
    def test_incident_management(self):
        """測試事件管理 (A.16.1.1)"""
        # 檢查事件回應程序
        incident_procedure = self.compliance_checker.get_incident_response_procedure()
        assert incident_procedure is not None, "缺少事件回應程序"
        
        # 檢查事件記錄
        incident_log = self.compliance_checker.get_incident_log()
        assert incident_log is not None, "缺少事件記錄"
        
        # 檢查事件分類
        incident_categories = self.compliance_checker.get_incident_categories()
        expected_categories = ['security_breach', 'data_loss', 'system_failure', 'unauthorized_access']
        for category in expected_categories:
            assert category in incident_categories, f"缺少事件分類: {category}"


class TestTaiwanPDPACompliance:
    """台灣個人資料保護法合規性測試"""
    
    def setup_method(self):
        """測試設置"""
        self.compliance_checker = TaiwanComplianceChecker()
    
    def test_personal_data_inventory(self):
        """測試個人資料清單"""
        # 檢查個人資料清單
        personal_data_inventory = self.compliance_checker.get_personal_data_inventory()
        assert personal_data_inventory is not None, "缺少個人資料清單"
        
        # 檢查資料類型分類
        for data_item in personal_data_inventory:
            assert 'data_type' in data_item, "個人資料未分類"
            assert 'purpose' in data_item, "未說明蒐集目的"
            assert 'legal_basis' in data_item, "缺少法律依據"
            assert 'retention_period' in data_item, "未定義保存期限"
    
    def test_consent_management(self):
        """測試同意管理"""
        # 檢查同意記錄機制
        consent_mechanism = self.compliance_checker.check_consent_mechanism()
        assert consent_mechanism['collection'] is True, "缺少同意蒐集機制"
        assert consent_mechanism['withdrawal'] is True, "缺少同意撤回機制"
        assert consent_mechanism['record_keeping'] is True, "缺少同意記錄保存"
    
    def test_data_subject_rights(self):
        """測試資料主體權利"""
        # 檢查資料主體權利實作
        subject_rights = self.compliance_checker.check_data_subject_rights()
        
        required_rights = [
            'access',           # 查詢權
            'correction',       # 更正權
            'deletion',         # 刪除權
            'cessation',        # 停止處理權
            'portability'       # 資料可攜權
        ]
        
        for right in required_rights:
            assert right in subject_rights, f"未實作資料主體權利: {right}"
            assert subject_rights[right] is True, f"資料主體權利實作不完整: {right}"
    
    def test_data_breach_notification(self):
        """測試個資外洩通報"""
        # 檢查外洩通報程序
        breach_procedure = self.compliance_checker.get_breach_notification_procedure()
        assert breach_procedure is not None, "缺少個資外洩通報程序"
        
        # 檢查通報時限（72小時內）
        notification_timeline = breach_procedure.get('notification_timeline')
        assert notification_timeline <= 72, "通報時限超過法定要求"
        
        # 檢查通報內容要求
        notification_content = breach_procedure.get('required_content', [])
        required_content = [
            'breach_description',
            'affected_data_types',
            'number_of_affected_individuals',
            'potential_consequences',
            'measures_taken'
        ]
        
        for content in required_content:
            assert content in notification_content, f"通報內容缺少: {content}"


class TestCybersecurityLawCompliance:
    """資通安全管理法合規性測試"""
    
    def setup_method(self):
        """測試設置"""
        self.compliance_checker = TaiwanComplianceChecker()
    
    def test_cybersecurity_maintenance_plan(self):
        """測試資通安全維護計畫"""
        # 檢查維護計畫
        maintenance_plan = self.compliance_checker.get_cybersecurity_maintenance_plan()
        assert maintenance_plan is not None, "缺少資通安全維護計畫"
        
        # 檢查計畫內容
        required_sections = [
            'risk_assessment',
            'protection_measures',
            'detection_measures',
            'response_measures',
            'recovery_measures'
        ]
        
        for section in required_sections:
            assert section in maintenance_plan, f"維護計畫缺少: {section}"
    
    def test_incident_notification(self):
        """測試資安事件通報"""
        # 檢查通報機制
        notification_mechanism = self.compliance_checker.get_incident_notification_mechanism()
        assert notification_mechanism is not None, "缺少資安事件通報機制"
        
        # 檢查通報分級
        incident_levels = notification_mechanism.get('incident_levels', [])
        required_levels = ['level1', 'level2', 'level3', 'level4']
        
        for level in required_levels:
            assert level in incident_levels, f"缺少事件等級: {level}"
    
    def test_audit_requirements(self):
        """測試稽核要求"""
        # 檢查內部稽核
        internal_audit = self.compliance_checker.check_internal_audit()
        assert internal_audit['schedule'] is not None, "缺少內部稽核排程"
        assert internal_audit['scope'] is not None, "缺少稽核範圍"
        assert internal_audit['methodology'] is not None, "缺少稽核方法"
        
        # 檢查外部稽核
        external_audit = self.compliance_checker.check_external_audit()
        assert external_audit['frequency'] >= 1, "外部稽核頻率不足"  # 至少每年一次


class TestNISTFrameworkCompliance:
    """NIST網路安全框架合規性測試"""
    
    def setup_method(self):
        """測試設置"""
        self.compliance_checker = TaiwanComplianceChecker()
    
    def test_identify_function(self):
        """測試識別功能"""
        identify_controls = self.compliance_checker.check_nist_identify_controls()
        
        # 資產管理
        assert identify_controls['asset_management'] is True, "資產管理控制不足"
        
        # 業務環境
        assert identify_controls['business_environment'] is True, "業務環境識別不足"
        
        # 治理
        assert identify_controls['governance'] is True, "治理控制不足"
        
        # 風險評估
        assert identify_controls['risk_assessment'] is True, "風險評估不足"
        
        # 風險管理策略
        assert identify_controls['risk_management_strategy'] is True, "風險管理策略不足"
    
    def test_protect_function(self):
        """測試保護功能"""
        protect_controls = self.compliance_checker.check_nist_protect_controls()
        
        # 存取控制
        assert protect_controls['access_control'] is True, "存取控制不足"
        
        # 意識和訓練
        assert protect_controls['awareness_training'] is True, "安全意識訓練不足"
        
        # 資料安全
        assert protect_controls['data_security'] is True, "資料安全控制不足"
        
        # 資訊保護程序和流程
        assert protect_controls['info_protection_processes'] is True, "資訊保護程序不足"
        
        # 維護
        assert protect_controls['maintenance'] is True, "維護控制不足"
        
        # 保護技術
        assert protect_controls['protective_technology'] is True, "保護技術不足"
    
    def test_detect_function(self):
        """測試檢測功能"""
        detect_controls = self.compliance_checker.check_nist_detect_controls()
        
        # 異常和事件
        assert detect_controls['anomalies_events'] is True, "異常和事件檢測不足"
        
        # 安全持續監控
        assert detect_controls['continuous_monitoring'] is True, "持續監控不足"
        
        # 檢測程序
        assert detect_controls['detection_processes'] is True, "檢測程序不足"
    
    def test_respond_function(self):
        """測試回應功能"""
        respond_controls = self.compliance_checker.check_nist_respond_controls()
        
        # 回應規劃
        assert respond_controls['response_planning'] is True, "回應規劃不足"
        
        # 通訊
        assert respond_controls['communications'] is True, "事件通訊機制不足"
        
        # 分析
        assert respond_controls['analysis'] is True, "事件分析能力不足"
        
        # 緩解
        assert respond_controls['mitigation'] is True, "緩解措施不足"
        
        # 改進
        assert respond_controls['improvements'] is True, "改進機制不足"
    
    def test_recover_function(self):
        """測試恢復功能"""
        recover_controls = self.compliance_checker.check_nist_recover_controls()
        
        # 恢復規劃
        assert recover_controls['recovery_planning'] is True, "恢復規劃不足"
        
        # 改進
        assert recover_controls['improvements'] is True, "恢復改進機制不足"
        
        # 通訊
        assert recover_controls['communications'] is True, "恢復通訊機制不足"


class TestOWASPCompliance:
    """OWASP安全標準合規性測試"""
    
    def setup_method(self):
        """測試設置"""
        self.compliance_checker = TaiwanComplianceChecker()
    
    def test_owasp_top10_2021(self):
        """測試OWASP Top 10 2021防護"""
        owasp_controls = self.compliance_checker.check_owasp_top10_controls()
        
        owasp_top10 = [
            'broken_access_control',           # A01:2021 – 存取控制失效
            'cryptographic_failures',          # A02:2021 – 加密機制失效
            'injection',                       # A03:2021 – 注入式攻擊
            'insecure_design',                # A04:2021 – 不安全設計
            'security_misconfiguration',       # A05:2021 – 安全設定缺陷
            'vulnerable_components',           # A06:2021 – 危險或過舊的元件
            'identification_auth_failures',    # A07:2021 – 身分識別及驗證機制失效
            'software_data_integrity',        # A08:2021 – 軟體及資料完整性失效
            'logging_monitoring_failures',     # A09:2021 – 安全記錄及監控失效
            'ssrf'                            # A10:2021 – 伺服器端請求偽造
        ]
        
        for vulnerability in owasp_top10:
            assert vulnerability in owasp_controls, f"缺少OWASP {vulnerability}防護"
            assert owasp_controls[vulnerability] is True, f"OWASP {vulnerability}防護不足"
    
    def test_secure_coding_practices(self):
        """測試安全編碼實踐"""
        coding_practices = self.compliance_checker.check_secure_coding_practices()
        
        required_practices = [
            'input_validation',
            'output_encoding',
            'authentication',
            'session_management',
            'access_control',
            'cryptographic_practices',
            'error_handling',
            'logging'
        ]
        
        for practice in required_practices:
            assert practice in coding_practices, f"缺少安全編碼實踐: {practice}"
            assert coding_practices[practice] is True, f"安全編碼實踐不足: {practice}"


class TestComplianceReporting:
    """合規性報告測試"""
    
    def setup_method(self):
        """測試設置"""
        self.compliance_checker = TaiwanComplianceChecker()
    
    def test_compliance_dashboard(self):
        """測試合規性儀表板"""
        dashboard_data = self.compliance_checker.generate_compliance_dashboard()
        
        assert dashboard_data is not None, "無法生成合規性儀表板"
        assert 'overall_score' in dashboard_data, "缺少整體合規分數"
        assert 'framework_scores' in dashboard_data, "缺少框架分數"
        assert 'recommendations' in dashboard_data, "缺少改進建議"
        
        # 檢查分數範圍
        assert 0 <= dashboard_data['overall_score'] <= 100, "整體分數超出範圍"
    
    def test_compliance_report_generation(self):
        """測試合規性報告生成"""
        report = self.compliance_checker.generate_compliance_report()
        
        assert report is not None, "無法生成合規性報告"
        assert 'executive_summary' in report, "缺少執行摘要"
        assert 'detailed_findings' in report, "缺少詳細發現"
        assert 'remediation_plan' in report, "缺少修復計畫"
        assert 'compliance_matrix' in report, "缺少合規矩陣"
    
    def test_audit_trail(self):
        """測試稽核軌跡"""
        audit_trail = self.compliance_checker.get_compliance_audit_trail()
        
        assert audit_trail is not None, "缺少稽核軌跡"
        assert len(audit_trail) > 0, "稽核軌跡為空"
        
        # 檢查稽核記錄格式
        for record in audit_trail:
            assert 'timestamp' in record, "稽核記錄缺少時間戳"
            assert 'action' in record, "稽核記錄缺少動作"
            assert 'user' in record, "稽核記錄缺少使用者"
            assert 'result' in record, "稽核記錄缺少結果"
    
    def test_continuous_compliance_monitoring(self):
        """測試持續合規監控"""
        monitoring_status = self.compliance_checker.get_continuous_monitoring_status()
        
        assert monitoring_status is not None, "缺少持續監控狀態"
        assert monitoring_status['enabled'] is True, "持續監控未啟用"
        assert 'last_check' in monitoring_status, "缺少最後檢查時間"
        assert 'next_check' in monitoring_status, "缺少下次檢查時間"
        
        # 檢查監控頻率
        last_check = datetime.fromisoformat(monitoring_status['last_check'])
        time_since_check = datetime.now() - last_check
        assert time_since_check.days <= 1, "監控檢查間隔過長"
# 設計文件

## 概述

Red Team Automation系統部署修復設計旨在解決當前系統的關鍵問題，包括Prometheus容器健康檢查失敗、API服務連接問題、容器依賴關係錯誤和配置檔案問題。本設計採用分階段修復策略，優先解決阻塞性問題，然後改善系統穩定性和可維護性。

## 架構

### 問題分析架構圖

```mermaid
graph TB
    subgraph "當前問題"
        P1[Prometheus健康檢查失敗]
        P2[API服務無法連接]
        P3[容器依賴順序錯誤]
        P4[配置檔案問題]
        P5[網路連接問題]
    end
    
    subgraph "修復策略"
        S1[配置檔案修復]
        S2[健康檢查優化]
        S3[依賴關係重構]
        S4[網路配置調整]
        S5[監控系統簡化]
    end
    
    P1 --> S1
    P1 --> S2
    P2 --> S3
    P2 --> S4
    P3 --> S3
    P4 --> S1
    P5 --> S4
    
    S1 --> Fix1[修復後的配置]
    S2 --> Fix2[穩定的健康檢查]
    S3 --> Fix3[正確的啟動順序]
    S4 --> Fix4[可靠的網路連接]
    S5 --> Fix5[簡化的監控堆疊]
```

### 修復後的系統架構

```mermaid
graph TB
    subgraph "核心服務層"
        API[Red Team API]
        DB[(MongoDB)]
        Cache[(Redis)]
    end
    
    subgraph "監控層 (簡化)"
        Prometheus[Prometheus]
        Grafana[Grafana]
    end
    
    subgraph "管理層"
        WebUI[Web管理介面]
        MongoExpress[MongoDB Express]
    end
    
    WebUI --> API
    API --> DB
    API --> Cache
    Prometheus --> API
    Prometheus --> DB
    Prometheus --> Cache
    Grafana --> Prometheus
    MongoExpress --> DB
```

## 元件與介面

### 1. 配置管理系統

#### 配置驗證器
```python
class ConfigValidator:
    def __init__(self):
        self.validators = {
            'prometheus': self._validate_prometheus_config,
            'docker_compose': self._validate_compose_config,
            'api': self._validate_api_config
        }
    
    def validate_all_configs(self) -> ValidationResult:
        """驗證所有配置檔案"""
        results = []
        for config_type, validator in self.validators.items():
            result = validator()
            results.append(result)
        return ValidationResult(results)
    
    def _validate_prometheus_config(self) -> ConfigValidationResult:
        """驗證Prometheus配置"""
        # 檢查prometheus.yml語法
        # 驗證scrape targets可達性
        # 檢查rules檔案語法
        pass
```

#### 環境配置管理器
```python
class EnvironmentManager:
    def __init__(self):
        self.config_templates = {
            'development': 'docker-compose.dev.yml',
            'production': 'docker-compose.prod.yml',
            'minimal': 'docker-compose.minimal.yml'
        }
    
    def generate_config(self, environment: str) -> str:
        """根據環境生成適當的配置"""
        pass
    
    def detect_port_conflicts(self) -> List[PortConflict]:
        """檢測端口衝突"""
        pass
```

### 2. 健康檢查系統重構

#### 改良的健康檢查
```python
class ImprovedHealthCheck:
    def __init__(self):
        self.timeout = 10
        self.retry_count = 3
        self.backoff_factor = 2
    
    def check_service_health(self, service_name: str) -> HealthStatus:
        """執行服務健康檢查"""
        for attempt in range(self.retry_count):
            try:
                result = self._perform_health_check(service_name)
                if result.is_healthy:
                    return result
            except Exception as e:
                if attempt == self.retry_count - 1:
                    return HealthStatus.unhealthy(str(e))
                time.sleep(self.backoff_factor ** attempt)
        
        return HealthStatus.unhealthy("Max retries exceeded")
    
    def _perform_health_check(self, service_name: str) -> HealthStatus:
        """執行實際的健康檢查邏輯"""
        pass
```

#### 依賴關係管理器
```python
class DependencyManager:
    def __init__(self):
        self.dependency_graph = {
            'redteam-api': ['mongodb', 'redis'],
            'prometheus': ['redteam-api'],
            'grafana': ['prometheus'],
            'alertmanager': ['prometheus']
        }
    
    def get_startup_order(self) -> List[str]:
        """計算正確的服務啟動順序"""
        return self._topological_sort(self.dependency_graph)
    
    def wait_for_dependencies(self, service: str) -> bool:
        """等待依賴服務準備就緒"""
        dependencies = self.dependency_graph.get(service, [])
        for dep in dependencies:
            if not self._wait_for_service(dep):
                return False
        return True
```

### 3. 網路和連接管理

#### 網路診斷工具
```python
class NetworkDiagnostics:
    def __init__(self):
        self.common_ports = {
            'redteam-api': 8000,
            'mongodb': 27017,
            'redis': 6379,
            'prometheus': 9090,
            'grafana': 3000
        }
    
    def diagnose_connectivity(self) -> NetworkDiagnosisResult:
        """診斷網路連接問題"""
        results = {}
        for service, port in self.common_ports.items():
            results[service] = self._check_port_accessibility(port)
        return NetworkDiagnosisResult(results)
    
    def _check_port_accessibility(self, port: int) -> PortStatus:
        """檢查端口可達性"""
        pass
```

#### 服務發現改善
```python
class ServiceDiscovery:
    def __init__(self):
        self.service_registry = {}
        self.health_checker = ImprovedHealthCheck()
    
    def register_service(self, name: str, endpoint: str):
        """註冊服務端點"""
        self.service_registry[name] = {
            'endpoint': endpoint,
            'registered_at': datetime.now(),
            'last_health_check': None
        }
    
    def discover_service(self, name: str) -> Optional[str]:
        """發現服務端點"""
        service = self.service_registry.get(name)
        if service and self._is_service_healthy(name):
            return service['endpoint']
        return None
```

## 資料模型

### 配置驗證結果
```python
@dataclass
class ValidationResult:
    config_type: str
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    suggestions: List[str]
    
@dataclass
class SystemDiagnostics:
    timestamp: datetime
    overall_health: HealthStatus
    service_statuses: Dict[str, ServiceStatus]
    network_diagnostics: NetworkDiagnosisResult
    configuration_issues: List[ConfigIssue]
```

### 修復操作記錄
```python
@dataclass
class RepairOperation:
    operation_id: str
    operation_type: RepairType
    target_component: str
    status: OperationStatus
    started_at: datetime
    completed_at: Optional[datetime]
    error_message: Optional[str]
    rollback_available: bool
```

## 錯誤處理

### 分階段錯誤處理策略

#### 1. 預防性錯誤處理
```python
class PreventiveErrorHandler:
    def __init__(self):
        self.config_validator = ConfigValidator()
        self.dependency_checker = DependencyManager()
    
    def pre_deployment_check(self) -> PreDeploymentResult:
        """部署前檢查"""
        # 驗證所有配置檔案
        config_result = self.config_validator.validate_all_configs()
        
        # 檢查系統資源
        resource_result = self._check_system_resources()
        
        # 檢查端口可用性
        port_result = self._check_port_availability()
        
        return PreDeploymentResult(config_result, resource_result, port_result)
```

#### 2. 運行時錯誤恢復
```python
class RuntimeErrorRecovery:
    def __init__(self):
        self.max_retry_attempts = 3
        self.recovery_strategies = {
            'container_unhealthy': self._restart_container,
            'network_unreachable': self._reset_network,
            'config_invalid': self._reload_config
        }
    
    def handle_runtime_error(self, error: RuntimeError) -> RecoveryResult:
        """處理運行時錯誤"""
        strategy = self.recovery_strategies.get(error.error_type)
        if strategy:
            return strategy(error)
        return RecoveryResult.failed("No recovery strategy available")
```

### 自動修復機制
```python
class AutoRepairSystem:
    def __init__(self):
        self.repair_actions = {
            'prometheus_unhealthy': self._repair_prometheus,
            'api_unreachable': self._repair_api_service,
            'dependency_failure': self._repair_dependencies
        }
    
    def attempt_auto_repair(self, issue: SystemIssue) -> RepairResult:
        """嘗試自動修復"""
        repair_action = self.repair_actions.get(issue.issue_type)
        if repair_action:
            return repair_action(issue)
        return RepairResult.manual_intervention_required(issue)
```

## 測試策略

### 修復驗證測試

#### 1. 配置驗證測試
```python
class ConfigValidationTests:
    def test_prometheus_config_syntax(self):
        """測試Prometheus配置語法正確性"""
        pass
    
    def test_docker_compose_validation(self):
        """測試Docker Compose配置有效性"""
        pass
    
    def test_environment_specific_configs(self):
        """測試不同環境配置的正確性"""
        pass
```

#### 2. 健康檢查測試
```python
class HealthCheckTests:
    def test_service_health_endpoints(self):
        """測試所有服務的健康檢查端點"""
        pass
    
    def test_dependency_wait_logic(self):
        """測試依賴等待邏輯"""
        pass
    
    def test_failure_recovery(self):
        """測試故障恢復機制"""
        pass
```

#### 3. 整合測試
```python
class IntegrationTests:
    def test_full_system_startup(self):
        """測試完整系統啟動流程"""
        pass
    
    def test_service_communication(self):
        """測試服務間通訊"""
        pass
    
    def test_monitoring_stack(self):
        """測試監控堆疊功能"""
        pass
```

### 自動化測試流程

#### CI/CD整合測試
```yaml
修復驗證流程:
  1. 配置檔案語法檢查
  2. 依賴關係驗證
  3. 端口衝突檢測
  4. 健康檢查測試
  5. 服務啟動順序測試
  6. 網路連接測試
  7. 監控功能測試
  8. 故障恢復測試
```

## 部署策略

### 分階段部署計劃

#### 階段1: 核心服務修復
```yaml
階段1目標:
  - 修復API服務連接問題
  - 確保MongoDB和Redis正常運行
  - 建立基本的健康檢查機制
  
部署步驟:
  1. 停止當前所有服務
  2. 更新核心服務配置
  3. 按依賴順序啟動核心服務
  4. 驗證核心功能正常
```

#### 階段2: 監控系統簡化
```yaml
階段2目標:
  - 簡化Prometheus配置
  - 移除非必要的監控組件
  - 確保基本監控功能正常
  
部署步驟:
  1. 更新Prometheus配置
  2. 簡化監控目標
  3. 重啟監控服務
  4. 驗證監控數據收集
```

#### 階段3: 系統穩定性改善
```yaml
階段3目標:
  - 實作自動恢復機制
  - 改善錯誤處理和日誌
  - 優化系統效能
  
部署步驟:
  1. 部署改良的健康檢查
  2. 實作自動修復功能
  3. 更新日誌配置
  4. 進行壓力測試
```

### 回滾策略

#### 自動回滾機制
```python
class RollbackManager:
    def __init__(self):
        self.backup_configs = {}
        self.rollback_points = []
    
    def create_rollback_point(self, description: str) -> str:
        """創建回滾點"""
        rollback_id = self._generate_rollback_id()
        self._backup_current_state(rollback_id)
        self.rollback_points.append({
            'id': rollback_id,
            'description': description,
            'timestamp': datetime.now()
        })
        return rollback_id
    
    def rollback_to_point(self, rollback_id: str) -> RollbackResult:
        """回滾到指定點"""
        if rollback_id in self.backup_configs:
            return self._restore_state(rollback_id)
        return RollbackResult.failed("Rollback point not found")
```

## 監控和告警優化

### 簡化的監控架構

#### 核心監控指標
```yaml
必要監控指標:
  - API服務可用性和回應時間
  - 資料庫連接狀態
  - 系統資源使用率
  - 容器健康狀態
  
可選監控指標:
  - 詳細的業務指標
  - 安全事件監控
  - 效能分析指標
```

#### 告警規則簡化
```python
class SimplifiedAlerting:
    def __init__(self):
        self.critical_alerts = [
            'service_down',
            'database_unreachable',
            'high_error_rate'
        ]
        self.warning_alerts = [
            'high_resource_usage',
            'slow_response_time'
        ]
    
    def generate_alert_rules(self) -> str:
        """生成簡化的告警規則"""
        pass
```

### 診斷工具

#### 系統診斷腳本
```python
class SystemDiagnostics:
    def __init__(self):
        self.diagnostic_checks = [
            self._check_container_status,
            self._check_network_connectivity,
            self._check_service_health,
            self._check_configuration_validity
        ]
    
    def run_full_diagnostics(self) -> DiagnosticsReport:
        """執行完整系統診斷"""
        results = []
        for check in self.diagnostic_checks:
            result = check()
            results.append(result)
        
        return DiagnosticsReport(
            overall_status=self._calculate_overall_status(results),
            check_results=results,
            recommendations=self._generate_recommendations(results)
        )
```

## 安全考量

### 修復過程中的安全措施

#### 1. 配置安全
- 敏感資訊加密存儲
- 配置檔案權限控制
- 預設密碼更改提醒

#### 2. 網路安全
- 最小權限網路存取
- 內部服務通訊加密
- 防火牆規則驗證

#### 3. 容器安全
- 非root使用者執行
- 資源限制設定
- 安全掃描整合

### 合規性維護
```python
class ComplianceChecker:
    def __init__(self):
        self.security_requirements = [
            'no_default_passwords',
            'encrypted_communications',
            'proper_file_permissions',
            'audit_logging_enabled'
        ]
    
    def verify_compliance(self) -> ComplianceReport:
        """驗證安全合規性"""
        pass
```

## 效能考量

### 系統效能優化

#### 1. 啟動時間優化
- 並行服務啟動
- 依賴關係最佳化
- 健康檢查調優

#### 2. 資源使用優化
- 容器資源限制
- 記憶體使用監控
- CPU使用率控制

#### 3. 網路效能
- 連接池配置
- 超時設定調整
- 負載平衡考量

### 效能監控
```python
class PerformanceMonitor:
    def __init__(self):
        self.metrics = {
            'startup_time': [],
            'response_time': [],
            'resource_usage': []
        }
    
    def track_performance(self, metric_name: str, value: float):
        """追蹤效能指標"""
        if metric_name in self.metrics:
            self.metrics[metric_name].append({
                'value': value,
                'timestamp': datetime.now()
            })
    
    def generate_performance_report(self) -> PerformanceReport:
        """生成效能報告"""
        pass
```
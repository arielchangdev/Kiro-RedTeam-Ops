#!/usr/bin/env python3
"""
自動化部署系統
Automated Deployment System

此模組提供完整的自動化部署功能，包括：
- 部署過程的進度顯示和日誌記錄
- 部署失敗的自動回滾機制
- 多環境部署支援
- 部署驗證和健康檢查

This module provides comprehensive automated deployment functionality including:
- Deployment progress tracking and logging
- Automatic rollback on deployment failure
- Multi-environment deployment support
- Deployment validation and health checks
"""

import os
import sys
import json
import time
import shutil
import subprocess
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import logging


class DeploymentStatus(Enum):
    """部署狀態枚舉"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    ROLLING_BACK = "rolling_back"
    ROLLED_BACK = "rolled_back"


class DeploymentStage(Enum):
    """部署階段枚舉"""
    PREPARATION = "preparation"
    PRE_CHECKS = "pre_checks"
    BACKUP = "backup"
    BUILD = "build"
    DEPLOY = "deploy"
    VALIDATION = "validation"
    CLEANUP = "cleanup"


@dataclass
class DeploymentStep:
    """部署步驟"""
    name: str
    description: str
    stage: DeploymentStage
    command: Optional[str] = None
    function: Optional[Callable] = None
    timeout: int = 300
    critical: bool = True
    rollback_command: Optional[str] = None
    rollback_function: Optional[Callable] = None


@dataclass
class DeploymentProgress:
    """部署進度"""
    current_step: int
    total_steps: int
    current_stage: DeploymentStage
    status: DeploymentStatus
    message: str
    start_time: datetime
    elapsed_time: float = 0.0
    estimated_remaining: float = 0.0


@dataclass
class DeploymentResult:
    """部署結果"""
    success: bool
    status: DeploymentStatus
    message: str
    start_time: datetime
    end_time: datetime
    duration: float
    steps_completed: int
    total_steps: int
    logs: List[str]
    rollback_performed: bool = False
    rollback_success: bool = False


class ProgressTracker:
    """進度追蹤器"""
    
    def __init__(self, total_steps: int):
        self.total_steps = total_steps
        self.current_step = 0
        self.start_time = datetime.now()
        self.step_times = []
        self.callbacks = []
    
    def add_callback(self, callback: Callable[[DeploymentProgress], None]):
        """添加進度回調"""
        self.callbacks.append(callback)
    
    def update_progress(self, step: int, stage: DeploymentStage, status: DeploymentStatus, message: str):
        """更新進度"""
        self.current_step = step
        elapsed = (datetime.now() - self.start_time).total_seconds()
        
        # 估算剩餘時間
        if step > 0:
            avg_time_per_step = elapsed / step
            estimated_remaining = avg_time_per_step * (self.total_steps - step)
        else:
            estimated_remaining = 0.0
        
        progress = DeploymentProgress(
            current_step=step,
            total_steps=self.total_steps,
            current_stage=stage,
            status=status,
            message=message,
            start_time=self.start_time,
            elapsed_time=elapsed,
            estimated_remaining=estimated_remaining
        )
        
        # 調用所有回調
        for callback in self.callbacks:
            try:
                callback(progress)
            except Exception as e:
                logging.warning(f"進度回調失敗: {e}")


class DeploymentLogger:
    """部署日誌記錄器"""
    
    def __init__(self, log_file: Optional[str] = None):
        self.logs = []
        self.log_file = log_file
        
        # 設置日誌格式
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # 控制台處理器
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        
        # 文件處理器
        if log_file:
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setFormatter(formatter)
            
            logging.basicConfig(
                level=logging.INFO,
                handlers=[console_handler, file_handler]
            )
        else:
            logging.basicConfig(
                level=logging.INFO,
                handlers=[console_handler]
            )
        
        self.logger = logging.getLogger(__name__)
    
    def log(self, level: str, message: str):
        """記錄日誌"""
        timestamp = datetime.now().isoformat()
        log_entry = f"[{timestamp}] {level.upper()}: {message}"
        self.logs.append(log_entry)
        
        if level.lower() == 'debug':
            self.logger.debug(message)
        elif level.lower() == 'info':
            self.logger.info(message)
        elif level.lower() == 'warning':
            self.logger.warning(message)
        elif level.lower() == 'error':
            self.logger.error(message)
        elif level.lower() == 'critical':
            self.logger.critical(message)
    
    def info(self, message: str):
        self.log('info', message)
    
    def warning(self, message: str):
        self.log('warning', message)
    
    def error(self, message: str):
        self.log('error', message)
    
    def debug(self, message: str):
        self.log('debug', message)
    
    def get_logs(self) -> List[str]:
        return self.logs.copy()


class RollbackManager:
    """回滾管理器"""
    
    def __init__(self, logger: DeploymentLogger):
        self.logger = logger
        self.rollback_points = []
        self.backup_dir = Path("backups") / f"deployment_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.backup_dir.mkdir(parents=True, exist_ok=True)
    
    def create_rollback_point(self, name: str, description: str) -> str:
        """創建回滾點"""
        rollback_id = f"{name}_{int(time.time())}"
        
        rollback_point = {
            'id': rollback_id,
            'name': name,
            'description': description,
            'timestamp': datetime.now().isoformat(),
            'backup_path': str(self.backup_dir / rollback_id)
        }
        
        self.rollback_points.append(rollback_point)
        self.logger.info(f"創建回滾點: {name} ({rollback_id})")
        
        return rollback_id
    
    def backup_configuration(self, rollback_id: str):
        """備份配置"""
        backup_path = self.backup_dir / rollback_id
        backup_path.mkdir(exist_ok=True)
        
        # 備份關鍵配置文件
        config_files = [
            'docker-compose.yml',
            '.env',
            'config/',
            'docker/'
        ]
        
        for config_file in config_files:
            src_path = Path(config_file)
            if src_path.exists():
                dst_path = backup_path / config_file
                
                if src_path.is_file():
                    dst_path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_path, dst_path)
                elif src_path.is_dir():
                    shutil.copytree(src_path, dst_path, dirs_exist_ok=True)
                
                self.logger.debug(f"備份配置: {config_file} -> {dst_path}")
    
    def rollback_to_point(self, rollback_id: str) -> bool:
        """回滾到指定點"""
        rollback_point = None
        for point in self.rollback_points:
            if point['id'] == rollback_id:
                rollback_point = point
                break
        
        if not rollback_point:
            self.logger.error(f"找不到回滾點: {rollback_id}")
            return False
        
        try:
            self.logger.info(f"開始回滾到: {rollback_point['name']}")
            
            backup_path = Path(rollback_point['backup_path'])
            if not backup_path.exists():
                self.logger.error(f"回滾備份不存在: {backup_path}")
                return False
            
            # 恢復配置文件
            for item in backup_path.iterdir():
                dst_path = Path(item.name)
                
                if item.is_file():
                    shutil.copy2(item, dst_path)
                elif item.is_dir():
                    if dst_path.exists():
                        shutil.rmtree(dst_path)
                    shutil.copytree(item, dst_path)
                
                self.logger.debug(f"恢復配置: {item} -> {dst_path}")
            
            self.logger.info("配置回滾完成")
            return True
            
        except Exception as e:
            self.logger.error(f"回滾失敗: {e}")
            return False


class AutomatedDeployment:
    """自動化部署系統"""
    
    def __init__(self, environment: str = "production", log_file: Optional[str] = None):
        self.environment = environment
        self.logger = DeploymentLogger(log_file)
        self.rollback_manager = RollbackManager(self.logger)
        self.progress_tracker = None
        
        # 部署步驟定義
        self.deployment_steps = self._define_deployment_steps()
        
        # 環境配置
        self.env_configs = {
            'development': {
                'compose_file': 'docker-compose.dev.yml',
                'env_file': '.env.dev',
                'build_args': ['--no-cache'],
                'health_check_timeout': 60
            },
            'testing': {
                'compose_file': 'docker-compose.test.yml',
                'env_file': '.env.test',
                'build_args': ['--no-cache'],
                'health_check_timeout': 30
            },
            'production': {
                'compose_file': 'docker-compose.prod.yml',
                'env_file': '.env',
                'build_args': ['--no-cache', '--pull'],
                'health_check_timeout': 120
            }
        }
    
    def _define_deployment_steps(self) -> List[DeploymentStep]:
        """定義部署步驟"""
        return [
            # 準備階段
            DeploymentStep(
                name="environment_check",
                description="檢查部署環境",
                stage=DeploymentStage.PREPARATION,
                function=self._check_environment,
                critical=True
            ),
            DeploymentStep(
                name="dependency_check",
                description="檢查依賴項",
                stage=DeploymentStage.PREPARATION,
                function=self._check_dependencies,
                critical=True
            ),
            
            # 預檢階段
            DeploymentStep(
                name="pre_deployment_validation",
                description="執行部署前驗證",
                stage=DeploymentStage.PRE_CHECKS,
                command="python scripts/pre_deployment_check.py --quiet",
                critical=True
            ),
            DeploymentStep(
                name="port_conflict_check",
                description="檢查端口衝突",
                stage=DeploymentStage.PRE_CHECKS,
                function=self._check_port_conflicts,
                critical=True
            ),
            
            # 備份階段
            DeploymentStep(
                name="create_backup",
                description="創建部署備份",
                stage=DeploymentStage.BACKUP,
                function=self._create_deployment_backup,
                critical=True
            ),
            
            # 構建階段
            DeploymentStep(
                name="stop_existing_services",
                description="停止現有服務",
                stage=DeploymentStage.BUILD,
                function=self._stop_existing_services,
                critical=False,
                rollback_function=self._start_services
            ),
            DeploymentStep(
                name="build_images",
                description="構建Docker映像",
                stage=DeploymentStage.BUILD,
                function=self._build_docker_images,
                timeout=600,
                critical=True
            ),
            
            # 部署階段
            DeploymentStep(
                name="deploy_services",
                description="部署服務",
                stage=DeploymentStage.DEPLOY,
                function=self._deploy_services,
                timeout=300,
                critical=True,
                rollback_function=self._rollback_services
            ),
            DeploymentStep(
                name="wait_for_services",
                description="等待服務啟動",
                stage=DeploymentStage.DEPLOY,
                function=self._wait_for_services,
                timeout=180,
                critical=True
            ),
            
            # 驗證階段
            DeploymentStep(
                name="health_check",
                description="執行健康檢查",
                stage=DeploymentStage.VALIDATION,
                function=self._perform_health_check,
                critical=True
            ),
            DeploymentStep(
                name="post_deployment_test",
                description="執行部署後測試",
                stage=DeploymentStage.VALIDATION,
                command="python scripts/post_deployment_test.py --quiet",
                critical=False
            ),
            
            # 清理階段
            DeploymentStep(
                name="cleanup",
                description="清理臨時文件",
                stage=DeploymentStage.CLEANUP,
                function=self._cleanup_deployment,
                critical=False
            )
        ]
    
    def add_progress_callback(self, callback: Callable[[DeploymentProgress], None]):
        """添加進度回調"""
        if self.progress_tracker:
            self.progress_tracker.add_callback(callback)
    
    def deploy(self) -> DeploymentResult:
        """執行部署"""
        start_time = datetime.now()
        self.logger.info(f"開始部署到 {self.environment} 環境")
        
        # 初始化進度追蹤
        self.progress_tracker = ProgressTracker(len(self.deployment_steps))
        
        steps_completed = 0
        rollback_performed = False
        rollback_success = False
        
        try:
            for i, step in enumerate(self.deployment_steps):
                self.progress_tracker.update_progress(
                    i, step.stage, DeploymentStatus.RUNNING, 
                    f"執行: {step.description}"
                )
                
                self.logger.info(f"步驟 {i+1}/{len(self.deployment_steps)}: {step.description}")
                
                # 執行步驟
                success = self._execute_step(step)
                
                if success:
                    steps_completed += 1
                    self.logger.info(f"步驟完成: {step.description}")
                else:
                    self.logger.error(f"步驟失敗: {step.description}")
                    
                    if step.critical:
                        self.logger.error("關鍵步驟失敗，開始回滾")
                        rollback_performed = True
                        rollback_success = self._perform_rollback(i)
                        
                        end_time = datetime.now()
                        return DeploymentResult(
                            success=False,
                            status=DeploymentStatus.ROLLED_BACK if rollback_success else DeploymentStatus.FAILED,
                            message=f"部署失敗於步驟: {step.description}",
                            start_time=start_time,
                            end_time=end_time,
                            duration=(end_time - start_time).total_seconds(),
                            steps_completed=steps_completed,
                            total_steps=len(self.deployment_steps),
                            logs=self.logger.get_logs(),
                            rollback_performed=rollback_performed,
                            rollback_success=rollback_success
                        )
                    else:
                        self.logger.warning(f"非關鍵步驟失敗，繼續部署: {step.description}")
            
            # 部署成功
            end_time = datetime.now()
            self.progress_tracker.update_progress(
                len(self.deployment_steps), DeploymentStage.CLEANUP, 
                DeploymentStatus.SUCCESS, "部署完成"
            )
            
            self.logger.info("部署成功完成")
            
            return DeploymentResult(
                success=True,
                status=DeploymentStatus.SUCCESS,
                message="部署成功完成",
                start_time=start_time,
                end_time=end_time,
                duration=(end_time - start_time).total_seconds(),
                steps_completed=steps_completed,
                total_steps=len(self.deployment_steps),
                logs=self.logger.get_logs(),
                rollback_performed=rollback_performed,
                rollback_success=rollback_success
            )
            
        except Exception as e:
            self.logger.error(f"部署過程中發生異常: {e}")
            
            # 嘗試回滾
            rollback_performed = True
            rollback_success = self._perform_rollback(steps_completed)
            
            end_time = datetime.now()
            return DeploymentResult(
                success=False,
                status=DeploymentStatus.ROLLED_BACK if rollback_success else DeploymentStatus.FAILED,
                message=f"部署異常: {str(e)}",
                start_time=start_time,
                end_time=end_time,
                duration=(end_time - start_time).total_seconds(),
                steps_completed=steps_completed,
                total_steps=len(self.deployment_steps),
                logs=self.logger.get_logs(),
                rollback_performed=rollback_performed,
                rollback_success=rollback_success
            )
    
    def _execute_step(self, step: DeploymentStep) -> bool:
        """執行部署步驟"""
        try:
            if step.function:
                return step.function()
            elif step.command:
                result = subprocess.run(
                    step.command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=step.timeout
                )
                
                if result.returncode == 0:
                    if result.stdout:
                        self.logger.debug(f"命令輸出: {result.stdout}")
                    return True
                else:
                    self.logger.error(f"命令失敗: {result.stderr}")
                    return False
            else:
                self.logger.warning(f"步驟沒有定義執行方法: {step.name}")
                return True
                
        except subprocess.TimeoutExpired:
            self.logger.error(f"步驟超時: {step.name}")
            return False
        except Exception as e:
            self.logger.error(f"步驟執行異常: {step.name} - {e}")
            return False
    
    def _perform_rollback(self, failed_step_index: int) -> bool:
        """執行回滾"""
        self.logger.info("開始執行回滾操作")
        
        try:
            # 執行步驟級回滾
            for i in range(failed_step_index - 1, -1, -1):
                step = self.deployment_steps[i]
                
                if step.rollback_function:
                    self.logger.info(f"回滾步驟: {step.description}")
                    try:
                        step.rollback_function()
                    except Exception as e:
                        self.logger.error(f"步驟回滾失敗: {step.description} - {e}")
                elif step.rollback_command:
                    self.logger.info(f"執行回滾命令: {step.rollback_command}")
                    try:
                        subprocess.run(step.rollback_command, shell=True, check=True)
                    except subprocess.CalledProcessError as e:
                        self.logger.error(f"回滾命令失敗: {step.rollback_command} - {e}")
            
            # 執行配置回滾
            if self.rollback_manager.rollback_points:
                latest_rollback = self.rollback_manager.rollback_points[-1]
                return self.rollback_manager.rollback_to_point(latest_rollback['id'])
            
            return True
            
        except Exception as e:
            self.logger.error(f"回滾過程中發生異常: {e}")
            return False
    
    # 步驟實現方法
    def _check_environment(self) -> bool:
        """檢查部署環境"""
        try:
            # 檢查Docker
            result = subprocess.run(['docker', '--version'], capture_output=True, text=True)
            if result.returncode != 0:
                self.logger.error("Docker未安裝或不可用")
                return False
            
            # 檢查Docker Compose
            result = subprocess.run(['docker-compose', '--version'], capture_output=True, text=True)
            if result.returncode != 0:
                self.logger.error("Docker Compose未安裝或不可用")
                return False
            
            # 檢查環境配置
            env_config = self.env_configs.get(self.environment)
            if not env_config:
                self.logger.error(f"不支援的環境: {self.environment}")
                return False
            
            # 檢查配置文件
            compose_file = env_config['compose_file']
            if not Path(compose_file).exists():
                self.logger.error(f"Docker Compose文件不存在: {compose_file}")
                return False
            
            self.logger.info("環境檢查通過")
            return True
            
        except Exception as e:
            self.logger.error(f"環境檢查失敗: {e}")
            return False
    
    def _check_dependencies(self) -> bool:
        """檢查依賴項"""
        try:
            # 檢查Python依賴
            if Path('requirements.txt').exists():
                self.logger.info("檢查Python依賴")
                # 這裡可以添加更詳細的依賴檢查
            
            # 檢查配置文件
            env_config = self.env_configs[self.environment]
            env_file = env_config['env_file']
            
            if not Path(env_file).exists():
                if Path('.env.example').exists():
                    shutil.copy('.env.example', env_file)
                    self.logger.info(f"創建環境文件: {env_file}")
                else:
                    self.logger.error(f"環境文件不存在: {env_file}")
                    return False
            
            self.logger.info("依賴檢查通過")
            return True
            
        except Exception as e:
            self.logger.error(f"依賴檢查失敗: {e}")
            return False
    
    def _check_port_conflicts(self) -> bool:
        """檢查端口衝突"""
        try:
            import socket
            
            # 常用端口列表
            ports_to_check = [8000, 27017, 6379, 9090, 3000, 9093, 8081]
            
            for port in ports_to_check:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(1)
                result = sock.connect_ex(('localhost', port))
                sock.close()
                
                if result == 0:
                    self.logger.warning(f"端口 {port} 已被佔用")
                    # 不將此視為致命錯誤，因為可能是現有服務
            
            self.logger.info("端口衝突檢查完成")
            return True
            
        except Exception as e:
            self.logger.error(f"端口衝突檢查失敗: {e}")
            return False
    
    def _create_deployment_backup(self) -> bool:
        """創建部署備份"""
        try:
            rollback_id = self.rollback_manager.create_rollback_point(
                "pre_deployment", 
                f"部署前備份 - {self.environment}"
            )
            
            self.rollback_manager.backup_configuration(rollback_id)
            self.logger.info("部署備份創建完成")
            return True
            
        except Exception as e:
            self.logger.error(f"創建部署備份失敗: {e}")
            return False
    
    def _stop_existing_services(self) -> bool:
        """停止現有服務"""
        try:
            env_config = self.env_configs[self.environment]
            compose_file = env_config['compose_file']
            
            result = subprocess.run(
                ['docker-compose', '-f', compose_file, 'down'],
                capture_output=True, text=True, timeout=60
            )
            
            if result.returncode == 0:
                self.logger.info("現有服務已停止")
                return True
            else:
                self.logger.warning(f"停止服務時有警告: {result.stderr}")
                return True  # 不將此視為致命錯誤
                
        except Exception as e:
            self.logger.error(f"停止現有服務失敗: {e}")
            return False
    
    def _build_docker_images(self) -> bool:
        """構建Docker映像"""
        try:
            env_config = self.env_configs[self.environment]
            compose_file = env_config['compose_file']
            build_args = env_config['build_args']
            
            cmd = ['docker-compose', '-f', compose_file, 'build'] + build_args
            
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=600
            )
            
            if result.returncode == 0:
                self.logger.info("Docker映像構建完成")
                return True
            else:
                self.logger.error(f"Docker映像構建失敗: {result.stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"構建Docker映像失敗: {e}")
            return False
    
    def _deploy_services(self) -> bool:
        """部署服務"""
        try:
            env_config = self.env_configs[self.environment]
            compose_file = env_config['compose_file']
            
            result = subprocess.run(
                ['docker-compose', '-f', compose_file, 'up', '-d'],
                capture_output=True, text=True, timeout=300
            )
            
            if result.returncode == 0:
                self.logger.info("服務部署完成")
                return True
            else:
                self.logger.error(f"服務部署失敗: {result.stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"部署服務失敗: {e}")
            return False
    
    def _wait_for_services(self) -> bool:
        """等待服務啟動"""
        try:
            env_config = self.env_configs[self.environment]
            timeout = env_config['health_check_timeout']
            
            self.logger.info(f"等待服務啟動 (超時: {timeout}秒)")
            
            start_time = time.time()
            while time.time() - start_time < timeout:
                # 檢查容器狀態
                result = subprocess.run(
                    ['docker-compose', 'ps', '--services', '--filter', 'status=running'],
                    capture_output=True, text=True
                )
                
                if result.returncode == 0:
                    running_services = result.stdout.strip().split('\n')
                    if len(running_services) > 0 and running_services[0]:
                        self.logger.info(f"檢測到 {len(running_services)} 個運行中的服務")
                        time.sleep(10)  # 額外等待時間確保服務完全啟動
                        return True
                
                time.sleep(5)
            
            self.logger.error("服務啟動超時")
            return False
            
        except Exception as e:
            self.logger.error(f"等待服務啟動失敗: {e}")
            return False
    
    def _perform_health_check(self) -> bool:
        """執行健康檢查"""
        try:
            import requests
            
            # 基本健康檢查端點
            health_endpoints = [
                'http://localhost:8000/health',
                'http://localhost:9090/-/healthy',
                'http://localhost:3000/api/health'
            ]
            
            healthy_services = 0
            for endpoint in health_endpoints:
                try:
                    response = requests.get(endpoint, timeout=10)
                    if response.status_code == 200:
                        healthy_services += 1
                        self.logger.debug(f"健康檢查通過: {endpoint}")
                    else:
                        self.logger.warning(f"健康檢查異常: {endpoint} - HTTP {response.status_code}")
                except requests.RequestException:
                    self.logger.warning(f"健康檢查失敗: {endpoint}")
            
            if healthy_services > 0:
                self.logger.info(f"健康檢查完成: {healthy_services}/{len(health_endpoints)} 服務健康")
                return True
            else:
                self.logger.error("所有服務健康檢查都失敗")
                return False
                
        except Exception as e:
            self.logger.error(f"健康檢查失敗: {e}")
            return False
    
    def _cleanup_deployment(self) -> bool:
        """清理部署"""
        try:
            # 清理未使用的Docker映像
            subprocess.run(['docker', 'image', 'prune', '-f'], capture_output=True)
            
            # 清理臨時文件
            temp_files = ['*.tmp', '*.log.old']
            for pattern in temp_files:
                for file_path in Path('.').glob(pattern):
                    try:
                        file_path.unlink()
                    except Exception:
                        pass
            
            self.logger.info("部署清理完成")
            return True
            
        except Exception as e:
            self.logger.error(f"部署清理失敗: {e}")
            return False
    
    def _start_services(self):
        """啟動服務（回滾用）"""
        try:
            env_config = self.env_configs[self.environment]
            compose_file = env_config['compose_file']
            
            subprocess.run(
                ['docker-compose', '-f', compose_file, 'up', '-d'],
                capture_output=True, text=True, timeout=300
            )
            
        except Exception as e:
            self.logger.error(f"啟動服務失敗: {e}")
    
    def _rollback_services(self):
        """回滾服務"""
        try:
            env_config = self.env_configs[self.environment]
            compose_file = env_config['compose_file']
            
            # 停止當前服務
            subprocess.run(
                ['docker-compose', '-f', compose_file, 'down'],
                capture_output=True, text=True, timeout=60
            )
            
        except Exception as e:
            self.logger.error(f"回滾服務失敗: {e}")


def create_progress_display():
    """創建進度顯示回調"""
    def display_progress(progress: DeploymentProgress):
        percentage = (progress.current_step / progress.total_steps) * 100
        bar_length = 40
        filled_length = int(bar_length * progress.current_step // progress.total_steps)
        bar = '█' * filled_length + '-' * (bar_length - filled_length)
        
        print(f'\r進度: |{bar}| {percentage:.1f}% ({progress.current_step}/{progress.total_steps}) - {progress.message}', end='')
        
        if progress.status == DeploymentStatus.SUCCESS:
            print()  # 換行
    
    return display_progress
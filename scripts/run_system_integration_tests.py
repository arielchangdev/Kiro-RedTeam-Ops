#!/usr/bin/env python3
"""
系統整合測試執行腳本
System Integration Test Runner
Requirements: 2.4, 7.1, 7.2 - Complete system testing and validation
"""
import os
import sys
import subprocess
import json
import time
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional


class SystemIntegrationTestRunner:
    """系統整合測試執行器"""
    
    def __init__(self, config_file: Optional[str] = None):
        self.config = self._load_config(config_file)
        self.results = {
            'start_time': datetime.now(),
            'test_suites': {},
            'overall_status': 'running',
            'errors': []
        }
        
        # 確保結果目錄存在
        self.results_dir = Path('tests/integration/results')
        self.results_dir.mkdir(parents=True, exist_ok=True)
        
        self.stress_results_dir = Path('tests/stress/results')
        self.stress_results_dir.mkdir(parents=True, exist_ok=True)
    
    def _load_config(self, config_file: Optional[str]) -> Dict[str, Any]:
        """載入測試配置"""
        default_config = {
            'test_suites': {
                'full_system_integration': {
                    'enabled': True,
                    'timeout': 1800,  # 30 minutes
                    'test_file': 'tests/integration/test_full_system_integration.py'
                },
                'stress_and_stability': {
                    'enabled': True,
                    'timeout': 3600,  # 1 hour
                    'test_file': 'tests/stress/test_system_stress_and_stability.py'
                },
                'e2e_workflows': {
                    'enabled': True,
                    'timeout': 900,  # 15 minutes
                    'test_file': 'tests/e2e/test_complete_red_team_flow.py'
                },
                'api_integration': {
                    'enabled': True,
                    'timeout': 600,  # 10 minutes
                    'test_file': 'tests/e2e/test_api_integration.py'
                },
                'performance_benchmarks': {
                    'enabled': True,
                    'timeout': 900,  # 15 minutes
                    'test_file': 'tests/performance/test_system_benchmarks.py'
                }
            },
            'reporting': {
                'generate_html_report': True,
                'generate_json_report': True,
                'save_detailed_logs': True
            },
            'environment': {
                'setup_required': True,
                'cleanup_after_tests': True,
                'preserve_test_data': False
            }
        }
        
        if config_file and Path(config_file).exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                # 合併配置
                default_config.update(user_config)
        
        return default_config
    
    def run_all_tests(self) -> Dict[str, Any]:
        """執行所有整合測試"""
        print("🚀 開始執行系統整合測試...")
        print(f"測試開始時間: {self.results['start_time']}")
        
        try:
            # 設置測試環境
            if self.config['environment']['setup_required']:
                self._setup_test_environment()
            
            # 執行各個測試套件
            for suite_name, suite_config in self.config['test_suites'].items():
                if suite_config['enabled']:
                    print(f"\n📋 執行測試套件: {suite_name}")
                    suite_result = self._run_test_suite(suite_name, suite_config)
                    self.results['test_suites'][suite_name] = suite_result
                else:
                    print(f"⏭️  跳過測試套件: {suite_name} (已停用)")
            
            # 分析整體結果
            self._analyze_overall_results()
            
            # 生成報告
            if self.config['reporting']['generate_html_report']:
                self._generate_html_report()
            
            if self.config['reporting']['generate_json_report']:
                self._generate_json_report()
            
        except Exception as e:
            self.results['errors'].append(str(e))
            self.results['overall_status'] = 'failed'
            print(f"❌ 測試執行失敗: {e}")
        
        finally:
            # 清理測試環境
            if self.config['environment']['cleanup_after_tests']:
                self._cleanup_test_environment()
            
            self.results['end_time'] = datetime.now()
            self.results['total_duration'] = (
                self.results['end_time'] - self.results['start_time']
            ).total_seconds()
        
        return self.results
    
    def _setup_test_environment(self):
        """設置測試環境"""
        print("🔧 設置測試環境...")
        
        # 檢查Python依賴
        required_packages = ['pytest', 'pytest-asyncio', 'psutil']
        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
            except ImportError:
                print(f"⚠️  缺少必要套件: {package}")
                subprocess.run([sys.executable, '-m', 'pip', 'install', package])
        
        # 檢查測試檔案存在
        for suite_name, suite_config in self.config['test_suites'].items():
            test_file = Path(suite_config['test_file'])
            if not test_file.exists():
                raise FileNotFoundError(f"測試檔案不存在: {test_file}")
        
        print("✅ 測試環境設置完成")
    
    def _run_test_suite(self, suite_name: str, suite_config: Dict[str, Any]) -> Dict[str, Any]:
        """執行單個測試套件"""
        test_file = suite_config['test_file']
        timeout = suite_config['timeout']
        
        suite_result = {
            'start_time': datetime.now(),
            'status': 'running',
            'test_file': test_file,
            'timeout': timeout,
            'output': '',
            'errors': [],
            'test_results': {}
        }
        
        try:
            # 構建pytest命令
            cmd = [
                sys.executable, '-m', 'pytest',
                test_file,
                '-v',
                '--tb=short'
            ]
            
            # 執行測試
            print(f"  執行命令: {' '.join(cmd)}")
            
            start_time = time.time()
            process = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=Path.cwd()
            )
            end_time = time.time()
            
            suite_result['duration'] = end_time - start_time
            suite_result['return_code'] = process.returncode
            suite_result['output'] = process.stdout
            suite_result['stderr'] = process.stderr
            
            # 解析測試結果
            json_report_file = self.results_dir / f'{suite_name}_results.json'
            if json_report_file.exists():
                with open(json_report_file, 'r', encoding='utf-8') as f:
                    test_data = json.load(f)
                    suite_result['test_results'] = test_data
            
            # 判斷測試狀態
            if process.returncode == 0:
                suite_result['status'] = 'passed'
                print(f"  ✅ 測試套件 {suite_name} 通過")
            else:
                suite_result['status'] = 'failed'
                suite_result['errors'].append(f"測試失敗，返回碼: {process.returncode}")
                print(f"  ❌ 測試套件 {suite_name} 失敗")
                
                if process.stderr:
                    print(f"  錯誤輸出: {process.stderr}")
        
        except subprocess.TimeoutExpired:
            suite_result['status'] = 'timeout'
            suite_result['errors'].append(f"測試超時 ({timeout}秒)")
            print(f"  ⏰ 測試套件 {suite_name} 超時")
        
        except Exception as e:
            suite_result['status'] = 'error'
            suite_result['errors'].append(str(e))
            print(f"  💥 測試套件 {suite_name} 執行錯誤: {e}")
        
        finally:
            suite_result['end_time'] = datetime.now()
        
        return suite_result
    
    def _analyze_overall_results(self):
        """分析整體測試結果"""
        total_suites = len(self.results['test_suites'])
        passed_suites = sum(1 for result in self.results['test_suites'].values() 
                           if result['status'] == 'passed')
        failed_suites = sum(1 for result in self.results['test_suites'].values() 
                           if result['status'] == 'failed')
        timeout_suites = sum(1 for result in self.results['test_suites'].values() 
                            if result['status'] == 'timeout')
        error_suites = sum(1 for result in self.results['test_suites'].values() 
                          if result['status'] == 'error')
        
        self.results['summary'] = {
            'total_suites': total_suites,
            'passed_suites': passed_suites,
            'failed_suites': failed_suites,
            'timeout_suites': timeout_suites,
            'error_suites': error_suites,
            'success_rate': passed_suites / total_suites if total_suites > 0 else 0
        }
        
        # 判斷整體狀態
        if passed_suites == total_suites:
            self.results['overall_status'] = 'passed'
        elif failed_suites > 0 or error_suites > 0:
            self.results['overall_status'] = 'failed'
        elif timeout_suites > 0:
            self.results['overall_status'] = 'timeout'
        else:
            self.results['overall_status'] = 'unknown'
        
        print(f"\n📊 測試結果摘要:")
        print(f"  總測試套件: {total_suites}")
        print(f"  通過: {passed_suites}")
        print(f"  失敗: {failed_suites}")
        print(f"  超時: {timeout_suites}")
        print(f"  錯誤: {error_suites}")
        print(f"  成功率: {self.results['summary']['success_rate']:.1%}")
        print(f"  整體狀態: {self.results['overall_status']}")
    
    def _generate_html_report(self):
        """生成HTML報告"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = self.results_dir / f'integration_test_report_{timestamp}.html'
        
        html_content = self._create_html_report_content()
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"📄 HTML報告已生成: {report_file}")
    
    def _create_html_report_content(self) -> str:
        """創建HTML報告內容"""
        summary = self.results.get('summary', {})
        
        html = f"""
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>系統整合測試報告</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
        .summary {{ margin: 20px 0; }}
        .test-suite {{ margin: 10px 0; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }}
        .passed {{ background-color: #d4edda; }}
        .failed {{ background-color: #f8d7da; }}
        .timeout {{ background-color: #fff3cd; }}
        .error {{ background-color: #f5c6cb; }}
        .details {{ margin-top: 10px; font-size: 0.9em; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Red Team Automation 系統整合測試報告</h1>
        <p>測試時間: {self.results['start_time']} - {self.results.get('end_time', '進行中')}</p>
        <p>總執行時間: {self.results.get('total_duration', 0):.2f} 秒</p>
        <p>整體狀態: <strong>{self.results['overall_status']}</strong></p>
    </div>
    
    <div class="summary">
        <h2>測試摘要</h2>
        <ul>
            <li>總測試套件: {summary.get('total_suites', 0)}</li>
            <li>通過: {summary.get('passed_suites', 0)}</li>
            <li>失敗: {summary.get('failed_suites', 0)}</li>
            <li>超時: {summary.get('timeout_suites', 0)}</li>
            <li>錯誤: {summary.get('error_suites', 0)}</li>
            <li>成功率: {summary.get('success_rate', 0):.1%}</li>
        </ul>
    </div>
    
    <div class="test-suites">
        <h2>測試套件詳情</h2>
"""
        
        for suite_name, suite_result in self.results['test_suites'].items():
            status_class = suite_result['status']
            html += f"""
        <div class="test-suite {status_class}">
            <h3>{suite_name}</h3>
            <p>狀態: <strong>{suite_result['status']}</strong></p>
            <p>測試檔案: {suite_result['test_file']}</p>
            <p>執行時間: {suite_result.get('duration', 0):.2f} 秒</p>
            
            <div class="details">
"""
            
            if suite_result.get('errors'):
                html += "<h4>錯誤:</h4><ul>"
                for error in suite_result['errors']:
                    html += f"<li>{error}</li>"
                html += "</ul>"
            
            if suite_result.get('stderr'):
                html += f"<h4>錯誤輸出:</h4><pre>{suite_result['stderr']}</pre>"
            
            html += """
            </div>
        </div>
"""
        
        html += """
    </div>
</body>
</html>
"""
        return html
    
    def _generate_json_report(self):
        """生成JSON報告"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = self.results_dir / f'integration_test_results_{timestamp}.json'
        
        # 序列化結果
        serializable_results = self._make_serializable(self.results)
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(serializable_results, f, indent=2, ensure_ascii=False)
        
        print(f"📄 JSON報告已生成: {report_file}")
    
    def _make_serializable(self, obj):
        """將物件轉換為可序列化格式"""
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif isinstance(obj, dict):
            return {key: self._make_serializable(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self._make_serializable(item) for item in obj]
        else:
            return obj
    
    def _cleanup_test_environment(self):
        """清理測試環境"""
        print("🧹 清理測試環境...")
        
        if not self.config['environment']['preserve_test_data']:
            # 清理臨時檔案
            temp_patterns = ['*.tmp', '*.temp', 'test_*.json']
            for pattern in temp_patterns:
                for temp_file in Path('.').glob(pattern):
                    try:
                        temp_file.unlink()
                    except:
                        pass
        
        print("✅ 測試環境清理完成")


def main():
    """主函數"""
    parser = argparse.ArgumentParser(description='Red Team Automation 系統整合測試執行器')
    parser.add_argument('--config', '-c', help='測試配置檔案路徑')
    parser.add_argument('--suite', '-s', help='指定要執行的測試套件')
    parser.add_argument('--timeout', '-t', type=int, help='測試超時時間（秒）')
    parser.add_argument('--no-cleanup', action='store_true', help='測試後不清理環境')
    
    args = parser.parse_args()
    
    # 創建測試執行器
    runner = SystemIntegrationTestRunner(args.config)
    
    # 應用命令列參數
    if args.suite:
        # 只執行指定的測試套件
        for suite_name in runner.config['test_suites']:
            if suite_name != args.suite:
                runner.config['test_suites'][suite_name]['enabled'] = False
    
    if args.timeout:
        # 設置超時時間
        for suite_config in runner.config['test_suites'].values():
            suite_config['timeout'] = args.timeout
    
    if args.no_cleanup:
        runner.config['environment']['cleanup_after_tests'] = False
    
    # 執行測試
    results = runner.run_all_tests()
    
    # 返回適當的退出碼
    if results['overall_status'] == 'passed':
        print("\n🎉 所有測試通過！")
        sys.exit(0)
    else:
        print(f"\n💥 測試失敗，狀態: {results['overall_status']}")
        sys.exit(1)


if __name__ == '__main__':
    main()
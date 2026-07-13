#!/usr/bin/env python3
"""
系統效能調優腳本
System Performance Tuning Script
Requirements: 7.1, 7.3 - System performance optimization and parameter tuning
"""
import os
import sys
import json
import yaml
import psutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional


class SystemPerformanceTuner:
    """系統效能調優器"""
    
    def __init__(self):
        self.tuning_results = {
            'start_time': datetime.now(),
            'optimizations': {},
            'recommendations': [],
            'system_info': self._get_system_info()
        }
        
        # 效能調優配置
        self.tuning_config = {
            'docker_optimization': {
                'memory_limits': {
                    'redteam-api': '1024m',
                    'mongodb': '512m',
                    'redis': '256m',
                    'prometheus': '384m',
                    'grafana': '192m'
                },
                'cpu_limits': {
                    'redteam-api': '1.0',
                    'mongodb': '0.8',
                    'redis': '0.5',
                    'prometheus': '0.6',
                    'grafana': '0.4'
                }
            },
            'database_optimization': {
                'mongodb': {
                    'connection_pool_size': 20,
                    'max_idle_time': 300,
                    'server_selection_timeout': 5000,
                    'cache_size_gb': 0.5
                },
                'redis': {
                    'max_memory': '256mb',
                    'max_memory_policy': 'allkeys-lru',
                    'timeout': 300,
                    'tcp_keepalive': 60
                }
            },
            'monitoring_optimization': {
                'prometheus': {
                    'scrape_interval': '30s',
                    'evaluation_interval': '30s',
                    'retention_time': '15d',
                    'max_samples_per_send': 1000
                },
                'grafana': {
                    'cache_ttl': '1h',
                    'query_timeout': '30s',
                    'max_data_points': 1000
                }
            },
            'api_optimization': {
                'uvicorn': {
                    'workers': min(4, psutil.cpu_count()),
                    'max_requests': 1000,
                    'timeout_keep_alive': 5,
                    'limit_concurrency': 100
                }
            }
        }
    
    def _get_system_info(self) -> Dict[str, Any]:
        """獲取系統資訊"""
        return {
            'cpu_count': psutil.cpu_count(),
            'memory_total_gb': psutil.virtual_memory().total / (1024**3),
            'disk_total_gb': psutil.disk_usage('/').total / (1024**3),
            'platform': sys.platform,
            'python_version': sys.version
        }
    
    def optimize_system_performance(self) -> Dict[str, Any]:
        """執行系統效能優化"""
        print("🚀 開始系統效能調優...")
        
        try:
            # Docker容器資源優化
            docker_result = self._optimize_docker_resources()
            self.tuning_results['optimizations']['docker'] = docker_result
            
            # 資料庫效能優化
            database_result = self._optimize_database_performance()
            self.tuning_results['optimizations']['database'] = database_result
            
            # 監控系統優化
            monitoring_result = self._optimize_monitoring_system()
            self.tuning_results['optimizations']['monitoring'] = monitoring_result
            
            # API服務優化
            api_result = self._optimize_api_service()
            self.tuning_results['optimizations']['api'] = api_result
            
            # 系統級優化
            system_result = self._optimize_system_level()
            self.tuning_results['optimizations']['system'] = system_result
            
            # 生成優化建議
            self._generate_optimization_recommendations()
            
            # 保存調優結果
            self._save_tuning_results()
            
            self.tuning_results['status'] = 'completed'
            print("✅ 系統效能調優完成")
            
        except Exception as e:
            self.tuning_results['status'] = 'failed'
            self.tuning_results['error'] = str(e)
            print(f"❌ 系統效能調優失敗: {e}")
        
        finally:
            self.tuning_results['end_time'] = datetime.now()
        
        return self.tuning_results
    
    def _optimize_docker_resources(self) -> Dict[str, Any]:
        """優化Docker容器資源配置"""
        print("🐳 優化Docker容器資源...")
        
        optimization_result = {
            'status': 'success',
            'changes': [],
            'recommendations': []
        }
        
        try:
            # 讀取現有的docker-compose配置
            compose_files = [
                'docker-compose.yml',
                'docker-compose.optimized.yml',
                'docker-compose.prod.yml'
            ]
            
            for compose_file in compose_files:
                if Path(compose_file).exists():
                    result = self._update_docker_compose_resources(compose_file)
                    optimization_result['changes'].extend(result['changes'])
            
            # 生成優化的Docker Compose配置
            self._generate_optimized_compose_config()
            optimization_result['changes'].append('Generated optimized docker-compose configuration')
            
        except Exception as e:
            optimization_result['status'] = 'failed'
            optimization_result['error'] = str(e)
        
        return optimization_result
    
    def _update_docker_compose_resources(self, compose_file: str) -> Dict[str, Any]:
        """更新Docker Compose資源配置"""
        result = {'changes': []}
        
        try:
            with open(compose_file, 'r', encoding='utf-8') as f:
                compose_data = yaml.safe_load(f)
            
            # 更新服務資源限制
            if 'services' in compose_data:
                for service_name, service_config in compose_data['services'].items():
                    if service_name in self.tuning_config['docker_optimization']['memory_limits']:
                        # 添加或更新資源限制
                        if 'deploy' not in service_config:
                            service_config['deploy'] = {}
                        if 'resources' not in service_config['deploy']:
                            service_config['deploy']['resources'] = {}
                        if 'limits' not in service_config['deploy']['resources']:
                            service_config['deploy']['resources']['limits'] = {}
                        
                        # 設置記憶體限制
                        memory_limit = self.tuning_config['docker_optimization']['memory_limits'][service_name]
                        service_config['deploy']['resources']['limits']['memory'] = memory_limit
                        
                        # 設置CPU限制
                        if service_name in self.tuning_config['docker_optimization']['cpu_limits']:
                            cpu_limit = self.tuning_config['docker_optimization']['cpu_limits'][service_name]
                            service_config['deploy']['resources']['limits']['cpus'] = cpu_limit
                        
                        result['changes'].append(f'Updated resource limits for {service_name}')
            
            # 保存更新的配置
            backup_file = f"{compose_file}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            Path(compose_file).rename(backup_file)
            
            with open(compose_file, 'w', encoding='utf-8') as f:
                yaml.dump(compose_data, f, default_flow_style=False, allow_unicode=True)
            
            result['changes'].append(f'Updated {compose_file} with optimized resource limits')
            
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _generate_optimized_compose_config(self):
        """生成優化的Docker Compose配置"""
        optimized_config = {
            'version': '3.8',
            'services': {
                'redteam-api': {
                    'image': 'redteam-automation:latest',
                    'container_name': 'redteam-api-optimized',
                    'ports': ['8000:8000'],
                    'environment': [
                        'WORKERS=4',
                        'MAX_REQUESTS=1000',
                        'TIMEOUT_KEEP_ALIVE=5'
                    ],
                    'deploy': {
                        'resources': {
                            'limits': {
                                'memory': '1024m',
                                'cpus': '1.0'
                            },
                            'reservations': {
                                'memory': '512m',
                                'cpus': '0.5'
                            }
                        }
                    },
                    'healthcheck': {
                        'test': ['CMD', 'curl', '-f', 'http://localhost:8000/health'],
                        'interval': '30s',
                        'timeout': '10s',
                        'retries': 3,
                        'start_period': '40s'
                    }
                },
                'mongodb': {
                    'image': 'mongo:5.0',
                    'container_name': 'mongodb-optimized',
                    'ports': ['27017:27017'],
                    'command': [
                        'mongod',
                        '--wiredTigerCacheSizeGB', '0.5',
                        '--wiredTigerCollectionBlockCompressor', 'snappy'
                    ],
                    'deploy': {
                        'resources': {
                            'limits': {
                                'memory': '512m',
                                'cpus': '0.8'
                            }
                        }
                    }
                },
                'redis': {
                    'image': 'redis:7-alpine',
                    'container_name': 'redis-optimized',
                    'ports': ['6379:6379'],
                    'command': [
                        'redis-server',
                        '--maxmemory', '256mb',
                        '--maxmemory-policy', 'allkeys-lru',
                        '--timeout', '300'
                    ],
                    'deploy': {
                        'resources': {
                            'limits': {
                                'memory': '256m',
                                'cpus': '0.5'
                            }
                        }
                    }
                },
                'prometheus': {
                    'image': 'prom/prometheus:latest',
                    'container_name': 'prometheus-optimized',
                    'ports': ['9090:9090'],
                    'command': [
                        '--config.file=/etc/prometheus/prometheus.yml',
                        '--storage.tsdb.path=/prometheus',
                        '--storage.tsdb.retention.time=15d',
                        '--web.console.libraries=/etc/prometheus/console_libraries',
                        '--web.console.templates=/etc/prometheus/consoles'
                    ],
                    'deploy': {
                        'resources': {
                            'limits': {
                                'memory': '384m',
                                'cpus': '0.6'
                            }
                        }
                    }
                }
            },
            'networks': {
                'redteam-network': {
                    'driver': 'bridge'
                }
            }
        }
        
        # 保存優化配置
        with open('docker-compose.performance-optimized.yml', 'w', encoding='utf-8') as f:
            yaml.dump(optimized_config, f, default_flow_style=False, allow_unicode=True)
    
    def _optimize_database_performance(self) -> Dict[str, Any]:
        """優化資料庫效能"""
        print("🗄️ 優化資料庫效能...")
        
        optimization_result = {
            'status': 'success',
            'changes': [],
            'recommendations': []
        }
        
        try:
            # MongoDB優化配置
            mongodb_config = self._generate_mongodb_optimization_config()
            optimization_result['changes'].append('Generated MongoDB optimization configuration')
            
            # Redis優化配置
            redis_config = self._generate_redis_optimization_config()
            optimization_result['changes'].append('Generated Redis optimization configuration')
            
            # 資料庫連接池優化
            connection_pool_config = self._generate_connection_pool_config()
            optimization_result['changes'].append('Generated database connection pool configuration')
            
        except Exception as e:
            optimization_result['status'] = 'failed'
            optimization_result['error'] = str(e)
        
        return optimization_result
    
    def _generate_mongodb_optimization_config(self) -> Dict[str, Any]:
        """生成MongoDB優化配置"""
        config = {
            'storage': {
                'wiredTiger': {
                    'engineConfig': {
                        'cacheSizeGB': 0.5
                    },
                    'collectionConfig': {
                        'blockCompressor': 'snappy'
                    }
                }
            },
            'net': {
                'maxIncomingConnections': 100,
                'compression': {
                    'compressors': ['snappy', 'zstd']
                }
            },
            'operationProfiling': {
                'mode': 'slowOp',
                'slowOpThresholdMs': 100
            }
        }
        
        # 保存配置
        config_dir = Path('config/database')
        config_dir.mkdir(parents=True, exist_ok=True)
        
        with open(config_dir / 'mongodb-optimized.conf', 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False)
        
        return config
    
    def _generate_redis_optimization_config(self) -> Dict[str, Any]:
        """生成Redis優化配置"""
        config_lines = [
            '# Redis Performance Optimization Configuration',
            'maxmemory 256mb',
            'maxmemory-policy allkeys-lru',
            'timeout 300',
            'tcp-keepalive 60',
            'save 900 1',
            'save 300 10',
            'save 60 10000',
            'rdbcompression yes',
            'rdbchecksum yes',
            'stop-writes-on-bgsave-error yes'
        ]
        
        # 保存配置
        config_dir = Path('config/database')
        config_dir.mkdir(parents=True, exist_ok=True)
        
        with open(config_dir / 'redis-optimized.conf', 'w', encoding='utf-8') as f:
            f.write('\n'.join(config_lines))
        
        return {'config_lines': len(config_lines)}
    
    def _generate_connection_pool_config(self) -> Dict[str, Any]:
        """生成資料庫連接池配置"""
        config = {
            'mongodb': {
                'max_pool_size': 20,
                'min_pool_size': 5,
                'max_idle_time_ms': 300000,
                'server_selection_timeout_ms': 5000,
                'socket_timeout_ms': 10000,
                'connect_timeout_ms': 5000
            },
            'redis': {
                'max_connections': 50,
                'retry_on_timeout': True,
                'health_check_interval': 30,
                'socket_timeout': 5,
                'socket_connect_timeout': 5
            }
        }
        
        # 保存配置
        config_dir = Path('config/database')
        config_dir.mkdir(parents=True, exist_ok=True)
        
        with open(config_dir / 'connection-pool-optimized.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        return config
    
    def _optimize_monitoring_system(self) -> Dict[str, Any]:
        """優化監控系統"""
        print("📊 優化監控系統...")
        
        optimization_result = {
            'status': 'success',
            'changes': [],
            'recommendations': []
        }
        
        try:
            # Prometheus優化配置
            prometheus_config = self._generate_prometheus_optimization_config()
            optimization_result['changes'].append('Generated Prometheus optimization configuration')
            
            # Grafana優化配置
            grafana_config = self._generate_grafana_optimization_config()
            optimization_result['changes'].append('Generated Grafana optimization configuration')
            
        except Exception as e:
            optimization_result['status'] = 'failed'
            optimization_result['error'] = str(e)
        
        return optimization_result
    
    def _generate_prometheus_optimization_config(self) -> Dict[str, Any]:
        """生成Prometheus優化配置"""
        config = {
            'global': {
                'scrape_interval': '30s',
                'evaluation_interval': '30s',
                'scrape_timeout': '10s'
            },
            'rule_files': [
                'rules/optimized_alerts.yml'
            ],
            'scrape_configs': [
                {
                    'job_name': 'redteam-api',
                    'static_configs': [
                        {'targets': ['redteam-api:8000']}
                    ],
                    'scrape_interval': '30s',
                    'metrics_path': '/metrics'
                },
                {
                    'job_name': 'mongodb',
                    'static_configs': [
                        {'targets': ['mongodb:27017']}
                    ],
                    'scrape_interval': '60s'
                },
                {
                    'job_name': 'redis',
                    'static_configs': [
                        {'targets': ['redis:6379']}
                    ],
                    'scrape_interval': '60s'
                }
            ]
        }
        
        # 保存配置
        config_dir = Path('docker/prometheus')
        config_dir.mkdir(parents=True, exist_ok=True)
        
        with open(config_dir / 'prometheus-optimized.yml', 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False)
        
        return config
    
    def _generate_grafana_optimization_config(self) -> Dict[str, Any]:
        """生成Grafana優化配置"""
        config = {
            'server': {
                'http_port': 3000,
                'enable_gzip': True
            },
            'database': {
                'type': 'sqlite3',
                'path': 'grafana.db',
                'cache_mode': 'shared'
            },
            'session': {
                'provider': 'memory',
                'cookie_name': 'grafana_sess',
                'session_life_time': 86400
            },
            'dataproxy': {
                'timeout': 30,
                'keep_alive_seconds': 30
            },
            'analytics': {
                'reporting_enabled': False,
                'check_for_updates': False
            },
            'security': {
                'admin_user': 'admin',
                'admin_password': 'admin123',
                'secret_key': 'SW2YcwTIb9zpOOhoPsMm'
            }
        }
        
        # 保存配置
        config_dir = Path('docker/grafana')
        config_dir.mkdir(parents=True, exist_ok=True)
        
        with open(config_dir / 'grafana-optimized.ini', 'w', encoding='utf-8') as f:
            for section, settings in config.items():
                f.write(f'[{section}]\n')
                for key, value in settings.items():
                    f.write(f'{key} = {value}\n')
                f.write('\n')
        
        return config
    
    def _optimize_api_service(self) -> Dict[str, Any]:
        """優化API服務"""
        print("🔌 優化API服務...")
        
        optimization_result = {
            'status': 'success',
            'changes': [],
            'recommendations': []
        }
        
        try:
            # 生成優化的API配置
            api_config = self._generate_api_optimization_config()
            optimization_result['changes'].append('Generated API service optimization configuration')
            
            # 生成Uvicorn優化配置
            uvicorn_config = self._generate_uvicorn_optimization_config()
            optimization_result['changes'].append('Generated Uvicorn optimization configuration')
            
        except Exception as e:
            optimization_result['status'] = 'failed'
            optimization_result['error'] = str(e)
        
        return optimization_result
    
    def _generate_api_optimization_config(self) -> Dict[str, Any]:
        """生成API優化配置"""
        config = {
            'server': {
                'host': '0.0.0.0',
                'port': 8000,
                'workers': min(4, psutil.cpu_count()),
                'max_requests': 1000,
                'max_requests_jitter': 100,
                'timeout_keep_alive': 5,
                'limit_concurrency': 100
            },
            'database': {
                'pool_size': 20,
                'max_overflow': 10,
                'pool_timeout': 30,
                'pool_recycle': 3600
            },
            'cache': {
                'backend': 'redis',
                'default_timeout': 300,
                'key_prefix': 'redteam_cache'
            },
            'logging': {
                'level': 'INFO',
                'format': 'json',
                'rotation': '100MB'
            }
        }
        
        # 保存配置
        config_dir = Path('config/api')
        config_dir.mkdir(parents=True, exist_ok=True)
        
        with open(config_dir / 'api-optimized.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        return config
    
    def _generate_uvicorn_optimization_config(self) -> Dict[str, Any]:
        """生成Uvicorn優化配置"""
        config = {
            'host': '0.0.0.0',
            'port': 8000,
            'workers': min(4, psutil.cpu_count()),
            'worker_class': 'uvicorn.workers.UvicornWorker',
            'max_requests': 1000,
            'max_requests_jitter': 100,
            'timeout': 30,
            'keepalive': 5,
            'limit_concurrency': 100,
            'backlog': 2048
        }
        
        # 保存配置
        config_dir = Path('config/api')
        config_dir.mkdir(parents=True, exist_ok=True)
        
        with open(config_dir / 'uvicorn-optimized.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        return config
    
    def _optimize_system_level(self) -> Dict[str, Any]:
        """系統級優化"""
        print("⚙️ 執行系統級優化...")
        
        optimization_result = {
            'status': 'success',
            'changes': [],
            'recommendations': []
        }
        
        try:
            # 生成系統優化腳本
            self._generate_system_optimization_script()
            optimization_result['changes'].append('Generated system optimization script')
            
            # 生成環境變數優化配置
            env_config = self._generate_environment_optimization()
            optimization_result['changes'].append('Generated environment optimization configuration')
            
        except Exception as e:
            optimization_result['status'] = 'failed'
            optimization_result['error'] = str(e)
        
        return optimization_result
    
    def _generate_system_optimization_script(self):
        """生成系統優化腳本"""
        script_content = '''#!/bin/bash
# 系統效能優化腳本
# System Performance Optimization Script

echo "🚀 開始系統效能優化..."

# 設置系統參數
echo "⚙️ 設置系統參數..."

# 增加檔案描述符限制
echo "* soft nofile 65536" >> /etc/security/limits.conf
echo "* hard nofile 65536" >> /etc/security/limits.conf

# 優化網路參數
sysctl -w net.core.somaxconn=65535
sysctl -w net.core.netdev_max_backlog=5000
sysctl -w net.ipv4.tcp_max_syn_backlog=65535
sysctl -w net.ipv4.tcp_keepalive_time=600
sysctl -w net.ipv4.tcp_keepalive_intvl=60
sysctl -w net.ipv4.tcp_keepalive_probes=3

# 優化記憶體參數
sysctl -w vm.swappiness=10
sysctl -w vm.dirty_ratio=15
sysctl -w vm.dirty_background_ratio=5

# Docker優化
echo "🐳 優化Docker設定..."
# 設置Docker daemon配置
cat > /etc/docker/daemon.json << EOF
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "10m",
    "max-file": "3"
  },
  "storage-driver": "overlay2",
  "default-ulimits": {
    "nofile": {
      "Name": "nofile",
      "Hard": 65536,
      "Soft": 65536
    }
  }
}
EOF

echo "✅ 系統效能優化完成"
'''
        
        script_path = Path('scripts/optimize_system_performance.sh')
        script_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(script_path, 'w', encoding='utf-8') as f:
            f.write(script_content)
        
        # 設置執行權限
        script_path.chmod(0o755)
    
    def _generate_environment_optimization(self) -> Dict[str, Any]:
        """生成環境變數優化配置"""
        env_config = {
            # Python優化
            'PYTHONUNBUFFERED': '1',
            'PYTHONDONTWRITEBYTECODE': '1',
            'PYTHONHASHSEED': 'random',
            
            # API服務優化
            'WORKERS': str(min(4, psutil.cpu_count())),
            'MAX_REQUESTS': '1000',
            'TIMEOUT_KEEP_ALIVE': '5',
            'LIMIT_CONCURRENCY': '100',
            
            # 資料庫優化
            'MONGODB_MAX_POOL_SIZE': '20',
            'MONGODB_MIN_POOL_SIZE': '5',
            'REDIS_MAX_CONNECTIONS': '50',
            
            # 監控優化
            'PROMETHEUS_SCRAPE_INTERVAL': '30s',
            'PROMETHEUS_RETENTION_TIME': '15d',
            'GRAFANA_CACHE_TTL': '1h',
            
            # 系統優化
            'MALLOC_ARENA_MAX': '2',
            'MALLOC_MMAP_THRESHOLD_': '131072',
            'MALLOC_TRIM_THRESHOLD_': '131072',
            'MALLOC_TOP_PAD_': '131072'
        }
        
        # 保存環境配置
        with open('.env.optimized', 'w', encoding='utf-8') as f:
            for key, value in env_config.items():
                f.write(f'{key}={value}\n')
        
        return env_config
    
    def _generate_optimization_recommendations(self):
        """生成優化建議"""
        recommendations = [
            {
                'category': 'Docker容器',
                'recommendation': '使用多階段構建減少映像大小',
                'priority': 'medium',
                'impact': '減少啟動時間和記憶體使用'
            },
            {
                'category': '資料庫',
                'recommendation': '實施資料庫索引優化',
                'priority': 'high',
                'impact': '提升查詢效能50-80%'
            },
            {
                'category': '監控',
                'recommendation': '減少監控指標數量，專注核心指標',
                'priority': 'medium',
                'impact': '降低監控系統資源使用'
            },
            {
                'category': 'API服務',
                'recommendation': '實施API回應快取機制',
                'priority': 'high',
                'impact': '提升API回應速度60-90%'
            },
            {
                'category': '系統',
                'recommendation': '調整系統核心參數',
                'priority': 'low',
                'impact': '提升整體系統穩定性'
            }
        ]
        
        self.tuning_results['recommendations'] = recommendations
    
    def _save_tuning_results(self):
        """保存調優結果"""
        results_dir = Path('scripts/performance_tuning_results')
        results_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_file = results_dir / f'tuning_results_{timestamp}.json'
        
        # 序列化結果
        serializable_results = self._make_serializable(self.tuning_results)
        
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(serializable_results, f, indent=2, ensure_ascii=False)
        
        print(f"📄 調優結果已保存: {results_file}")
    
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


def main():
    """主函數"""
    print("Red Team Automation 系統效能調優工具")
    print("=" * 50)
    
    tuner = SystemPerformanceTuner()
    results = tuner.optimize_system_performance()
    
    if results['status'] == 'completed':
        print("\n🎉 系統效能調優成功完成！")
        print(f"優化項目數量: {len(results['optimizations'])}")
        print(f"建議數量: {len(results['recommendations'])}")
    else:
        print(f"\n💥 系統效能調優失敗: {results.get('error', '未知錯誤')}")
        sys.exit(1)


if __name__ == '__main__':
    main()
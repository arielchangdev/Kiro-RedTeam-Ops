#!/usr/bin/env python3
"""
E2E Test Runner
Comprehensive end-to-end test execution with reporting and cleanup
Requirements: Complete test suite execution and reporting
"""
import asyncio
import sys
import os
import time
import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
import pytest

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

class E2ETestRunner:
    """Comprehensive E2E test runner with reporting and cleanup"""
    
    def __init__(self):
        self.test_results = {}
        self.start_time = None
        self.end_time = None
        self.test_report = {}
        
    def setup_test_environment(self):
        """Setup test environment and dependencies"""
        print("Setting up E2E test environment...")
        
        # Set environment variables for testing
        os.environ["TESTING"] = "true"
        os.environ["DATABASE_NAME"] = "red_team_e2e_test"
        os.environ["LOG_LEVEL"] = "DEBUG"
        os.environ["DISABLE_EXTERNAL_TOOLS"] = "true"
        
        # Create test directories if they don't exist
        test_dirs = [
            "tests/e2e/reports",
            "tests/e2e/temp",
            "tests/e2e/logs"
        ]
        
        for test_dir in test_dirs:
            Path(test_dir).mkdir(parents=True, exist_ok=True)
        
        print("✓ Test environment setup complete")
    
    def run_test_suite(self, test_file: str, test_name: str) -> Dict[str, Any]:
        """Run a specific test suite and return results"""
        print(f"\n🧪 Running {test_name}...")
        
        start_time = time.time()
        
        # Run pytest with detailed output
        cmd = [
            sys.executable, "-m", "pytest",
            f"tests/e2e/{test_file}",
            "-v",
            "--tb=short",
            "--disable-warnings"
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout per test suite
            )
            
            end_time = time.time()
            duration = end_time - start_time
            
            # Parse results
            test_result = {
                "name": test_name,
                "file": test_file,
                "duration": duration,
                "return_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "success": result.returncode == 0
            }
            
            # Try to load JSON report if available
            json_report_path = f"tests/e2e/reports/{test_file.replace('.py', '')}_report.json"
            if os.path.exists(json_report_path):
                try:
                    with open(json_report_path, 'r') as f:
                        json_report = json.load(f)
                        test_result["detailed_results"] = json_report
                except Exception as e:
                    print(f"Warning: Could not parse JSON report: {e}")
            
            if test_result["success"]:
                print(f"✓ {test_name} completed successfully ({duration:.2f}s)")
            else:
                print(f"✗ {test_name} failed ({duration:.2f}s)")
                if result.stderr:
                    print(f"Error output: {result.stderr[:500]}...")
            
            return test_result
            
        except subprocess.TimeoutExpired:
            print(f"✗ {test_name} timed out after 5 minutes")
            return {
                "name": test_name,
                "file": test_file,
                "duration": 300,
                "return_code": -1,
                "stdout": "",
                "stderr": "Test timed out",
                "success": False,
                "timeout": True
            }
        except Exception as e:
            print(f"✗ {test_name} failed with exception: {e}")
            return {
                "name": test_name,
                "file": test_file,
                "duration": 0,
                "return_code": -1,
                "stdout": "",
                "stderr": str(e),
                "success": False,
                "exception": str(e)
            }
    
    def run_all_tests(self):
        """Run all E2E test suites"""
        self.start_time = time.time()
        
        # Define test suites in execution order
        test_suites = [
            ("conftest.py", "Test Configuration and Fixtures"),
            ("test_data_management.py", "Data Management and Cleanup"),
            ("test_complete_red_team_flow.py", "Complete Red Team Flow"),
            ("test_api_integration.py", "API Integration"),
            ("test_frontend_backend_integration.py", "Frontend-Backend Integration")
        ]
        
        print("🚀 Starting E2E Test Suite Execution")
        print("=" * 60)
        
        # Run each test suite
        for test_file, test_name in test_suites:
            if os.path.exists(f"tests/e2e/{test_file}") and test_file != "conftest.py":
                result = self.run_test_suite(test_file, test_name)
                self.test_results[test_file] = result
            else:
                print(f"⚠️  Skipping {test_name} - file not found or is conftest.py")
        
        self.end_time = time.time()
        
        # Generate comprehensive report
        self.generate_test_report()
        
        # Print summary
        self.print_test_summary()
        
        return self.test_results
    
    def generate_test_report(self):
        """Generate comprehensive test report"""
        total_duration = self.end_time - self.start_time
        successful_tests = [r for r in self.test_results.values() if r["success"]]
        failed_tests = [r for r in self.test_results.values() if not r["success"]]
        
        self.test_report = {
            "execution_summary": {
                "start_time": datetime.fromtimestamp(self.start_time).isoformat(),
                "end_time": datetime.fromtimestamp(self.end_time).isoformat(),
                "total_duration": total_duration,
                "total_suites": len(self.test_results),
                "successful_suites": len(successful_tests),
                "failed_suites": len(failed_tests),
                "success_rate": len(successful_tests) / len(self.test_results) * 100 if self.test_results else 0
            },
            "test_results": self.test_results,
            "environment": {
                "python_version": sys.version,
                "platform": sys.platform,
                "working_directory": os.getcwd(),
                "environment_variables": {
                    "TESTING": os.environ.get("TESTING"),
                    "DATABASE_NAME": os.environ.get("DATABASE_NAME"),
                    "LOG_LEVEL": os.environ.get("LOG_LEVEL")
                }
            }
        }
        
        # Save report to file
        report_file = f"tests/e2e/reports/e2e_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(self.test_report, f, indent=2, ensure_ascii=False)
        
        print(f"\n📊 Detailed test report saved to: {report_file}")
    
    def print_test_summary(self):
        """Print test execution summary"""
        print("\n" + "=" * 60)
        print("📋 E2E TEST EXECUTION SUMMARY")
        print("=" * 60)
        
        summary = self.test_report["execution_summary"]
        
        print(f"Total Duration: {summary['total_duration']:.2f} seconds")
        print(f"Test Suites: {summary['total_suites']}")
        print(f"Successful: {summary['successful_suites']} ✓")
        print(f"Failed: {summary['failed_suites']} ✗")
        print(f"Success Rate: {summary['success_rate']:.1f}%")
        
        if summary['failed_suites'] > 0:
            print("\n❌ FAILED TEST SUITES:")
            for test_file, result in self.test_results.items():
                if not result["success"]:
                    print(f"  • {result['name']} ({test_file})")
                    if result.get("timeout"):
                        print(f"    Reason: Timeout (5 minutes)")
                    elif result.get("exception"):
                        print(f"    Reason: {result['exception']}")
                    else:
                        print(f"    Return code: {result['return_code']}")
        
        print("\n✅ SUCCESSFUL TEST SUITES:")
        for test_file, result in self.test_results.items():
            if result["success"]:
                print(f"  • {result['name']} ({result['duration']:.2f}s)")
        
        # Overall result
        if summary['failed_suites'] == 0:
            print("\n🎉 ALL E2E TESTS PASSED!")
            return True
        else:
            print(f"\n⚠️  {summary['failed_suites']} TEST SUITE(S) FAILED")
            return False
    
    def cleanup_test_environment(self):
        """Cleanup test environment after execution"""
        print("\n🧹 Cleaning up test environment...")
        
        # Remove temporary test files
        temp_dirs = [
            "tests/e2e/temp",
            "tests/e2e/__pycache__"
        ]
        
        for temp_dir in temp_dirs:
            if os.path.exists(temp_dir):
                import shutil
                try:
                    shutil.rmtree(temp_dir)
                    print(f"✓ Cleaned up {temp_dir}")
                except Exception as e:
                    print(f"⚠️  Could not clean up {temp_dir}: {e}")
        
        # Reset environment variables
        test_env_vars = ["TESTING", "DATABASE_NAME", "LOG_LEVEL", "DISABLE_EXTERNAL_TOOLS"]
        for var in test_env_vars:
            if var in os.environ:
                del os.environ[var]
        
        print("✓ Test environment cleanup complete")


def main():
    """Main entry point for E2E test runner"""
    runner = E2ETestRunner()
    
    try:
        # Setup test environment
        runner.setup_test_environment()
        
        # Run all tests
        results = runner.run_all_tests()
        
        # Determine exit code
        all_passed = all(result["success"] for result in results.values())
        exit_code = 0 if all_passed else 1
        
        return exit_code
        
    except KeyboardInterrupt:
        print("\n⚠️  Test execution interrupted by user")
        return 130
    except Exception as e:
        print(f"\n❌ Test runner failed with exception: {e}")
        return 1
    finally:
        # Always cleanup
        runner.cleanup_test_environment()


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
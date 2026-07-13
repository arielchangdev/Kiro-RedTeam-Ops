#!/usr/bin/env python3
"""
安全測試執行器
執行所有安全相關測試
"""
import sys
import subprocess
from pathlib import Path

def run_security_tests():
    """執行安全測試"""
    test_files = [
        "tests/security/test_system_security.py",
        "tests/security/test_access_control.py", 
        "tests/security/test_data_protection.py",
        "tests/security/test_compliance_verification.py"
    ]
    
    print("開始執行安全測試...")
    
    for test_file in test_files:
        print(f"\n執行測試: {test_file}")
        try:
            result = subprocess.run([
                sys.executable, "-m", "pytest", 
                test_file, "-v", "--tb=short"
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"✅ {test_file} 測試通過")
            else:
                print(f"❌ {test_file} 測試失敗")
                print("錯誤輸出:")
                print(result.stdout)
                print(result.stderr)
                
        except Exception as e:
            print(f"❌ 執行 {test_file} 時發生錯誤: {e}")
    
    print("\n安全測試執行完成")

if __name__ == "__main__":
    run_security_tests()
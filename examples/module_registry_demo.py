#!/usr/bin/env python3
"""
Demonstration of the Module Registry System
Shows dynamic module loading, lifecycle management, and dependency resolution.
"""
import sys
import os
from datetime import datetime

# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.services.orchestration.module_registry import ModuleRegistry, ModuleLifecycleState
from src.core.interfaces.base_module import ExecutionContext
from src.modules.reconnaissance.passive_recon import PassiveReconModule
from src.modules.vulnerability.web_scanner import WebScannerModule
from src.modules.exploitation.web_exploit import WebExploitModule


def main():
    """Demonstrate module registry functionality."""
    print("=== Red Team Automation Module Registry Demo ===\n")
    
    # Initialize module registry
    print("1. Initializing Module Registry...")
    registry = ModuleRegistry()
    registry.initialize(["src/modules"])
    
    print(f"   Registry initialized with {len(registry.list_modules())} modules")
    print(f"   Discovered modules: {', '.join(registry.list_modules())}")
    
    # Manual module registration (alternative to discovery)
    print("\n2. Manual Module Registration...")
    registry.register_module("PassiveReconModule", PassiveReconModule)
    registry.register_module("WebScannerModule", WebScannerModule)
    registry.register_module("WebExploitModule", WebExploitModule)
    
    # Show registry statistics
    print("\n3. Registry Statistics:")
    stats = registry.get_registry_stats()
    print(f"   Total modules: {stats['total_modules']}")
    print(f"   Initialized: {stats['initialized']}")
    for state, count in stats['by_state'].items():
        if count > 0:
            print(f"   {state.title()}: {count}")
    
    # Show module information
    print("\n4. Module Information:")
    for module_name in registry.list_modules():
        info = registry.get_module_info(module_name)
        if info:
            print(f"   {module_name}:")
            print(f"     Version: {info.version}")
            print(f"     Dependencies: {info.dependencies}")
            print(f"     State: {info.lifecycle_state.value}")
    
    # Demonstrate dependency resolution
    print("\n5. Dependency Resolution:")
    
    # Try to activate WebExploitModule (should fail due to dependencies)
    print("   Attempting to activate WebExploitModule (has dependencies)...")
    result = registry.activate_module("WebExploitModule")
    print(f"   Result: {'Success' if result else 'Failed (dependencies not satisfied)'}")
    
    # Activate dependencies in order
    print("   Activating dependencies in order...")
    
    # Activate PassiveReconModule (no dependencies)
    result = registry.activate_module("PassiveReconModule")
    print(f"   PassiveReconModule: {'Activated' if result else 'Failed'}")
    
    # Activate WebScannerModule (depends on PassiveReconModule)
    result = registry.activate_module("WebScannerModule")
    print(f"   WebScannerModule: {'Activated' if result else 'Failed'}")
    
    # Now activate WebExploitModule (depends on WebScannerModule)
    result = registry.activate_module("WebExploitModule")
    print(f"   WebExploitModule: {'Activated' if result else 'Failed'}")
    
    # Show active modules
    active_modules = registry.get_modules_by_state(ModuleLifecycleState.ACTIVE)
    print(f"   Active modules: {', '.join(active_modules)}")
    
    # Demonstrate module execution workflow
    print("\n6. Module Execution Workflow:")
    
    # Create execution context
    context = ExecutionContext(
        exercise_id="demo_exercise",
        target_config={"domain": "test.example.com"},
        previous_results={},
        security_constraints={},
        timestamp=datetime.now()
    )
    
    # Execute PassiveReconModule
    print("   Executing PassiveReconModule...")
    recon_module = registry.get_module("PassiveReconModule")
    if recon_module:
        recon_result = recon_module.execute(context)
        print(f"   Status: {recon_result.status.value}")
        print(f"   Execution time: {recon_result.execution_time:.2f}s")
        print(f"   Data keys: {list(recon_result.data.keys())}")
        
        # Update context with results
        context.previous_results["PassiveReconModule"] = recon_result
    
    # Execute WebScannerModule
    print("   Executing WebScannerModule...")
    scanner_module = registry.get_module("WebScannerModule")
    if scanner_module:
        scanner_result = scanner_module.execute(context)
        print(f"   Status: {scanner_result.status.value}")
        print(f"   Execution time: {scanner_result.execution_time:.2f}s")
        print(f"   Vulnerabilities found: {scanner_result.data.get('total_vulnerabilities', 0)}")
        
        # Update context with results
        context.previous_results["WebScannerModule"] = scanner_result
    
    # Demonstrate module lifecycle management
    print("\n7. Module Lifecycle Management:")
    
    # Reload a module
    print("   Reloading PassiveReconModule...")
    result = registry.reload_module("PassiveReconModule")
    print(f"   Reload result: {'Success' if result else 'Failed'}")
    
    info = registry.get_module_info("PassiveReconModule")
    print(f"   New state: {info.lifecycle_state.value}")
    
    # Deactivate modules
    print("   Deactivating modules...")
    for module_name in ["WebExploitModule", "WebScannerModule", "PassiveReconModule"]:
        result = registry.deactivate_module(module_name)
        print(f"   {module_name}: {'Deactivated' if result else 'Failed'}")
    
    # Final statistics
    print("\n8. Final Registry Statistics:")
    stats = registry.get_registry_stats()
    for state, count in stats['by_state'].items():
        if count > 0:
            print(f"   {state.title()}: {count}")
    
    print("\n=== Demo Complete ===")


if __name__ == "__main__":
    main()
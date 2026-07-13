"""
Integration tests for module registry with real modules.
Tests the complete workflow of discovering, registering, and using actual modules.
"""
import pytest
import tempfile
import os
from datetime import datetime

from src.services.orchestration.module_registry import ModuleRegistry, ModuleLifecycleState
from src.core.interfaces.base_module import ExecutionContext
from src.modules.reconnaissance.passive_recon import PassiveReconModule
from src.modules.vulnerability.web_scanner import WebScannerModule
from src.modules.exploitation.web_exploit import WebExploitModule


class TestModuleRegistryIntegration:
    """Integration tests for module registry with real modules."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.registry = ModuleRegistry()
        self.registry.initialize([])
    
    def test_register_real_modules(self):
        """Test registering real modules from the codebase."""
        # Register reconnaissance module
        result = self.registry.register_module(
            name="PassiveReconModule",
            module_class=PassiveReconModule
        )
        assert result is True
        
        # Register vulnerability scanner
        result = self.registry.register_module(
            name="WebScannerModule", 
            module_class=WebScannerModule
        )
        assert result is True
        
        # Register exploitation module
        result = self.registry.register_module(
            name="WebExploitModule",
            module_class=WebExploitModule
        )
        assert result is True
        
        # Verify all modules are registered
        modules = self.registry.list_modules()
        assert "PassiveReconModule" in modules
        assert "WebScannerModule" in modules
        assert "WebExploitModule" in modules
    
    def test_module_dependency_chain(self):
        """Test module dependency resolution with real modules."""
        # Register modules
        self.registry.register_module("PassiveReconModule", PassiveReconModule)
        self.registry.register_module("WebScannerModule", WebScannerModule)
        self.registry.register_module("WebExploitModule", WebExploitModule)
        
        # Activate PassiveReconModule (no dependencies)
        result = self.registry.activate_module("PassiveReconModule")
        assert result is True
        
        # Activate WebScannerModule (depends on PassiveReconModule)
        result = self.registry.activate_module("WebScannerModule")
        assert result is True
        
        # Activate WebExploitModule (depends on WebScannerModule)
        result = self.registry.activate_module("WebExploitModule")
        assert result is True
        
        # Verify all modules are active
        active_modules = self.registry.get_modules_by_state(ModuleLifecycleState.ACTIVE)
        assert len(active_modules) == 3
    
    def test_execute_module_workflow(self):
        """Test executing a complete module workflow."""
        # Register and activate modules
        self.registry.register_module("PassiveReconModule", PassiveReconModule)
        self.registry.register_module("WebScannerModule", WebScannerModule)
        self.registry.activate_module("PassiveReconModule")
        self.registry.activate_module("WebScannerModule")
        
        # Create execution context
        context = ExecutionContext(
            exercise_id="test_exercise",
            target_config={"domain": "test.example.com"},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        # Execute reconnaissance module
        recon_module = self.registry.get_module("PassiveReconModule")
        assert recon_module is not None
        
        recon_result = recon_module.execute(context)
        assert recon_result.status.value == "completed"
        assert "domain" in recon_result.data
        
        # Update context with reconnaissance results
        context.previous_results["PassiveReconModule"] = recon_result
        
        # Execute vulnerability scanner
        scanner_module = self.registry.get_module("WebScannerModule")
        assert scanner_module is not None
        
        scanner_result = scanner_module.execute(context)
        assert scanner_result.status.value == "completed"
        assert "vulnerabilities" in scanner_result.data
    
    def test_module_discovery_from_directory(self):
        """Test discovering modules from the actual modules directory."""
        # Create a fresh registry for this test
        fresh_registry = ModuleRegistry()
        
        # Initialize registry with modules directory
        modules_dir = "src/modules"
        if os.path.exists(modules_dir):
            fresh_registry.initialize([modules_dir])
            
            # Check that modules were discovered
            modules = fresh_registry.list_modules()
            
            # Should find at least the modules we know exist
            expected_modules = ["PassiveReconModule", "WebScannerModule", "WebExploitModule"]
            for expected in expected_modules:
                assert expected in modules, f"Module {expected} not discovered"
    
    def test_module_metadata_extraction(self):
        """Test that module metadata is correctly extracted."""
        self.registry.register_module("WebScannerModule", WebScannerModule)
        
        info = self.registry.get_module_info("WebScannerModule")
        assert info is not None
        assert info.version == "1.2.0"  # From module's __version__
        assert "PassiveReconModule" in info.dependencies  # From module's __dependencies__
    
    def test_module_cleanup_workflow(self):
        """Test module cleanup functionality."""
        # Register and get module
        self.registry.register_module("WebExploitModule", WebExploitModule)
        module = self.registry.get_module("WebExploitModule")
        assert module is not None
        
        # Create context for cleanup
        context = ExecutionContext(
            exercise_id="cleanup_test",
            target_config={"domain": "test.example.com"},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        # Test cleanup (should not raise exception)
        module.cleanup(context)
        
        # Verify cleanup was called (check logs or module state if available)
        assert True  # Cleanup completed without exception
    
    def test_module_validation(self):
        """Test module target validation."""
        self.registry.register_module("PassiveReconModule", PassiveReconModule)
        module = self.registry.get_module("PassiveReconModule")
        
        # Test valid target
        assert module.validate_target("test.example.com") is True
        
        # Test invalid targets
        assert module.validate_target("") is False
        assert module.validate_target("government.tw") is False
        assert module.validate_target("localhost") is False
    
    def test_registry_statistics(self):
        """Test registry statistics with real modules."""
        # Register modules
        self.registry.register_module("PassiveReconModule", PassiveReconModule)
        self.registry.register_module("WebScannerModule", WebScannerModule)
        
        # Activate one module
        self.registry.activate_module("PassiveReconModule")
        
        # Get statistics
        stats = self.registry.get_registry_stats()
        
        assert stats['total_modules'] == 2
        assert stats['initialized'] is True
        assert stats['by_state']['registered'] == 1  # WebScannerModule
        assert stats['by_state']['active'] == 1      # PassiveReconModule
    
    def test_module_reload_functionality(self):
        """Test module reload functionality."""
        self.registry.register_module("PassiveReconModule", PassiveReconModule)
        
        # Get initial instance
        module1 = self.registry.get_module("PassiveReconModule")
        assert module1 is not None
        
        # Reload module
        result = self.registry.reload_module("PassiveReconModule")
        assert result is True
        
        # Get new instance (should be different)
        module2 = self.registry.get_module("PassiveReconModule")
        assert module2 is not None
        
        # Verify module info was reset
        info = self.registry.get_module_info("PassiveReconModule")
        assert info.lifecycle_state == ModuleLifecycleState.INITIALIZED
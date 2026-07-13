"""
Unit tests for module registry system.
Tests dynamic module loading and lifecycle management.
"""
import pytest
import tempfile
import os
import shutil
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from src.services.orchestration.module_registry import (
    ModuleRegistry, 
    ModuleInfo, 
    ModuleLifecycleState
)
from src.core.interfaces.base_module import BaseModule, ModuleResult, ModuleStatus, ExecutionContext


class MockModule(BaseModule):
    """Mock module for testing."""
    
    __version__ = "1.0.0"
    __dependencies__ = []
    
    def __init__(self, name: str):
        super().__init__(name)
        self.executed = False
        self.validated = False
        self.cleaned_up = False
    
    def execute(self, context: ExecutionContext) -> ModuleResult:
        self.executed = True
        self.set_status(ModuleStatus.COMPLETED)
        return ModuleResult(
            module_name=self.name,
            status=ModuleStatus.COMPLETED,
            data={"test": "data"}
        )
    
    def validate_target(self, target: str) -> bool:
        self.validated = True
        return True
    
    def cleanup(self, context: ExecutionContext) -> None:
        self.cleaned_up = True


class MockModuleWithDependencies(BaseModule):
    """Mock module with dependencies for testing."""
    
    __version__ = "2.0.0"
    __dependencies__ = ["MockModule"]
    
    def execute(self, context: ExecutionContext) -> ModuleResult:
        return ModuleResult(
            module_name=self.name,
            status=ModuleStatus.COMPLETED,
            data={"dependency_test": True}
        )
    
    def validate_target(self, target: str) -> bool:
        return True
    
    def cleanup(self, context: ExecutionContext) -> None:
        pass


class TestModuleRegistry:
    """Test cases for ModuleRegistry class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.registry = ModuleRegistry()
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        """Clean up test fixtures."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_registry_initialization(self):
        """Test registry initialization."""
        assert not self.registry._initialized
        assert len(self.registry._modules) == 0
        
        self.registry.initialize([])
        assert self.registry._initialized
    
    def test_register_module_success(self):
        """Test successful module registration."""
        result = self.registry.register_module(
            name="TestModule",
            module_class=MockModule,
            file_path="/test/path.py",
            version="1.0.0",
            description="Test module",
            dependencies=[]
        )
        
        assert result is True
        assert "TestModule" in self.registry._modules
        
        module_info = self.registry._modules["TestModule"]
        assert module_info.name == "TestModule"
        assert module_info.module_class == MockModule
        assert module_info.version == "1.0.0"
        assert module_info.lifecycle_state == ModuleLifecycleState.REGISTERED
    
    def test_register_invalid_module(self):
        """Test registration of invalid module class."""
        class InvalidModule:
            pass
        
        result = self.registry.register_module(
            name="InvalidModule",
            module_class=InvalidModule
        )
        
        assert result is False
        assert "InvalidModule" not in self.registry._modules
    
    def test_register_duplicate_module(self):
        """Test registration of duplicate module."""
        # Register first time
        result1 = self.registry.register_module("TestModule", MockModule)
        assert result1 is True
        
        # Register again (should update)
        result2 = self.registry.register_module("TestModule", MockModule)
        assert result2 is True
        assert len(self.registry._modules) == 1
    
    def test_unregister_module_success(self):
        """Test successful module unregistration."""
        self.registry.register_module("TestModule", MockModule)
        assert "TestModule" in self.registry._modules
        
        result = self.registry.unregister_module("TestModule")
        assert result is True
        assert "TestModule" not in self.registry._modules
    
    def test_unregister_nonexistent_module(self):
        """Test unregistration of non-existent module."""
        result = self.registry.unregister_module("NonExistent")
        assert result is False
    
    def test_get_module_success(self):
        """Test successful module retrieval."""
        self.registry.register_module("TestModule", MockModule)
        
        module = self.registry.get_module("TestModule")
        assert module is not None
        assert isinstance(module, MockModule)
        assert module.name == "TestModule"
        
        # Check that instance is cached
        module2 = self.registry.get_module("TestModule")
        assert module is module2
    
    def test_get_nonexistent_module(self):
        """Test retrieval of non-existent module."""
        module = self.registry.get_module("NonExistent")
        assert module is None
    
    def test_list_modules(self):
        """Test listing registered modules."""
        assert self.registry.list_modules() == []
        
        self.registry.register_module("Module1", MockModule)
        self.registry.register_module("Module2", MockModule)
        
        modules = self.registry.list_modules()
        assert len(modules) == 2
        assert "Module1" in modules
        assert "Module2" in modules
    
    def test_get_module_info(self):
        """Test getting module information."""
        self.registry.register_module(
            name="TestModule",
            module_class=MockModule,
            version="1.0.0",
            description="Test description"
        )
        
        info = self.registry.get_module_info("TestModule")
        assert info is not None
        assert info.name == "TestModule"
        assert info.version == "1.0.0"
        assert info.description == "Test description"
        assert info.lifecycle_state == ModuleLifecycleState.REGISTERED
    
    def test_get_modules_by_state(self):
        """Test filtering modules by lifecycle state."""
        self.registry.register_module("Module1", MockModule)
        self.registry.register_module("Module2", MockModule)
        
        registered_modules = self.registry.get_modules_by_state(ModuleLifecycleState.REGISTERED)
        assert len(registered_modules) == 2
        
        active_modules = self.registry.get_modules_by_state(ModuleLifecycleState.ACTIVE)
        assert len(active_modules) == 0
    
    def test_activate_module_success(self):
        """Test successful module activation."""
        self.registry.register_module("TestModule", MockModule)
        
        result = self.registry.activate_module("TestModule")
        assert result is True
        
        info = self.registry.get_module_info("TestModule")
        assert info.lifecycle_state == ModuleLifecycleState.ACTIVE
    
    def test_activate_nonexistent_module(self):
        """Test activation of non-existent module."""
        result = self.registry.activate_module("NonExistent")
        assert result is False
    
    def test_activate_module_with_missing_dependencies(self):
        """Test activation of module with missing dependencies."""
        self.registry.register_module("DependentModule", MockModuleWithDependencies)
        
        result = self.registry.activate_module("DependentModule")
        assert result is False
    
    def test_activate_module_with_satisfied_dependencies(self):
        """Test activation of module with satisfied dependencies."""
        # Register dependency first
        self.registry.register_module("MockModule", MockModule)
        self.registry.activate_module("MockModule")
        
        # Register dependent module
        self.registry.register_module("DependentModule", MockModuleWithDependencies)
        
        result = self.registry.activate_module("DependentModule")
        assert result is True
    
    def test_deactivate_module_success(self):
        """Test successful module deactivation."""
        self.registry.register_module("TestModule", MockModule)
        self.registry.activate_module("TestModule")
        
        result = self.registry.deactivate_module("TestModule")
        assert result is True
        
        info = self.registry.get_module_info("TestModule")
        assert info.lifecycle_state == ModuleLifecycleState.INACTIVE
    
    def test_deactivate_nonexistent_module(self):
        """Test deactivation of non-existent module."""
        result = self.registry.deactivate_module("NonExistent")
        assert result is False
    
    def test_reload_module_success(self):
        """Test successful module reload."""
        self.registry.register_module("TestModule", MockModule)
        
        # Get instance to ensure it exists
        original_instance = self.registry.get_module("TestModule")
        assert original_instance is not None
        
        result = self.registry.reload_module("TestModule")
        assert result is True
        
        info = self.registry.get_module_info("TestModule")
        assert info.lifecycle_state == ModuleLifecycleState.REGISTERED
        assert info.instance is None  # Instance should be cleared
    
    def test_reload_nonexistent_module(self):
        """Test reload of non-existent module."""
        result = self.registry.reload_module("NonExistent")
        assert result is False
    
    def test_cleanup_module_instance(self):
        """Test module instance cleanup."""
        self.registry.register_module("TestModule", MockModule)
        instance = self.registry.get_module("TestModule")
        
        # Cleanup should call module's cleanup method
        self.registry._cleanup_module_instance(instance)
        assert instance.cleaned_up is True
    
    def test_get_registry_stats(self):
        """Test getting registry statistics."""
        stats = self.registry.get_registry_stats()
        assert stats['total_modules'] == 0
        assert stats['initialized'] is False
        
        self.registry.register_module("Module1", MockModule)
        self.registry.register_module("Module2", MockModule)
        self.registry.initialize([])
        
        stats = self.registry.get_registry_stats()
        assert stats['total_modules'] == 2
        assert stats['initialized'] is True
        assert stats['by_state']['registered'] == 2
    
    def test_create_module_file_and_load(self):
        """Test creating a module file and loading it dynamically."""
        # Create a test module file
        module_content = '''
from src.core.interfaces.base_module import BaseModule, ModuleResult, ModuleStatus, ExecutionContext

class TestFileModule(BaseModule):
    """Test module loaded from file."""
    
    __version__ = "1.0.0"
    __dependencies__ = []
    
    def execute(self, context):
        return ModuleResult(
            module_name=self.name,
            status=ModuleStatus.COMPLETED,
            data={"loaded_from_file": True}
        )
    
    def validate_target(self, target):
        return True
    
    def cleanup(self, context):
        pass
'''
        
        # Write module to temp file
        module_file = os.path.join(self.temp_dir, "test_file_module.py")
        with open(module_file, 'w') as f:
            f.write(module_content)
        
        # Load module from file
        self.registry._load_module_from_file(module_file)
        
        # Verify module was loaded
        assert "TestFileModule" in self.registry._modules
        info = self.registry.get_module_info("TestFileModule")
        assert info.version == "1.0.0"
        assert info.file_path == module_file
    
    def test_scan_directory_for_modules(self):
        """Test scanning directory for module files."""
        # Create test module files
        module1_content = '''
from src.core.interfaces.base_module import BaseModule, ModuleResult, ModuleStatus, ExecutionContext

class ScanModule1(BaseModule):
    def execute(self, context): pass
    def validate_target(self, target): return True
    def cleanup(self, context): pass
'''
        
        module2_content = '''
from src.core.interfaces.base_module import BaseModule, ModuleResult, ModuleStatus, ExecutionContext

class ScanModule2(BaseModule):
    def execute(self, context): pass
    def validate_target(self, target): return True
    def cleanup(self, context): pass
'''
        
        # Create subdirectory
        subdir = os.path.join(self.temp_dir, "submodules")
        os.makedirs(subdir)
        
        # Write module files
        with open(os.path.join(self.temp_dir, "scan_module1.py"), 'w') as f:
            f.write(module1_content)
        
        with open(os.path.join(subdir, "scan_module2.py"), 'w') as f:
            f.write(module2_content)
        
        # Scan directory
        self.registry._scan_directory(self.temp_dir)
        
        # Verify modules were found
        modules = self.registry.list_modules()
        assert "ScanModule1" in modules
        assert "ScanModule2" in modules
    
    def test_discover_modules_with_paths(self):
        """Test module discovery with configured paths."""
        # Create test module
        module_content = '''
from src.core.interfaces.base_module import BaseModule, ModuleResult, ModuleStatus, ExecutionContext

class DiscoveredModule(BaseModule):
    def execute(self, context): pass
    def validate_target(self, target): return True
    def cleanup(self, context): pass
'''
        
        with open(os.path.join(self.temp_dir, "discovered_module.py"), 'w') as f:
            f.write(module_content)
        
        # Initialize with temp directory as module path
        self.registry.initialize([self.temp_dir])
        
        # Verify module was discovered
        assert "DiscoveredModule" in self.registry.list_modules()
    
    @patch('src.services.orchestration.module_registry.importlib.util.spec_from_file_location')
    def test_load_module_from_file_error_handling(self, mock_spec):
        """Test error handling when loading module from file fails."""
        mock_spec.return_value = None
        
        # This should not raise an exception
        self.registry._load_module_from_file("/nonexistent/file.py")
        
        # No modules should be registered
        assert len(self.registry.list_modules()) == 0
    
    def test_module_instance_creation_error(self):
        """Test handling of module instance creation errors."""
        class ErrorModule(BaseModule):
            def __init__(self, name):
                raise Exception("Initialization error")
            
            def execute(self, context): pass
            def validate_target(self, target): return True
            def cleanup(self, context): pass
        
        self.registry.register_module("ErrorModule", ErrorModule)
        
        # Getting module should return None due to initialization error
        module = self.registry.get_module("ErrorModule")
        assert module is None
        
        # Module should be in error state
        info = self.registry.get_module_info("ErrorModule")
        assert info.lifecycle_state == ModuleLifecycleState.ERROR
        assert info.error_message is not None


class TestModuleLifecycleIntegration:
    """Integration tests for complete module lifecycle."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.registry = ModuleRegistry()
        self.registry.initialize([])
    
    def test_complete_module_lifecycle(self):
        """Test complete module lifecycle from registration to cleanup."""
        # 1. Register module
        result = self.registry.register_module("LifecycleModule", MockModule)
        assert result is True
        
        info = self.registry.get_module_info("LifecycleModule")
        assert info.lifecycle_state == ModuleLifecycleState.REGISTERED
        
        # 2. Activate module
        result = self.registry.activate_module("LifecycleModule")
        assert result is True
        
        info = self.registry.get_module_info("LifecycleModule")
        assert info.lifecycle_state == ModuleLifecycleState.ACTIVE
        
        # 3. Get and use module
        module = self.registry.get_module("LifecycleModule")
        assert module is not None
        assert isinstance(module, MockModule)
        
        # 4. Execute module
        context = ExecutionContext(
            exercise_id="test",
            target_config={},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        result = module.execute(context)
        assert result.status == ModuleStatus.COMPLETED
        assert module.executed is True
        
        # 5. Deactivate module
        result = self.registry.deactivate_module("LifecycleModule")
        assert result is True
        
        info = self.registry.get_module_info("LifecycleModule")
        assert info.lifecycle_state == ModuleLifecycleState.INACTIVE
        
        # 6. Unregister module
        result = self.registry.unregister_module("LifecycleModule")
        assert result is True
        assert "LifecycleModule" not in self.registry.list_modules()
    
    def test_dependency_resolution_workflow(self):
        """Test module dependency resolution workflow."""
        # Register base module with the correct name that the dependent module expects
        self.registry.register_module("MockModule", MockModule)
        
        # Register dependent module
        self.registry.register_module("DependentModule", MockModuleWithDependencies)
        
        # Try to activate dependent module (should fail because MockModule is not active)
        result = self.registry.activate_module("DependentModule")
        assert result is False
        
        # Activate base module first
        result = self.registry.activate_module("MockModule")
        assert result is True
        
        # Now dependent module should activate successfully
        result = self.registry.activate_module("DependentModule")
        assert result is True
        
        # Both modules should be active
        active_modules = self.registry.get_modules_by_state(ModuleLifecycleState.ACTIVE)
        assert len(active_modules) == 2
        assert "MockModule" in active_modules
        assert "DependentModule" in active_modules
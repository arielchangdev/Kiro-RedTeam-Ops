"""
Module registry system for red team automation.
Provides dynamic module loading, lifecycle management, and dependency resolution.
"""
import os
import sys
import importlib.util
import inspect
import logging
from typing import Dict, List, Optional, Type, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path

from src.core.interfaces.base_module import BaseModule, ExecutionContext


class ModuleLifecycleState(Enum):
    """Module lifecycle states."""
    REGISTERED = "registered"
    INITIALIZED = "initialized"
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    UNREGISTERED = "unregistered"


@dataclass
class ModuleInfo:
    """Information about a registered module."""
    name: str
    module_class: Type[BaseModule]
    version: str = "1.0.0"
    description: str = ""
    dependencies: List[str] = field(default_factory=list)
    file_path: Optional[str] = None
    lifecycle_state: ModuleLifecycleState = ModuleLifecycleState.REGISTERED
    instance: Optional[BaseModule] = None
    registered_at: datetime = field(default_factory=datetime.now)
    error_message: Optional[str] = None


class ModuleRegistry:
    """Registry for managing modules with dynamic loading and lifecycle management."""
    
    def __init__(self):
        self._modules: Dict[str, ModuleInfo] = {}
        self._initialized = False
        self._module_paths: List[str] = []
        self._logger = logging.getLogger(__name__)
    
    def initialize(self, module_paths: List[str]) -> None:
        """
        Initialize the module registry with specified module paths.
        
        Args:
            module_paths: List of directory paths to scan for modules
        """
        if self._initialized:
            self._logger.warning("Module registry already initialized")
            return
            
        self._module_paths = module_paths
        self._initialized = True
        
        # Discover and load modules from specified paths
        for path in module_paths:
            if os.path.exists(path):
                self._scan_directory(path)
        
        self._logger.info(f"Module registry initialized with {len(self._modules)} modules")
    
    def register_module(
        self,
        name: str,
        module_class: Type[BaseModule],
        file_path: Optional[str] = None,
        version: str = "1.0.0",
        description: str = "",
        dependencies: Optional[List[str]] = None
    ) -> bool:
        """
        Register a module with the registry.
        
        Args:
            name: Module name
            module_class: Module class that extends BaseModule
            file_path: Path to module file (optional)
            version: Module version
            description: Module description
            dependencies: List of module dependencies
            
        Returns:
            bool: True if registration successful, False otherwise
        """
        try:
            # Validate module class
            if not self._is_valid_module_class(module_class):
                self._logger.error(f"Invalid module class for {name}")
                return False
            
            # Extract metadata from module class if available
            if hasattr(module_class, '__version__'):
                version = module_class.__version__
            
            if hasattr(module_class, '__dependencies__'):
                dependencies = module_class.__dependencies__ or []
            
            if dependencies is None:
                dependencies = []
            
            # Create module info
            module_info = ModuleInfo(
                name=name,
                module_class=module_class,
                version=version,
                description=description,
                dependencies=dependencies,
                file_path=file_path,
                lifecycle_state=ModuleLifecycleState.REGISTERED
            )
            
            # Register module (update if already exists)
            if name in self._modules:
                self._logger.info(f"Updating existing module: {name}")
                # Preserve instance if it exists
                old_info = self._modules[name]
                if old_info.instance:
                    module_info.instance = old_info.instance
                    module_info.lifecycle_state = old_info.lifecycle_state
            
            self._modules[name] = module_info
            self._logger.info(f"Registered module: {name} v{version}")
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to register module {name}: {e}")
            return False
    
    def unregister_module(self, name: str) -> bool:
        """
        Unregister a module from the registry.
        
        Args:
            name: Module name to unregister
            
        Returns:
            bool: True if unregistration successful, False otherwise
        """
        try:
            if name not in self._modules:
                self._logger.warning(f"Module {name} not found for unregistration")
                return False
            
            module_info = self._modules[name]
            
            # Cleanup instance if it exists
            if module_info.instance:
                self._cleanup_module_instance(module_info.instance)
            
            # Remove from registry
            del self._modules[name]
            self._logger.info(f"Unregistered module: {name}")
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to unregister module {name}: {e}")
            return False
    
    def get_module(self, name: str) -> Optional[BaseModule]:
        """
        Get a module instance by name.
        
        Args:
            name: Module name
            
        Returns:
            BaseModule instance or None if not found
        """
        if name not in self._modules:
            return None
        
        module_info = self._modules[name]
        
        # Create instance if it doesn't exist
        if module_info.instance is None:
            try:
                module_info.instance = module_info.module_class(name)
                if module_info.lifecycle_state == ModuleLifecycleState.REGISTERED:
                    module_info.lifecycle_state = ModuleLifecycleState.INITIALIZED
                self._logger.debug(f"Created instance for module: {name}")
            except Exception as e:
                self._logger.error(f"Failed to create instance for module {name}: {e}")
                module_info.lifecycle_state = ModuleLifecycleState.ERROR
                module_info.error_message = str(e)
                return None
        
        return module_info.instance
    
    def list_modules(self) -> List[str]:
        """
        Get list of all registered module names.
        
        Returns:
            List of module names
        """
        return list(self._modules.keys())
    
    def get_module_info(self, name: str) -> Optional[ModuleInfo]:
        """
        Get module information by name.
        
        Args:
            name: Module name
            
        Returns:
            ModuleInfo or None if not found
        """
        return self._modules.get(name)
    
    def get_modules_by_state(self, state: ModuleLifecycleState) -> List[str]:
        """
        Get modules filtered by lifecycle state.
        
        Args:
            state: Lifecycle state to filter by
            
        Returns:
            List of module names in the specified state
        """
        return [
            name for name, info in self._modules.items()
            if info.lifecycle_state == state
        ]
    
    def activate_module(self, name: str) -> bool:
        """
        Activate a module (check dependencies and set to active state).
        
        Args:
            name: Module name to activate
            
        Returns:
            bool: True if activation successful, False otherwise
        """
        try:
            if name not in self._modules:
                self._logger.error(f"Module {name} not found for activation")
                return False
            
            module_info = self._modules[name]
            
            # Check dependencies
            if not self._check_dependencies(module_info.dependencies):
                self._logger.error(f"Dependencies not satisfied for module {name}")
                return False
            
            # Set to active state
            module_info.lifecycle_state = ModuleLifecycleState.ACTIVE
            self._logger.info(f"Activated module: {name}")
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to activate module {name}: {e}")
            return False
    
    def deactivate_module(self, name: str) -> bool:
        """
        Deactivate a module.
        
        Args:
            name: Module name to deactivate
            
        Returns:
            bool: True if deactivation successful, False otherwise
        """
        try:
            if name not in self._modules:
                self._logger.error(f"Module {name} not found for deactivation")
                return False
            
            module_info = self._modules[name]
            module_info.lifecycle_state = ModuleLifecycleState.INACTIVE
            
            self._logger.info(f"Deactivated module: {name}")
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to deactivate module {name}: {e}")
            return False
    
    def reload_module(self, name: str) -> bool:
        """
        Reload a module (clear instance and reset to registered state).
        
        Args:
            name: Module name to reload
            
        Returns:
            bool: True if reload successful, False otherwise
        """
        try:
            if name not in self._modules:
                self._logger.error(f"Module {name} not found for reload")
                return False
            
            module_info = self._modules[name]
            
            # Cleanup existing instance
            if module_info.instance:
                self._cleanup_module_instance(module_info.instance)
                module_info.instance = None
            
            # Reset to registered state
            module_info.lifecycle_state = ModuleLifecycleState.REGISTERED
            module_info.error_message = None
            
            self._logger.info(f"Reloaded module: {name}")
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to reload module {name}: {e}")
            return False
    
    def get_registry_stats(self) -> Dict[str, Any]:
        """
        Get registry statistics.
        
        Returns:
            Dictionary with registry statistics
        """
        stats = {
            'total_modules': len(self._modules),
            'initialized': self._initialized,
            'module_paths': self._module_paths,
            'by_state': {}
        }
        
        # Count modules by state
        for state in ModuleLifecycleState:
            count = len(self.get_modules_by_state(state))
            stats['by_state'][state.value] = count
        
        return stats
    
    def _scan_directory(self, directory: str) -> None:
        """
        Scan directory for Python module files and load them.
        
        Args:
            directory: Directory path to scan
        """
        try:
            for root, dirs, files in os.walk(directory):
                for file in files:
                    if file.endswith('.py') and not file.startswith('__'):
                        file_path = os.path.join(root, file)
                        self._load_module_from_file(file_path)
        except Exception as e:
            self._logger.error(f"Error scanning directory {directory}: {e}")
    
    def _load_module_from_file(self, file_path: str) -> None:
        """
        Load a module from a Python file.
        
        Args:
            file_path: Path to Python file
        """
        try:
            # Create module spec
            module_name = Path(file_path).stem
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            
            if spec is None or spec.loader is None:
                return
            
            # Load module
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Find BaseModule subclasses in the module
            for name, obj in inspect.getmembers(module):
                if (inspect.isclass(obj) and 
                    issubclass(obj, BaseModule) and 
                    obj != BaseModule):
                    
                    # Register the module class
                    self.register_module(
                        name=name,
                        module_class=obj,
                        file_path=file_path
                    )
                    
        except Exception as e:
            self._logger.error(f"Error loading module from {file_path}: {e}")
    
    def _is_valid_module_class(self, module_class: Type) -> bool:
        """
        Validate if a class is a valid module class.
        
        Args:
            module_class: Class to validate
            
        Returns:
            bool: True if valid, False otherwise
        """
        try:
            return (inspect.isclass(module_class) and 
                   issubclass(module_class, BaseModule) and 
                   module_class != BaseModule)
        except Exception:
            return False
    
    def _check_dependencies(self, dependencies: List[str]) -> bool:
        """
        Check if all dependencies are satisfied (registered and active).
        
        Args:
            dependencies: List of dependency module names
            
        Returns:
            bool: True if all dependencies satisfied, False otherwise
        """
        for dep in dependencies:
            if dep not in self._modules:
                self._logger.error(f"Dependency {dep} not registered")
                return False
            
            dep_info = self._modules[dep]
            if dep_info.lifecycle_state != ModuleLifecycleState.ACTIVE:
                self._logger.error(f"Dependency {dep} not active")
                return False
        
        return True
    
    def _cleanup_module_instance(self, instance: BaseModule) -> None:
        """
        Cleanup a module instance.
        
        Args:
            instance: Module instance to cleanup
        """
        try:
            # Create a dummy context for cleanup
            context = ExecutionContext(
                exercise_id="cleanup",
                target_config={},
                previous_results={},
                security_constraints={},
                timestamp=datetime.now()
            )
            
            instance.cleanup(context)
            self._logger.debug(f"Cleaned up module instance: {instance.name}")
            
        except Exception as e:
            self._logger.error(f"Error cleaning up module {instance.name}: {e}")
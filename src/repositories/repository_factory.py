"""
Repository factory for creating and managing repository instances.
Provides centralized access to all repositories.
"""
import logging
from typing import Dict, Type, TypeVar, Optional
from functools import lru_cache

from .base import IBaseRepository
from .target_config_repository import TargetConfigRepository
from .exercise_result_repository import ExerciseResultRepository
from .security_finding_repository import SecurityFindingRepository

T = TypeVar('T', bound=IBaseRepository)


class RepositoryFactory:
    """Factory for creating and managing repository instances."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._repositories: Dict[str, IBaseRepository] = {}
        self._repository_classes = {
            'target_config': TargetConfigRepository,
            'exercise_result': ExerciseResultRepository,
            'security_finding': SecurityFindingRepository,
        }
    
    def get_repository(self, repository_name: str) -> Optional[IBaseRepository]:
        """
        Get repository instance by name.
        
        Args:
            repository_name: Name of the repository
            
        Returns:
            Optional[IBaseRepository]: Repository instance if found
        """
        if repository_name not in self._repositories:
            if repository_name in self._repository_classes:
                repository_class = self._repository_classes[repository_name]
                self._repositories[repository_name] = repository_class()
                self.logger.info(f"Created repository instance: {repository_name}")
            else:
                self.logger.error(f"Unknown repository: {repository_name}")
                return None
        
        return self._repositories[repository_name]
    
    def get_target_config_repository(self) -> TargetConfigRepository:
        """Get target configuration repository."""
        return self.get_repository('target_config')
    
    def get_exercise_result_repository(self) -> ExerciseResultRepository:
        """Get exercise result repository."""
        return self.get_repository('exercise_result')
    
    def get_security_finding_repository(self) -> SecurityFindingRepository:
        """Get security finding repository."""
        return self.get_repository('security_finding')
    
    def register_repository(self, name: str, repository_class: Type[IBaseRepository]):
        """
        Register a new repository class.
        
        Args:
            name: Repository name
            repository_class: Repository class to register
        """
        self._repository_classes[name] = repository_class
        self.logger.info(f"Registered repository class: {name}")
    
    async def setup_all_indexes(self):
        """Set up database indexes for all repositories."""
        self.logger.info("Setting up database indexes for all repositories...")
        
        for repo_name in self._repository_classes.keys():
            try:
                repo = self.get_repository(repo_name)
                if hasattr(repo, 'setup_indexes'):
                    await repo.setup_indexes()
                    self.logger.info(f"Indexes set up for {repo_name}")
            except Exception as e:
                self.logger.error(f"Failed to set up indexes for {repo_name}: {e}")
        
        self.logger.info("Database index setup completed")
    
    async def health_check_all_repositories(self) -> Dict[str, bool]:
        """
        Perform health check on all repositories.
        
        Returns:
            Dict[str, bool]: Health status for each repository
        """
        health_status = {}
        
        for repo_name in self._repository_classes.keys():
            try:
                repo = self.get_repository(repo_name)
                # Try to perform a simple count operation
                await repo.count()
                health_status[repo_name] = True
                self.logger.debug(f"Repository {repo_name} is healthy")
            except Exception as e:
                health_status[repo_name] = False
                self.logger.error(f"Repository {repo_name} health check failed: {e}")
        
        return health_status
    
    def clear_cache(self):
        """Clear all cached repository instances."""
        self._repositories.clear()
        self.logger.info("Repository cache cleared")
    
    def get_repository_info(self) -> Dict[str, Dict[str, str]]:
        """
        Get information about all registered repositories.
        
        Returns:
            Dict[str, Dict[str, str]]: Repository information
        """
        info = {}
        
        for name, repo_class in self._repository_classes.items():
            info[name] = {
                'class_name': repo_class.__name__,
                'module': repo_class.__module__,
                'instantiated': name in self._repositories
            }
        
        return info


# Global repository factory instance
@lru_cache()
def get_repository_factory() -> RepositoryFactory:
    """
    Get global repository factory instance.
    
    Returns:
        RepositoryFactory: Global repository factory
    """
    return RepositoryFactory()


# Convenience functions for direct repository access
def get_target_config_repository() -> TargetConfigRepository:
    """Get target configuration repository."""
    return get_repository_factory().get_target_config_repository()


def get_exercise_result_repository() -> ExerciseResultRepository:
    """Get exercise result repository."""
    return get_repository_factory().get_exercise_result_repository()


def get_security_finding_repository() -> SecurityFindingRepository:
    """Get security finding repository."""
    return get_repository_factory().get_security_finding_repository()
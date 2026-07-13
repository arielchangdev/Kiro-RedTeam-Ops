"""
Unit tests for repository factory.
"""
import pytest
from unittest.mock import AsyncMock, patch

from src.repositories.repository_factory import RepositoryFactory, get_repository_factory
from src.repositories.target_config_repository import TargetConfigRepository
from src.repositories.exercise_result_repository import ExerciseResultRepository
from src.repositories.security_finding_repository import SecurityFindingRepository


class TestRepositoryFactory:
    """Test repository factory functionality."""
    
    @pytest.fixture
    def factory(self):
        return RepositoryFactory()
    
    def test_get_target_config_repository(self, factory):
        """Test getting target config repository."""
        repo = factory.get_target_config_repository()
        
        assert isinstance(repo, TargetConfigRepository)
        
        # Test that same instance is returned on subsequent calls
        repo2 = factory.get_target_config_repository()
        assert repo is repo2
    
    def test_get_exercise_result_repository(self, factory):
        """Test getting exercise result repository."""
        repo = factory.get_exercise_result_repository()
        
        assert isinstance(repo, ExerciseResultRepository)
    
    def test_get_security_finding_repository(self, factory):
        """Test getting security finding repository."""
        repo = factory.get_security_finding_repository()
        
        assert isinstance(repo, SecurityFindingRepository)
    
    def test_get_repository_by_name(self, factory):
        """Test getting repository by name."""
        repo = factory.get_repository('target_config')
        
        assert isinstance(repo, TargetConfigRepository)
    
    def test_get_unknown_repository(self, factory):
        """Test getting unknown repository returns None."""
        repo = factory.get_repository('unknown_repo')
        
        assert repo is None
    
    def test_register_repository(self, factory):
        """Test registering new repository class."""
        class CustomRepository:
            pass
        
        factory.register_repository('custom', CustomRepository)
        
        assert 'custom' in factory._repository_classes
        assert factory._repository_classes['custom'] == CustomRepository
    
    @pytest.mark.asyncio
    async def test_setup_all_indexes(self, factory):
        """Test setting up indexes for all repositories."""
        with patch.object(factory, 'get_repository') as mock_get_repo:
            mock_repo = AsyncMock()
            mock_repo.setup_indexes = AsyncMock()
            mock_get_repo.return_value = mock_repo
            
            await factory.setup_all_indexes()
            
            # Should be called for each registered repository type
            assert mock_get_repo.call_count == len(factory._repository_classes)
            mock_repo.setup_indexes.assert_called()
    
    @pytest.mark.asyncio
    async def test_health_check_all_repositories(self, factory):
        """Test health check for all repositories."""
        with patch.object(factory, 'get_repository') as mock_get_repo:
            mock_repo = AsyncMock()
            mock_repo.count = AsyncMock(return_value=0)
            mock_get_repo.return_value = mock_repo
            
            health_status = await factory.health_check_all_repositories()
            
            assert len(health_status) == len(factory._repository_classes)
            assert all(status is True for status in health_status.values())
    
    @pytest.mark.asyncio
    async def test_health_check_with_failure(self, factory):
        """Test health check when repository fails."""
        with patch.object(factory, 'get_repository') as mock_get_repo:
            mock_repo = AsyncMock()
            mock_repo.count = AsyncMock(side_effect=Exception("Connection failed"))
            mock_get_repo.return_value = mock_repo
            
            health_status = await factory.health_check_all_repositories()
            
            assert len(health_status) == len(factory._repository_classes)
            assert all(status is False for status in health_status.values())
    
    def test_clear_cache(self, factory):
        """Test clearing repository cache."""
        # Create some repositories
        factory.get_target_config_repository()
        factory.get_exercise_result_repository()
        
        assert len(factory._repositories) > 0
        
        factory.clear_cache()
        
        assert len(factory._repositories) == 0
    
    def test_get_repository_info(self, factory):
        """Test getting repository information."""
        # Create one repository to test instantiation status
        factory.get_target_config_repository()
        
        info = factory.get_repository_info()
        
        assert len(info) == len(factory._repository_classes)
        assert 'target_config' in info
        assert info['target_config']['instantiated'] is True
        
        # Check that other repositories are not instantiated
        for name, repo_info in info.items():
            if name != 'target_config':
                assert repo_info['instantiated'] is False
    
    def test_global_factory_singleton(self):
        """Test that global factory returns same instance."""
        factory1 = get_repository_factory()
        factory2 = get_repository_factory()
        
        assert factory1 is factory2
    
    def test_convenience_functions(self):
        """Test convenience functions for direct repository access."""
        from src.repositories.repository_factory import (
            get_target_config_repository,
            get_exercise_result_repository,
            get_security_finding_repository
        )
        
        target_repo = get_target_config_repository()
        exercise_repo = get_exercise_result_repository()
        finding_repo = get_security_finding_repository()
        
        assert isinstance(target_repo, TargetConfigRepository)
        assert isinstance(exercise_repo, ExerciseResultRepository)
        assert isinstance(finding_repo, SecurityFindingRepository)
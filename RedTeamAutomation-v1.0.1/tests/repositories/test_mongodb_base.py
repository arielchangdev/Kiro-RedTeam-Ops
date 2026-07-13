"""
Unit tests for MongoDB base repository.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from bson import ObjectId

from src.repositories.mongodb_base import MongoDBRepository, RepositoryError, EntityNotFoundError, DuplicateEntityError
from src.core.interfaces.data_models import SecurityFinding, Severity, FindingType


async def mock_retry_function(func, *args, **kwargs):
    """Mock retry function that properly awaits async functions."""
    if hasattr(func, '__call__'):
        result = func(*args, **kwargs)
        if hasattr(result, '__await__'):
            return await result
        return result
    return func


class TestMongoDBRepository:
    """Test MongoDB base repository functionality."""
    
    @pytest.fixture
    def repository(self):
        return MongoDBRepository("test_collection", SecurityFinding)
    
    @pytest.fixture
    def sample_finding(self):
        return SecurityFinding(
            id="test_id",
            title="Test Finding",
            description="Test description",
            severity=Severity.HIGH,
            finding_type=FindingType.VULNERABILITY,
            affected_assets=["192.168.1.1"],
            remediation="Fix the issue",
            module_source="test_module"
        )
    
    @pytest.mark.asyncio
    async def test_entity_to_doc_conversion(self, repository, sample_finding):
        """Test entity to document conversion."""
        doc = repository._entity_to_doc(sample_finding)
        
        assert doc["_id"] == "test_id"
        assert "id" not in doc
        assert doc["title"] == "Test Finding"
        assert doc["severity"] == "high"
    
    @pytest.mark.asyncio
    async def test_doc_to_entity_conversion(self, repository):
        """Test document to entity conversion."""
        doc = {
            "_id": "test_id",
            "title": "Test Finding",
            "description": "Test description",
            "severity": "high",
            "finding_type": "vulnerability",
            "affected_assets": ["192.168.1.1"],
            "remediation": "Fix the issue",
            "module_source": "test_module",
            "discovered_at": datetime.utcnow()
        }
        
        entity = repository._doc_to_entity(doc)
        
        assert entity.id == "test_id"
        assert entity.title == "Test Finding"
        assert entity.severity == Severity.HIGH
    
    @pytest.mark.asyncio
    async def test_build_filter(self, repository):
        """Test filter building for MongoDB queries."""
        filters = {
            "id": "test_id",
            "severity": "high",
            "title": "Test"
        }
        
        mongo_filter = repository._build_filter(filters)
        
        assert mongo_filter["_id"] == "test_id"
        assert mongo_filter["severity"] == "high"
        assert mongo_filter["title"] == "Test"
    
    @pytest.mark.asyncio
    async def test_create_success(self, repository, sample_finding):
        """Test successful entity creation."""
        with patch.object(repository, '_get_collection') as mock_get_collection:
            mock_collection = AsyncMock()
            mock_get_collection.return_value = mock_collection
            
            # Mock insert result
            mock_result = MagicMock()
            mock_result.inserted_id = ObjectId()
            mock_collection.insert_one = AsyncMock(return_value=mock_result)
            
            # Mock find_one to return the created document
            created_doc = {
                "_id": mock_result.inserted_id,
                "title": "Test Finding",
                "description": "Test description",
                "severity": "high",
                "finding_type": "vulnerability",
                "affected_assets": ["192.168.1.1"],
                "remediation": "Fix the issue",
                "module_source": "test_module",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "discovered_at": datetime.utcnow()
            }
            mock_collection.find_one = AsyncMock(return_value=created_doc)
            
            with patch('src.repositories.mongodb_base.db_manager') as mock_db_manager:
                mock_db_manager.execute_with_mongodb_retry = AsyncMock(side_effect=mock_retry_function)
                
                result = await repository.create(sample_finding)
                
                assert result is not None
                assert result.title == "Test Finding"
                mock_collection.insert_one.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_id_success(self, repository):
        """Test successful get by ID."""
        with patch.object(repository, '_get_collection') as mock_get_collection:
            mock_collection = AsyncMock()
            mock_get_collection.return_value = mock_collection
            
            # Mock document
            doc = {
                "_id": "test_id",
                "title": "Test Finding",
                "description": "Test description",
                "severity": "high",
                "finding_type": "vulnerability",
                "affected_assets": ["192.168.1.1"],
                "remediation": "Fix the issue",
                "module_source": "test_module",
                "discovered_at": datetime.utcnow()
            }
            mock_collection.find_one = AsyncMock(return_value=doc)
            
            with patch('src.repositories.mongodb_base.db_manager') as mock_db_manager:
                mock_db_manager.execute_with_mongodb_retry = AsyncMock(side_effect=mock_retry_function)
                
                result = await repository.get_by_id("test_id")
                
                assert result is not None
                assert result.id == "test_id"
                assert result.title == "Test Finding"
    
    @pytest.mark.asyncio
    async def test_get_by_id_not_found(self, repository):
        """Test get by ID when entity not found."""
        with patch.object(repository, '_get_collection') as mock_get_collection:
            mock_collection = AsyncMock()
            mock_get_collection.return_value = mock_collection
            mock_collection.find_one = AsyncMock(return_value=None)
            
            with patch('src.repositories.mongodb_base.db_manager') as mock_db_manager:
                mock_db_manager.execute_with_mongodb_retry = AsyncMock(side_effect=mock_retry_function)
                
                result = await repository.get_by_id("nonexistent_id")
                
                assert result is None
    
    @pytest.mark.asyncio
    async def test_update_success(self, repository):
        """Test successful entity update."""
        with patch.object(repository, '_get_collection') as mock_get_collection:
            mock_collection = AsyncMock()
            mock_get_collection.return_value = mock_collection
            
            # Mock updated document
            updated_doc = {
                "_id": "test_id",
                "title": "Updated Finding",
                "description": "Updated description",
                "severity": "critical",
                "finding_type": "vulnerability",
                "affected_assets": ["192.168.1.1"],
                "remediation": "Fix the issue",
                "module_source": "test_module",
                "updated_at": datetime.utcnow(),
                "discovered_at": datetime.utcnow()
            }
            mock_collection.find_one_and_update = AsyncMock(return_value=updated_doc)
            
            with patch('src.repositories.mongodb_base.db_manager') as mock_db_manager:
                mock_db_manager.execute_with_mongodb_retry = AsyncMock(side_effect=mock_retry_function)
                
                updates = {"title": "Updated Finding", "severity": "critical"}
                result = await repository.update("test_id", updates)
                
                assert result is not None
                assert result.title == "Updated Finding"
                assert result.severity == Severity.CRITICAL
    
    @pytest.mark.asyncio
    async def test_delete_success(self, repository):
        """Test successful entity deletion."""
        with patch.object(repository, '_get_collection') as mock_get_collection:
            mock_collection = AsyncMock()
            mock_get_collection.return_value = mock_collection
            
            # Mock delete result
            mock_result = MagicMock()
            mock_result.deleted_count = 1
            mock_collection.delete_one = AsyncMock(return_value=mock_result)
            
            with patch('src.repositories.mongodb_base.db_manager') as mock_db_manager:
                mock_db_manager.execute_with_mongodb_retry = AsyncMock(side_effect=mock_retry_function)
                
                result = await repository.delete("test_id")
                
                assert result is True
    
    @pytest.mark.asyncio
    async def test_delete_not_found(self, repository):
        """Test delete when entity not found."""
        with patch.object(repository, '_get_collection') as mock_get_collection:
            mock_collection = AsyncMock()
            mock_get_collection.return_value = mock_collection
            
            # Mock delete result with no deletions
            mock_result = MagicMock()
            mock_result.deleted_count = 0
            mock_collection.delete_one = AsyncMock(return_value=mock_result)
            
            with patch('src.repositories.mongodb_base.db_manager') as mock_db_manager:
                mock_db_manager.execute_with_mongodb_retry = AsyncMock(side_effect=mock_retry_function)
                
                result = await repository.delete("nonexistent_id")
                
                assert result is False
    
    @pytest.mark.asyncio
    async def test_list_with_filters(self, repository):
        """Test listing entities with filters."""
        with patch.object(repository, '_get_collection') as mock_get_collection:
            mock_collection = MagicMock()
            
            # Mock cursor and documents
            docs = [
                {
                    "_id": "test_id_1",
                    "title": "Finding 1",
                    "description": "Description 1",
                    "severity": "high",
                    "finding_type": "vulnerability",
                    "affected_assets": ["192.168.1.1"],
                    "remediation": "Fix 1",
                    "module_source": "test_module",
                    "discovered_at": datetime.utcnow()
                },
                {
                    "_id": "test_id_2",
                    "title": "Finding 2",
                    "description": "Description 2",
                    "severity": "medium",
                    "finding_type": "vulnerability",
                    "affected_assets": ["192.168.1.2"],
                    "remediation": "Fix 2",
                    "module_source": "test_module",
                    "discovered_at": datetime.utcnow()
                }
            ]
            
            mock_cursor = MagicMock()
            mock_cursor.sort.return_value = mock_cursor
            mock_cursor.skip.return_value = mock_cursor
            mock_cursor.limit.return_value = mock_cursor
            mock_cursor.to_list = AsyncMock(return_value=docs)
            mock_collection.find.return_value = mock_cursor
            
            # Make _get_collection return the mock collection directly
            async def mock_get_collection_func():
                return mock_collection
            mock_get_collection.side_effect = mock_get_collection_func
            
            with patch('src.repositories.mongodb_base.db_manager') as mock_db_manager:
                mock_db_manager.execute_with_mongodb_retry = AsyncMock(side_effect=mock_retry_function)
                
                filters = {"severity": "high"}
                result = await repository.list(filters, limit=10, offset=0)
                
                assert len(result) == 2
                assert all(isinstance(item, SecurityFinding) for item in result)
    
    @pytest.mark.asyncio
    async def test_count(self, repository):
        """Test counting entities."""
        with patch.object(repository, '_get_collection') as mock_get_collection:
            mock_collection = AsyncMock()
            mock_get_collection.return_value = mock_collection
            mock_collection.count_documents = AsyncMock(return_value=5)
            
            with patch('src.repositories.mongodb_base.db_manager') as mock_db_manager:
                mock_db_manager.execute_with_mongodb_retry = AsyncMock(side_effect=mock_retry_function)
                
                result = await repository.count({"severity": "high"})
                
                assert result == 5
    
    @pytest.mark.asyncio
    async def test_find_one(self, repository):
        """Test finding single entity."""
        with patch.object(repository, '_get_collection') as mock_get_collection:
            mock_collection = AsyncMock()
            mock_get_collection.return_value = mock_collection
            
            doc = {
                "_id": "test_id",
                "title": "Test Finding",
                "description": "Test description",
                "severity": "high",
                "finding_type": "vulnerability",
                "affected_assets": ["192.168.1.1"],
                "remediation": "Fix the issue",
                "module_source": "test_module",
                "discovered_at": datetime.utcnow()
            }
            mock_collection.find_one = AsyncMock(return_value=doc)
            
            with patch('src.repositories.mongodb_base.db_manager') as mock_db_manager:
                mock_db_manager.execute_with_mongodb_retry = AsyncMock(side_effect=mock_retry_function)
                
                result = await repository.find_one({"title": "Test Finding"})
                
                assert result is not None
                assert result.title == "Test Finding"
    
    @pytest.mark.asyncio
    async def test_exists(self, repository):
        """Test checking entity existence."""
        with patch.object(repository, 'count') as mock_count:
            mock_count.return_value = 1
            
            result = await repository.exists({"title": "Test Finding"})
            
            assert result is True
            
            mock_count.return_value = 0
            result = await repository.exists({"title": "Nonexistent"})
            
            assert result is False
    
    @pytest.mark.asyncio
    async def test_bulk_create(self, repository):
        """Test bulk entity creation."""
        findings = [
            SecurityFinding(
                id=f"test_id_{i}",
                title=f"Finding {i}",
                description=f"Description {i}",
                severity=Severity.HIGH,
                finding_type=FindingType.VULNERABILITY,
                affected_assets=[f"192.168.1.{i}"],
                remediation=f"Fix {i}",
                module_source="test_module"
            )
            for i in range(3)
        ]
        
        with patch.object(repository, '_get_collection') as mock_get_collection:
            mock_collection = MagicMock()
            
            # Mock insert result
            mock_result = MagicMock()
            mock_result.inserted_ids = [ObjectId() for _ in range(3)]
            mock_collection.insert_many = AsyncMock(return_value=mock_result)
            
            # Mock find result
            created_docs = [
                {
                    "_id": mock_result.inserted_ids[i],
                    "title": f"Finding {i}",
                    "description": f"Description {i}",
                    "severity": "high",
                    "finding_type": "vulnerability",
                    "affected_assets": [f"192.168.1.{i}"],
                    "remediation": f"Fix {i}",
                    "module_source": "test_module",
                    "created_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow(),
                    "discovered_at": datetime.utcnow()
                }
                for i in range(3)
            ]
            
            mock_cursor = MagicMock()
            mock_cursor.to_list = AsyncMock(return_value=created_docs)
            mock_collection.find.return_value = mock_cursor
            
            # Make _get_collection return the mock collection directly
            async def mock_get_collection_func():
                return mock_collection
            mock_get_collection.side_effect = mock_get_collection_func
            
            with patch('src.repositories.mongodb_base.db_manager') as mock_db_manager:
                mock_db_manager.execute_with_mongodb_retry = AsyncMock(side_effect=mock_retry_function)
                
                result = await repository.bulk_create(findings)
                
                assert len(result) == 3
                assert all(isinstance(item, SecurityFinding) for item in result)
    
    @pytest.mark.asyncio
    async def test_create_index(self, repository):
        """Test index creation."""
        with patch.object(repository, '_get_collection') as mock_get_collection:
            mock_collection = AsyncMock()
            mock_get_collection.return_value = mock_collection
            mock_collection.create_index = AsyncMock(return_value="test_index_name")
            
            with patch('src.repositories.mongodb_base.db_manager') as mock_db_manager:
                mock_db_manager.execute_with_mongodb_retry = AsyncMock(side_effect=mock_retry_function)
                
                index_name = await repository.create_index({"severity": 1}, unique=False)
                
                assert index_name == "test_index_name"
                mock_collection.create_index.assert_called_once()
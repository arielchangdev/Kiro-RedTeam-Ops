"""
Unit tests for backup service.
"""
import pytest
import asyncio
import tempfile
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
import json

from src.services.backup.backup_service import (
    BackupService, BackupConfig, BackupMetadata, BackupError
)


@pytest.fixture
def temp_backup_dir():
    """Create temporary backup directory."""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def backup_config(temp_backup_dir):
    """Create test backup configuration."""
    return BackupConfig(
        backup_dir=temp_backup_dir,
        retention_days=7,
        max_backups=10,
        compression_level=6,
        enable_encryption=False,
        mongodb_host="localhost",
        mongodb_port=27017,
        mongodb_database="test_db"
    )


@pytest.fixture
def backup_service(backup_config):
    """Create backup service instance."""
    with patch('src.services.backup.backup_service.get_settings') as mock_settings:
        mock_settings.return_value = Mock(
            mongodb_url="mongodb://localhost:27017",
            mongodb_database="test_db",
            redis_url="redis://localhost:6379",
            redis_db=0
        )
        service = BackupService(backup_config)
        return service


class TestBackupService:
    """Test backup service functionality."""
    
    def test_backup_service_initialization(self, backup_service, backup_config):
        """Test backup service initialization."""
        assert backup_service.config == backup_config
        assert backup_service.backup_dir.exists()
        assert backup_service.metadata_file.exists() or not backup_service._metadata_cache
    
    def test_generate_backup_id(self, backup_service):
        """Test backup ID generation."""
        backup_id = backup_service._generate_backup_id()
        assert backup_id.startswith("backup_")
        assert len(backup_id) > 15  # Should include timestamp
    
    def test_calculate_checksum(self, backup_service, temp_backup_dir):
        """Test checksum calculation."""
        # Create test file
        test_file = Path(temp_backup_dir) / "test.txt"
        test_file.write_text("test content")
        
        checksum = backup_service._calculate_checksum(test_file)
        assert len(checksum) == 64  # SHA256 hex length
        assert checksum.isalnum()
    
    @patch('subprocess.run')
    async def test_backup_mongodb_success(self, mock_run, backup_service, temp_backup_dir):
        """Test successful MongoDB backup."""
        mock_run.return_value = Mock(returncode=0, stderr="")
        
        backup_path = Path(temp_backup_dir) / "test_backup"
        backup_path.mkdir()
        
        result = await backup_service._backup_mongodb(backup_path)
        
        assert result == backup_path / "mongodb"
        mock_run.assert_called_once()
        
        # Check mongodump command
        call_args = mock_run.call_args[0][0]
        assert "mongodump" in call_args
        assert "--host" in call_args
        assert "--db" in call_args
    
    @patch('subprocess.run')
    async def test_backup_mongodb_failure(self, mock_run, backup_service, temp_backup_dir):
        """Test MongoDB backup failure."""
        mock_run.side_effect = subprocess.CalledProcessError(1, "mongodump", stderr="Connection failed")
        
        backup_path = Path(temp_backup_dir) / "test_backup"
        backup_path.mkdir()
        
        with pytest.raises(BackupError, match="MongoDB backup failed"):
            await backup_service._backup_mongodb(backup_path)
    
    @patch('src.services.backup.backup_service.db_manager')
    async def test_backup_redis_success(self, mock_db_manager, backup_service, temp_backup_dir):
        """Test successful Redis backup."""
        # Mock Redis client
        mock_redis = AsyncMock()
        mock_redis.bgsave = AsyncMock()
        mock_redis.info.return_value = {"rdb_bgsave_in_progress": 0}
        mock_redis.save = AsyncMock()
        mock_redis.keys.return_value = ["key1", "key2"]
        mock_redis.type.side_effect = ["string", "hash"]
        mock_redis.get.return_value = "value1"
        mock_redis.hgetall.return_value = {"field": "value"}
        
        mock_db_manager.connect_redis.return_value = mock_redis
        
        backup_path = Path(temp_backup_dir) / "test_backup"
        backup_path.mkdir()
        
        result = await backup_service._backup_redis(backup_path)
        
        assert result == backup_path / "redis_dump.rdb"
        assert result.exists()
        
        # Verify Redis operations were called
        mock_redis.bgsave.assert_called_once()
        mock_redis.save.assert_called_once()
        mock_redis.keys.assert_called_once_with('*')
    
    async def test_backup_configuration(self, backup_service, temp_backup_dir):
        """Test configuration backup."""
        backup_path = Path(temp_backup_dir) / "test_backup"
        backup_path.mkdir()
        
        # Create mock configuration files
        docker_dir = Path("docker")
        docker_dir.mkdir(exist_ok=True)
        (docker_dir / "test.conf").write_text("test config")
        
        try:
            result = await backup_service._backup_configuration(backup_path)
            
            assert result == backup_path / "configuration.tar.gz"
            assert result.exists()
            
            # Verify archive contains expected files
            import tarfile
            with tarfile.open(result, "r:gz") as tar:
                names = tar.getnames()
                assert any("docker" in name for name in names)
        
        finally:
            # Clean up
            if docker_dir.exists():
                shutil.rmtree(docker_dir)
    
    async def test_backup_application_data(self, backup_service, temp_backup_dir):
        """Test application data backup."""
        backup_path = Path(temp_backup_dir) / "test_backup"
        backup_path.mkdir()
        
        # Create mock application data
        storage_dir = Path("storage")
        storage_dir.mkdir(exist_ok=True)
        (storage_dir / "test.dat").write_text("test data")
        
        try:
            result = await backup_service._backup_application_data(backup_path)
            
            assert result == backup_path / "application_data.tar.gz"
            assert result.exists()
            
            # Verify archive contains expected files
            import tarfile
            with tarfile.open(result, "r:gz") as tar:
                names = tar.getnames()
                assert any("storage" in name for name in names)
        
        finally:
            # Clean up
            if storage_dir.exists():
                shutil.rmtree(storage_dir)
    
    async def test_create_compressed_archive(self, backup_service, temp_backup_dir):
        """Test compressed archive creation."""
        backup_path = Path(temp_backup_dir) / "test_backup"
        backup_path.mkdir()
        
        # Create test files
        (backup_path / "test1.txt").write_text("content1")
        (backup_path / "test2.txt").write_text("content2")
        
        result = await backup_service._create_compressed_archive(backup_path, "test_backup")
        
        assert result.exists()
        assert result.suffix == ".gz"
        
        # Verify archive contents
        import tarfile
        with tarfile.open(result, "r:gz") as tar:
            names = tar.getnames()
            assert "test_backup/test1.txt" in names
            assert "test_backup/test2.txt" in names
    
    @patch('src.services.backup.backup_service.db_manager')
    @patch('subprocess.run')
    async def test_create_full_backup_success(self, mock_run, mock_db_manager, backup_service):
        """Test successful full backup creation."""
        # Mock subprocess calls
        mock_run.return_value = Mock(returncode=0, stderr="")
        
        # Mock Redis client
        mock_redis = AsyncMock()
        mock_redis.bgsave = AsyncMock()
        mock_redis.info.return_value = {"rdb_bgsave_in_progress": 0}
        mock_redis.save = AsyncMock()
        mock_redis.keys.return_value = []
        mock_db_manager.connect_redis.return_value = mock_redis
        
        # Mock backup methods to avoid file system operations
        with patch.object(backup_service, '_backup_mongodb') as mock_mongodb, \
             patch.object(backup_service, '_backup_redis') as mock_redis_backup, \
             patch.object(backup_service, '_backup_configuration') as mock_config, \
             patch.object(backup_service, '_backup_application_data') as mock_data, \
             patch.object(backup_service, '_create_compressed_archive') as mock_archive:
            
            # Setup mock returns
            mock_mongodb.return_value = Path("mongodb")
            mock_redis_backup.return_value = Path("redis")
            mock_config.return_value = Path("config.tar.gz")
            mock_data.return_value = Path("data.tar.gz")
            
            # Create mock archive file
            archive_path = backup_service.backup_dir / "test_backup.tar.gz"
            archive_path.write_text("mock archive")
            mock_archive.return_value = archive_path
            
            result = await backup_service.create_full_backup()
            
            assert isinstance(result, BackupMetadata)
            assert result.status == "success"
            assert result.backup_type == "full"
            assert result.size_bytes > 0
            assert result.duration_seconds >= 0
            assert result.checksum is not None
            
            # Verify all backup methods were called
            mock_mongodb.assert_called_once()
            mock_redis_backup.assert_called_once()
            mock_config.assert_called_once()
            mock_data.assert_called_once()
            mock_archive.assert_called_once()
    
    @patch('subprocess.run')
    async def test_create_full_backup_failure(self, mock_run, backup_service):
        """Test full backup creation failure."""
        # Mock subprocess failure
        mock_run.side_effect = subprocess.CalledProcessError(1, "mongodump", stderr="Connection failed")
        
        with pytest.raises(BackupError, match="Full backup failed"):
            await backup_service.create_full_backup()
        
        # Check that failed backup is recorded
        failed_backups = [b for b in backup_service._metadata_cache if b.status == "failed"]
        assert len(failed_backups) > 0
    
    def test_list_backups(self, backup_service):
        """Test listing backups."""
        # Add test backup metadata
        test_backup = BackupMetadata(
            backup_id="test_backup_1",
            timestamp=datetime.now(),
            backup_type="full",
            size_bytes=1024,
            duration_seconds=30.0,
            status="success",
            files=["test.tar.gz"],
            checksum="abc123"
        )
        backup_service._metadata_cache.append(test_backup)
        
        backups = backup_service.list_backups()
        
        assert len(backups) >= 1
        assert test_backup in backups
        
        # Should be sorted by timestamp, most recent first
        if len(backups) > 1:
            for i in range(len(backups) - 1):
                assert backups[i].timestamp >= backups[i + 1].timestamp
    
    def test_get_backup_info(self, backup_service):
        """Test getting backup information."""
        # Add test backup metadata
        test_backup = BackupMetadata(
            backup_id="test_backup_1",
            timestamp=datetime.now(),
            backup_type="full",
            size_bytes=1024,
            duration_seconds=30.0,
            status="success",
            files=["test.tar.gz"],
            checksum="abc123"
        )
        backup_service._metadata_cache.append(test_backup)
        
        # Test existing backup
        info = backup_service.get_backup_info("test_backup_1")
        assert info == test_backup
        
        # Test non-existing backup
        info = backup_service.get_backup_info("non_existing")
        assert info is None
    
    async def test_verify_backup_success(self, backup_service, temp_backup_dir):
        """Test successful backup verification."""
        # Create test backup file
        backup_file = Path(temp_backup_dir) / "test_backup.tar.gz"
        
        # Create a valid tar.gz file
        import tarfile
        with tarfile.open(backup_file, "w:gz") as tar:
            # Add a test file
            test_content = b"test content"
            import io
            tarinfo = tarfile.TarInfo(name="test.txt")
            tarinfo.size = len(test_content)
            tar.addfile(tarinfo, io.BytesIO(test_content))
        
        # Calculate checksum
        checksum = backup_service._calculate_checksum(backup_file)
        
        # Add test backup metadata
        test_backup = BackupMetadata(
            backup_id="test_backup_1",
            timestamp=datetime.now(),
            backup_type="full",
            size_bytes=backup_file.stat().st_size,
            duration_seconds=30.0,
            status="success",
            files=[str(backup_file)],
            checksum=checksum
        )
        backup_service._metadata_cache.append(test_backup)
        
        result = await backup_service.verify_backup("test_backup_1")
        assert result is True
    
    async def test_verify_backup_failure(self, backup_service):
        """Test backup verification failure."""
        # Add test backup metadata with non-existing file
        test_backup = BackupMetadata(
            backup_id="test_backup_1",
            timestamp=datetime.now(),
            backup_type="full",
            size_bytes=1024,
            duration_seconds=30.0,
            status="success",
            files=["/non/existing/file.tar.gz"],
            checksum="abc123"
        )
        backup_service._metadata_cache.append(test_backup)
        
        result = await backup_service.verify_backup("test_backup_1")
        assert result is False
    
    async def test_cleanup_old_backups(self, backup_service, temp_backup_dir):
        """Test cleanup of old backups."""
        # Create old backup files
        old_backup_file = Path(temp_backup_dir) / "old_backup.tar.gz"
        old_backup_file.write_text("old backup")
        
        recent_backup_file = Path(temp_backup_dir) / "recent_backup.tar.gz"
        recent_backup_file.write_text("recent backup")
        
        # Add backup metadata
        old_backup = BackupMetadata(
            backup_id="old_backup",
            timestamp=datetime.now() - timedelta(days=10),  # Older than retention
            backup_type="full",
            size_bytes=1024,
            duration_seconds=30.0,
            status="success",
            files=[str(old_backup_file)],
            checksum="old123"
        )
        
        recent_backup = BackupMetadata(
            backup_id="recent_backup",
            timestamp=datetime.now() - timedelta(days=1),  # Within retention
            backup_type="full",
            size_bytes=1024,
            duration_seconds=30.0,
            status="success",
            files=[str(recent_backup_file)],
            checksum="recent123"
        )
        
        backup_service._metadata_cache.extend([old_backup, recent_backup])
        
        await backup_service.cleanup_old_backups()
        
        # Old backup should be removed
        assert old_backup not in backup_service._metadata_cache
        assert not old_backup_file.exists()
        
        # Recent backup should remain
        assert recent_backup in backup_service._metadata_cache
        assert recent_backup_file.exists()
    
    async def test_get_backup_status(self, backup_service):
        """Test getting backup system status."""
        # Add test backup metadata
        successful_backup = BackupMetadata(
            backup_id="success_backup",
            timestamp=datetime.now(),
            backup_type="full",
            size_bytes=2048,
            duration_seconds=30.0,
            status="success",
            files=["success.tar.gz"],
            checksum="success123"
        )
        
        failed_backup = BackupMetadata(
            backup_id="failed_backup",
            timestamp=datetime.now() - timedelta(hours=1),
            backup_type="full",
            size_bytes=0,
            duration_seconds=15.0,
            status="failed",
            files=[],
            checksum=None,
            error_message="Test failure"
        )
        
        backup_service._metadata_cache.extend([successful_backup, failed_backup])
        
        status = await backup_service.get_backup_status()
        
        assert status["total_backups"] == 2
        assert status["successful_backups"] == 1
        assert status["failed_backups"] == 1
        assert status["total_size_bytes"] == 2048
        assert status["total_size_mb"] == 2.0
        assert status["latest_backup"]["backup_id"] == "success_backup"
        assert status["latest_backup"]["status"] == "success"
        assert status["retention_days"] == backup_service.config.retention_days
        assert status["max_backups"] == backup_service.config.max_backups


@pytest.mark.asyncio
class TestBackupServiceIntegration:
    """Integration tests for backup service."""
    
    async def test_backup_metadata_persistence(self, backup_service):
        """Test that backup metadata is properly saved and loaded."""
        # Add test backup
        test_backup = BackupMetadata(
            backup_id="persistence_test",
            timestamp=datetime.now(),
            backup_type="full",
            size_bytes=1024,
            duration_seconds=30.0,
            status="success",
            files=["test.tar.gz"],
            checksum="persist123"
        )
        
        backup_service._metadata_cache.append(test_backup)
        backup_service._save_metadata()
        
        # Create new service instance to test loading
        new_service = BackupService(backup_service.config)
        
        # Check that metadata was loaded
        loaded_backups = new_service.list_backups()
        assert len(loaded_backups) >= 1
        
        # Find our test backup
        found_backup = None
        for backup in loaded_backups:
            if backup.backup_id == "persistence_test":
                found_backup = backup
                break
        
        assert found_backup is not None
        assert found_backup.backup_type == "full"
        assert found_backup.status == "success"
        assert found_backup.checksum == "persist123"
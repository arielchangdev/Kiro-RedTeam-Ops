"""
Database performance tests
測試資料庫效能
"""
import pytest
import asyncio
import time
import statistics
from typing import List, Dict, Any
from unittest.mock import AsyncMock, MagicMock, patch

from src.repositories.mongodb_base import MongoDBBase
from src.repositories.exercise_result_repository import ExerciseResultRepository
from src.repositories.target_config_repository import TargetConfigRepository
from src.repositories.security_finding_repository import SecurityFindingRepository
from src.core.interfaces.data_models import TargetConfig, ExerciseResult, SecurityFinding


class TestDatabasePerformance:
    """資料庫效能測試"""
    
    @pytest.mark.asyncio
    async def test_database_connection_performance(self, mock_database, performance_metrics_collector):
        """測試資料庫連線效能"""
        connection_times = []
        
        # Test multiple connection attempts
        for i in range(10):
            start_time = time.time()
            
            # Mock database connection
            with patch('src.repositories.mongodb_base.MongoDBBase._get_database') as mock_get_db:
                mock_get_db.return_value = mock_database
                
                repo = MongoDBBase('test_collection')
                await repo._get_database()  # Simulate connection
                
            end_time = time.time()
            connection_time = end_time - start_time
            connection_times.append(connection_time)
            performance_metrics_collector.record_database_operation('connection', connection_time)
        
        avg_connection_time = statistics.mean(connection_times)
        max_connection_time = max(connection_times)
        
        # Assert connection performance
        assert avg_connection_time < 0.1, f"Average connection time {avg_connection_time:.3f}s too high"
        assert max_connection_time < 0.5, f"Max connection time {max_connection_time:.3f}s too high"
    
    @pytest.mark.asyncio
    async def test_crud_operations_performance(self, mock_database, performance_metrics_collector):
        """測試CRUD操作效能"""
        
        with patch('src.repositories.mongodb_base.MongoDBBase._get_database') as mock_get_db:
            mock_get_db.return_value = mock_database
            
            repo = ExerciseResultRepository()
            
            # Test CREATE performance
            create_times = []
            for i in range(20):
                exercise_result = ExerciseResult(
                    exercise_id=f'perf-test-{i}',
                    target_config=TargetConfig(
                        id=f'target-{i}',
                        name=f'Performance Test {i}',
                        domain=f'test{i}.example.com',
                        ip_ranges=[f'192.168.{i}.0/24'],
                        excluded_ips=[],
                        authorized_by='test-user',
                        authorization_document='test-doc',
                        test_scope={'reconnaissance': True}
                    ),
                    execution_timeline=[],
                    findings=[],
                    attack_paths=[],
                    recommendations=[],
                    risk_score=5.0,
                    status='completed'
                )
                
                start_time = time.time()
                await repo.create(exercise_result)
                end_time = time.time()
                
                create_time = end_time - start_time
                create_times.append(create_time)
                performance_metrics_collector.record_database_operation('create', create_time)
            
            # Test READ performance
            read_times = []
            for i in range(20):
                start_time = time.time()
                await repo.find_by_id(f'perf-test-{i}')
                end_time = time.time()
                
                read_time = end_time - start_time
                read_times.append(read_time)
                performance_metrics_collector.record_database_operation('read', read_time)
            
            # Test UPDATE performance
            update_times = []
            for i in range(10):
                start_time = time.time()
                await repo.update(f'perf-test-{i}', {'status': 'updated'})
                end_time = time.time()
                
                update_time = end_time - start_time
                update_times.append(update_time)
                performance_metrics_collector.record_database_operation('update', update_time)
            
            # Test DELETE performance
            delete_times = []
            for i in range(10):
                start_time = time.time()
                await repo.delete(f'perf-test-{i}')
                end_time = time.time()
                
                delete_time = end_time - start_time
                delete_times.append(delete_time)
                performance_metrics_collector.record_database_operation('delete', delete_time)
        
        # Assert CRUD performance
        assert statistics.mean(create_times) < 0.1, f"Average CREATE time too high: {statistics.mean(create_times):.3f}s"
        assert statistics.mean(read_times) < 0.05, f"Average READ time too high: {statistics.mean(read_times):.3f}s"
        assert statistics.mean(update_times) < 0.1, f"Average UPDATE time too high: {statistics.mean(update_times):.3f}s"
        assert statistics.mean(delete_times) < 0.1, f"Average DELETE time too high: {statistics.mean(delete_times):.3f}s"
    
    @pytest.mark.asyncio
    async def test_concurrent_database_access(self, mock_database, performance_metrics_collector):
        """測試並發資料庫存取"""
        concurrent_operations = 20
        operation_results = []
        
        async def concurrent_database_operation(operation_id: int):
            """並發資料庫操作"""
            try:
                with patch('src.repositories.mongodb_base.MongoDBBase._get_database') as mock_get_db:
                    mock_get_db.return_value = mock_database
                    
                    repo = TargetConfigRepository()
                    
                    # Perform mixed operations
                    start_time = time.time()
                    
                    # CREATE
                    target_config = TargetConfig(
                        id=f'concurrent-{operation_id}',
                        name=f'Concurrent Test {operation_id}',
                        domain=f'concurrent{operation_id}.example.com',
                        ip_ranges=[f'10.0.{operation_id}.0/24'],
                        excluded_ips=[],
                        authorized_by='test-user',
                        authorization_document='test-doc',
                        test_scope={'reconnaissance': True}
                    )
                    await repo.create(target_config)
                    
                    # READ
                    await repo.find_by_id(f'concurrent-{operation_id}')
                    
                    # UPDATE
                    await repo.update(f'concurrent-{operation_id}', {'name': f'Updated {operation_id}'})
                    
                    end_time = time.time()
                    operation_time = end_time - start_time
                    
                    operation_results.append({
                        'operation_id': operation_id,
                        'success': True,
                        'duration': operation_time
                    })
                    
                    performance_metrics_collector.record_database_operation(
                        f'concurrent_mixed_{operation_id}', operation_time
                    )
                    
            except Exception as e:
                operation_results.append({
                    'operation_id': operation_id,
                    'success': False,
                    'error': str(e)
                })
                performance_metrics_collector.record_error(str(e))
        
        # Execute concurrent operations
        start_time = time.time()
        tasks = [concurrent_database_operation(i) for i in range(concurrent_operations)]
        await asyncio.gather(*tasks, return_exceptions=True)
        total_time = time.time() - start_time
        
        # Analyze results
        successful_operations = [r for r in operation_results if r['success']]
        failed_operations = [r for r in operation_results if not r['success']]
        
        success_rate = len(successful_operations) / len(operation_results)
        avg_operation_time = statistics.mean([r['duration'] for r in successful_operations]) if successful_operations else 0
        
        # Assert concurrent access performance
        assert success_rate >= 0.95, f"Success rate {success_rate:.2%} too low for concurrent access"
        assert avg_operation_time < 1.0, f"Average operation time {avg_operation_time:.3f}s too high"
        assert len(failed_operations) == 0, f"Failed operations: {failed_operations}"
        assert total_time < 10.0, f"Total concurrent execution time {total_time:.2f}s too high"
    
    @pytest.mark.asyncio
    async def test_bulk_operations_performance(self, mock_database, performance_metrics_collector):
        """測試批量操作效能"""
        bulk_size = 100
        
        with patch('src.repositories.mongodb_base.MongoDBBase._get_database') as mock_get_db:
            mock_get_db.return_value = mock_database
            
            # Mock bulk operations
            mock_database['security_findings'].insert_many = AsyncMock(return_value=MagicMock(inserted_ids=[f'bulk-{i}' for i in range(bulk_size)]))
            mock_database['security_findings'].find = MagicMock(return_value=AsyncMock())
            mock_database['security_findings'].update_many = AsyncMock(return_value=MagicMock(modified_count=bulk_size))
            mock_database['security_findings'].delete_many = AsyncMock(return_value=MagicMock(deleted_count=bulk_size))
            
            repo = SecurityFindingRepository()
            
            # Test bulk INSERT
            findings = []
            for i in range(bulk_size):
                finding = SecurityFinding(
                    id=f'bulk-finding-{i}',
                    title=f'Bulk Finding {i}',
                    description=f'Description for finding {i}',
                    severity='medium',
                    cvss_score=5.0,
                    affected_assets=[f'asset-{i}'],
                    exploit_proof=None,
                    remediation=f'Fix for finding {i}',
                    references=[]
                )
                findings.append(finding)
            
            start_time = time.time()
            await repo.bulk_create(findings)
            bulk_insert_time = time.time() - start_time
            
            performance_metrics_collector.record_database_operation('bulk_insert', bulk_insert_time)
            
            # Test bulk READ
            start_time = time.time()
            await repo.find_all()
            bulk_read_time = time.time() - start_time
            
            performance_metrics_collector.record_database_operation('bulk_read', bulk_read_time)
            
            # Test bulk UPDATE
            start_time = time.time()
            await repo.bulk_update({'severity': 'medium'}, {'severity': 'high'})
            bulk_update_time = time.time() - start_time
            
            performance_metrics_collector.record_database_operation('bulk_update', bulk_update_time)
        
        # Assert bulk operation performance
        assert bulk_insert_time < 2.0, f"Bulk insert time {bulk_insert_time:.3f}s too high for {bulk_size} records"
        assert bulk_read_time < 1.0, f"Bulk read time {bulk_read_time:.3f}s too high for {bulk_size} records"
        assert bulk_update_time < 1.5, f"Bulk update time {bulk_update_time:.3f}s too high for {bulk_size} records"
        
        # Calculate operations per second
        insert_ops_per_sec = bulk_size / bulk_insert_time
        read_ops_per_sec = bulk_size / bulk_read_time
        update_ops_per_sec = bulk_size / bulk_update_time
        
        assert insert_ops_per_sec >= 50, f"Bulk insert rate {insert_ops_per_sec:.1f} ops/sec too low"
        assert read_ops_per_sec >= 100, f"Bulk read rate {read_ops_per_sec:.1f} ops/sec too low"
        assert update_ops_per_sec >= 75, f"Bulk update rate {update_ops_per_sec:.1f} ops/sec too low"
    
    @pytest.mark.asyncio
    async def test_query_optimization_performance(self, mock_database, performance_metrics_collector):
        """測試查詢最佳化效能"""
        
        with patch('src.repositories.mongodb_base.MongoDBBase._get_database') as mock_get_db:
            mock_get_db.return_value = mock_database
            
            # Mock optimized queries
            mock_cursor = AsyncMock()
            mock_cursor.to_list = AsyncMock(return_value=[{'_id': f'opt-{i}', 'data': f'test-{i}'} for i in range(50)])
            mock_database['exercise_results'].find = MagicMock(return_value=mock_cursor)
            mock_database['exercise_results'].aggregate = MagicMock(return_value=mock_cursor)
            
            repo = ExerciseResultRepository()
            
            # Test indexed query performance
            start_time = time.time()
            await repo.find_by_criteria({'status': 'completed'})
            indexed_query_time = time.time() - start_time
            
            performance_metrics_collector.record_database_operation('indexed_query', indexed_query_time)
            
            # Test range query performance
            start_time = time.time()
            await repo.find_by_date_range('2024-01-01', '2024-12-31')
            range_query_time = time.time() - start_time
            
            performance_metrics_collector.record_database_operation('range_query', range_query_time)
            
            # Test aggregation query performance
            start_time = time.time()
            await repo.aggregate_statistics()
            aggregation_time = time.time() - start_time
            
            performance_metrics_collector.record_database_operation('aggregation', aggregation_time)
            
            # Test complex query performance
            start_time = time.time()
            await repo.find_by_complex_criteria({
                'status': 'completed',
                'risk_score': {'$gte': 5.0},
                'created_at': {'$gte': '2024-01-01'}
            })
            complex_query_time = time.time() - start_time
            
            performance_metrics_collector.record_database_operation('complex_query', complex_query_time)
        
        # Assert query performance
        assert indexed_query_time < 0.1, f"Indexed query time {indexed_query_time:.3f}s too high"
        assert range_query_time < 0.2, f"Range query time {range_query_time:.3f}s too high"
        assert aggregation_time < 0.5, f"Aggregation time {aggregation_time:.3f}s too high"
        assert complex_query_time < 0.3, f"Complex query time {complex_query_time:.3f}s too high"
    
    @pytest.mark.asyncio
    async def test_database_connection_pooling(self, mock_database, performance_metrics_collector):
        """測試資料庫連線池效能"""
        pool_size = 10
        concurrent_requests = 20
        
        connection_times = []
        active_connections = 0
        max_active_connections = 0
        
        async def database_operation(operation_id: int):
            """資料庫操作"""
            nonlocal active_connections, max_active_connections
            
            start_time = time.time()
            
            # Simulate getting connection from pool
            active_connections += 1
            max_active_connections = max(max_active_connections, active_connections)
            
            try:
                with patch('src.repositories.mongodb_base.MongoDBBase._get_database') as mock_get_db:
                    mock_get_db.return_value = mock_database
                    
                    repo = TargetConfigRepository()
                    
                    # Simulate database operation
                    await repo.find_by_id(f'pool-test-{operation_id}')
                    await asyncio.sleep(0.1)  # Simulate processing time
                    
            finally:
                active_connections -= 1
                
            end_time = time.time()
            operation_time = end_time - start_time
            connection_times.append(operation_time)
            
            performance_metrics_collector.record_database_operation(
                f'pooled_operation_{operation_id}', operation_time
            )
        
        # Execute concurrent database operations
        start_time = time.time()
        tasks = [database_operation(i) for i in range(concurrent_requests)]
        await asyncio.gather(*tasks)
        total_time = time.time() - start_time
        
        avg_operation_time = statistics.mean(connection_times)
        
        # Assert connection pooling performance
        assert max_active_connections <= pool_size, f"Connection pool exceeded: {max_active_connections} > {pool_size}"
        assert avg_operation_time < 0.5, f"Average pooled operation time {avg_operation_time:.3f}s too high"
        assert total_time < 5.0, f"Total pooled operations time {total_time:.2f}s too high"
        assert len(connection_times) == concurrent_requests, "Some operations failed to complete"
    
    @pytest.mark.asyncio
    async def test_database_transaction_performance(self, mock_database, performance_metrics_collector):
        """測試資料庫交易效能"""
        transaction_count = 10
        
        with patch('src.repositories.mongodb_base.MongoDBBase._get_database') as mock_get_db:
            mock_get_db.return_value = mock_database
            
            # Mock transaction operations
            mock_session = AsyncMock()
            mock_database.client.start_session = MagicMock(return_value=mock_session)
            
            repo = ExerciseResultRepository()
            
            transaction_times = []
            
            for i in range(transaction_count):
                start_time = time.time()
                
                # Simulate transaction
                async with mock_session.start_transaction():
                    # Multiple operations in transaction
                    exercise_result = ExerciseResult(
                        exercise_id=f'transaction-{i}',
                        target_config=TargetConfig(
                            id=f'trans-target-{i}',
                            name=f'Transaction Test {i}',
                            domain=f'trans{i}.example.com',
                            ip_ranges=[f'172.16.{i}.0/24'],
                            excluded_ips=[],
                            authorized_by='test-user',
                            authorization_document='test-doc',
                            test_scope={'reconnaissance': True}
                        ),
                        execution_timeline=[],
                        findings=[],
                        attack_paths=[],
                        recommendations=[],
                        risk_score=7.0,
                        status='completed'
                    )
                    
                    await repo.create(exercise_result)
                    await repo.update(f'transaction-{i}', {'status': 'verified'})
                
                end_time = time.time()
                transaction_time = end_time - start_time
                transaction_times.append(transaction_time)
                
                performance_metrics_collector.record_database_operation(
                    f'transaction_{i}', transaction_time
                )
        
        avg_transaction_time = statistics.mean(transaction_times)
        max_transaction_time = max(transaction_times)
        
        # Assert transaction performance
        assert avg_transaction_time < 0.5, f"Average transaction time {avg_transaction_time:.3f}s too high"
        assert max_transaction_time < 1.0, f"Max transaction time {max_transaction_time:.3f}s too high"
        assert len(transaction_times) == transaction_count, "Some transactions failed to complete"
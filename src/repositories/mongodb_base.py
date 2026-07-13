"""
Base MongoDB repository implementation.
Provides common MongoDB operations for all repositories.
"""
import logging
from typing import List, Optional, Dict, Any, TypeVar, Generic, Type
from datetime import datetime
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo.errors import DuplicateKeyError, OperationFailure
from pydantic import BaseModel

from .base import IBaseRepository
from ..core.config.database import db_manager

T = TypeVar('T', bound=BaseModel)


class RepositoryError(Exception):
    """Base repository error."""
    pass


class EntityNotFoundError(RepositoryError):
    """Entity not found error."""
    pass


class DuplicateEntityError(RepositoryError):
    """Duplicate entity error."""
    pass


class ValidationError(RepositoryError):
    """Entity validation error."""
    pass


class MongoDBRepository(IBaseRepository[T], Generic[T]):
    """Base MongoDB repository implementation."""
    
    def __init__(self, collection_name: str, entity_class: Type[T]):
        """
        Initialize MongoDB repository.
        
        Args:
            collection_name: Name of the MongoDB collection
            entity_class: Pydantic model class for the entity
        """
        self.collection_name = collection_name
        self.entity_class = entity_class
        self.logger = logging.getLogger(f"{__name__}.{collection_name}")
        self._collection: Optional[AsyncIOMotorCollection] = None
    
    async def _get_collection(self) -> AsyncIOMotorCollection:
        """Get MongoDB collection instance."""
        async with db_manager.get_mongodb_session() as db:
            return db[self.collection_name]
    
    def _entity_to_doc(self, entity: T) -> Dict[str, Any]:
        """Convert entity to MongoDB document."""
        doc = entity.model_dump()
        
        # Handle ID field conversion
        if 'id' in doc:
            doc['_id'] = doc.pop('id')
        
        # Convert datetime objects to ensure proper serialization
        for key, value in doc.items():
            if isinstance(value, datetime):
                doc[key] = value
        
        return doc
    
    def _doc_to_entity(self, doc: Dict[str, Any]) -> T:
        """Convert MongoDB document to entity."""
        if doc is None:
            return None
        
        # Handle ID field conversion
        if '_id' in doc:
            doc['id'] = str(doc.pop('_id'))
        
        try:
            return self.entity_class(**doc)
        except Exception as e:
            self.logger.error(f"Failed to convert document to entity: {e}")
            raise ValidationError(f"Invalid document format: {e}")
    
    def _build_filter(self, filters: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Build MongoDB filter from generic filters."""
        if not filters:
            return {}
        
        mongo_filter = {}
        for key, value in filters.items():
            if key == 'id':
                # Convert ID to ObjectId if it's a valid ObjectId string
                try:
                    mongo_filter['_id'] = ObjectId(value) if isinstance(value, str) else value
                except:
                    mongo_filter['_id'] = value
            else:
                mongo_filter[key] = value
        
        return mongo_filter
    
    async def create(self, entity: T) -> T:
        """
        Create new entity in MongoDB.
        
        Args:
            entity: Entity to create
            
        Returns:
            T: Created entity with ID
            
        Raises:
            DuplicateEntityError: If entity already exists
            RepositoryError: If creation fails
        """
        try:
            collection = await self._get_collection()
            doc = self._entity_to_doc(entity)
            
            # Generate ObjectId if not provided
            if '_id' not in doc:
                doc['_id'] = ObjectId()
            
            # Add timestamps
            now = datetime.utcnow()
            if 'created_at' not in doc:
                doc['created_at'] = now
            if 'updated_at' not in doc:
                doc['updated_at'] = now
            
            result = await db_manager.execute_with_mongodb_retry(
                collection.insert_one, doc
            )
            
            # Retrieve the created document
            created_doc = await db_manager.execute_with_mongodb_retry(
                collection.find_one, {'_id': result.inserted_id}
            )
            
            created_entity = self._doc_to_entity(created_doc)
            self.logger.info(f"Created entity with ID: {result.inserted_id}")
            return created_entity
            
        except DuplicateKeyError as e:
            self.logger.warning(f"Duplicate entity creation attempted: {e}")
            raise DuplicateEntityError(f"Entity already exists: {e}")
        except Exception as e:
            self.logger.error(f"Failed to create entity: {e}")
            raise RepositoryError(f"Creation failed: {e}")
    
    async def get_by_id(self, entity_id: str) -> Optional[T]:
        """
        Get entity by ID.
        
        Args:
            entity_id: Entity identifier
            
        Returns:
            Optional[T]: Entity if found, None otherwise
        """
        try:
            collection = await self._get_collection()
            
            # Convert string ID to ObjectId if needed
            try:
                object_id = ObjectId(entity_id)
            except:
                object_id = entity_id
            
            doc = await db_manager.execute_with_mongodb_retry(
                collection.find_one, {'_id': object_id}
            )
            
            if doc:
                self.logger.debug(f"Found entity with ID: {entity_id}")
                return self._doc_to_entity(doc)
            
            self.logger.debug(f"Entity not found with ID: {entity_id}")
            return None
            
        except Exception as e:
            self.logger.error(f"Failed to get entity by ID {entity_id}: {e}")
            raise RepositoryError(f"Get by ID failed: {e}")
    
    async def update(self, entity_id: str, updates: Dict[str, Any]) -> Optional[T]:
        """
        Update entity.
        
        Args:
            entity_id: Entity identifier
            updates: Fields to update
            
        Returns:
            Optional[T]: Updated entity if found, None otherwise
        """
        try:
            collection = await self._get_collection()
            
            # Convert string ID to ObjectId if needed
            try:
                object_id = ObjectId(entity_id)
            except:
                object_id = entity_id
            
            # Add updated timestamp
            updates = updates.copy()
            updates['updated_at'] = datetime.utcnow()
            
            # Remove ID from updates if present
            updates.pop('id', None)
            updates.pop('_id', None)
            
            result = await db_manager.execute_with_mongodb_retry(
                collection.find_one_and_update,
                {'_id': object_id},
                {'$set': updates},
                return_document=True
            )
            
            if result:
                self.logger.info(f"Updated entity with ID: {entity_id}")
                return self._doc_to_entity(result)
            
            self.logger.warning(f"Entity not found for update with ID: {entity_id}")
            return None
            
        except Exception as e:
            self.logger.error(f"Failed to update entity {entity_id}: {e}")
            raise RepositoryError(f"Update failed: {e}")
    
    async def delete(self, entity_id: str) -> bool:
        """
        Delete entity.
        
        Args:
            entity_id: Entity identifier
            
        Returns:
            bool: True if deleted, False if not found
        """
        try:
            collection = await self._get_collection()
            
            # Convert string ID to ObjectId if needed
            try:
                object_id = ObjectId(entity_id)
            except:
                object_id = entity_id
            
            result = await db_manager.execute_with_mongodb_retry(
                collection.delete_one, {'_id': object_id}
            )
            
            if result.deleted_count > 0:
                self.logger.info(f"Deleted entity with ID: {entity_id}")
                return True
            
            self.logger.warning(f"Entity not found for deletion with ID: {entity_id}")
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to delete entity {entity_id}: {e}")
            raise RepositoryError(f"Delete failed: {e}")
    
    async def list(self, filters: Optional[Dict[str, Any]] = None, 
                   limit: Optional[int] = None, 
                   offset: Optional[int] = None,
                   sort_by: Optional[str] = None,
                   sort_order: int = 1) -> List[T]:
        """
        List entities with optional filtering, pagination, and sorting.
        
        Args:
            filters: Optional filters to apply
            limit: Maximum number of results
            offset: Number of results to skip
            sort_by: Field to sort by
            sort_order: Sort order (1 for ascending, -1 for descending)
            
        Returns:
            List[T]: List of entities
        """
        try:
            collection = await self._get_collection()
            mongo_filter = self._build_filter(filters)
            
            # Build cursor
            cursor = collection.find(mongo_filter)
            
            # Apply sorting
            if sort_by:
                cursor = cursor.sort(sort_by, sort_order)
            
            # Apply pagination
            if offset:
                cursor = cursor.skip(offset)
            if limit:
                cursor = cursor.limit(limit)
            
            docs = await db_manager.execute_with_mongodb_retry(
                cursor.to_list, length=None
            )
            
            entities = [self._doc_to_entity(doc) for doc in docs]
            self.logger.debug(f"Listed {len(entities)} entities with filters: {filters}")
            return entities
            
        except Exception as e:
            self.logger.error(f"Failed to list entities: {e}")
            raise RepositoryError(f"List failed: {e}")
    
    async def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """
        Count entities matching filters.
        
        Args:
            filters: Optional filters to apply
            
        Returns:
            int: Number of matching entities
        """
        try:
            collection = await self._get_collection()
            mongo_filter = self._build_filter(filters)
            
            count = await db_manager.execute_with_mongodb_retry(
                collection.count_documents, mongo_filter
            )
            
            self.logger.debug(f"Counted {count} entities with filters: {filters}")
            return count
            
        except Exception as e:
            self.logger.error(f"Failed to count entities: {e}")
            raise RepositoryError(f"Count failed: {e}")
    
    async def find_one(self, filters: Dict[str, Any]) -> Optional[T]:
        """
        Find single entity by filters.
        
        Args:
            filters: Filters to apply
            
        Returns:
            Optional[T]: Entity if found, None otherwise
        """
        try:
            collection = await self._get_collection()
            mongo_filter = self._build_filter(filters)
            
            doc = await db_manager.execute_with_mongodb_retry(
                collection.find_one, mongo_filter
            )
            
            if doc:
                return self._doc_to_entity(doc)
            return None
            
        except Exception as e:
            self.logger.error(f"Failed to find entity: {e}")
            raise RepositoryError(f"Find failed: {e}")
    
    async def exists(self, filters: Dict[str, Any]) -> bool:
        """
        Check if entity exists matching filters.
        
        Args:
            filters: Filters to apply
            
        Returns:
            bool: True if entity exists, False otherwise
        """
        try:
            count = await self.count(filters)
            return count > 0
        except Exception as e:
            self.logger.error(f"Failed to check entity existence: {e}")
            raise RepositoryError(f"Exists check failed: {e}")
    
    async def bulk_create(self, entities: List[T]) -> List[T]:
        """
        Create multiple entities in bulk.
        
        Args:
            entities: List of entities to create
            
        Returns:
            List[T]: List of created entities with IDs
        """
        if not entities:
            return []
        
        try:
            collection = await self._get_collection()
            docs = []
            now = datetime.utcnow()
            
            for entity in entities:
                doc = self._entity_to_doc(entity)
                if '_id' not in doc:
                    doc['_id'] = ObjectId()
                if 'created_at' not in doc:
                    doc['created_at'] = now
                if 'updated_at' not in doc:
                    doc['updated_at'] = now
                docs.append(doc)
            
            result = await db_manager.execute_with_mongodb_retry(
                collection.insert_many, docs
            )
            
            # Retrieve created documents
            created_docs = await db_manager.execute_with_mongodb_retry(
                collection.find({'_id': {'$in': result.inserted_ids}}).to_list,
                length=None
            )
            
            created_entities = [self._doc_to_entity(doc) for doc in created_docs]
            self.logger.info(f"Bulk created {len(created_entities)} entities")
            return created_entities
            
        except Exception as e:
            self.logger.error(f"Failed to bulk create entities: {e}")
            raise RepositoryError(f"Bulk create failed: {e}")
    
    async def bulk_update(self, updates: List[Dict[str, Any]]) -> int:
        """
        Update multiple entities in bulk.
        
        Args:
            updates: List of update operations, each containing 'filter' and 'update' keys
            
        Returns:
            int: Number of entities updated
        """
        if not updates:
            return 0
        
        try:
            collection = await self._get_collection()
            operations = []
            
            for update_op in updates:
                filter_dict = self._build_filter(update_op.get('filter', {}))
                update_dict = update_op.get('update', {})
                update_dict['updated_at'] = datetime.utcnow()
                
                operations.append({
                    'updateMany': {
                        'filter': filter_dict,
                        'update': {'$set': update_dict}
                    }
                })
            
            result = await db_manager.execute_with_mongodb_retry(
                collection.bulk_write, operations
            )
            
            updated_count = result.modified_count
            self.logger.info(f"Bulk updated {updated_count} entities")
            return updated_count
            
        except Exception as e:
            self.logger.error(f"Failed to bulk update entities: {e}")
            raise RepositoryError(f"Bulk update failed: {e}")
    
    async def create_index(self, keys: Dict[str, int], **kwargs) -> str:
        """
        Create index on collection.
        
        Args:
            keys: Index specification
            **kwargs: Additional index options
            
        Returns:
            str: Index name
        """
        try:
            collection = await self._get_collection()
            index_name = await db_manager.execute_with_mongodb_retry(
                collection.create_index, list(keys.items()), **kwargs
            )
            
            self.logger.info(f"Created index {index_name} on {self.collection_name}")
            return index_name
            
        except Exception as e:
            self.logger.error(f"Failed to create index: {e}")
            raise RepositoryError(f"Index creation failed: {e}")
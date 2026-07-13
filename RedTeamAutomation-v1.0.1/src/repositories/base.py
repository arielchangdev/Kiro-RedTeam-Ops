"""
Base repository interface for data access layer.
Defines common CRUD operations for all repositories.
"""
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any, TypeVar, Generic

T = TypeVar('T')


class IBaseRepository(ABC, Generic[T]):
    """Generic base repository interface."""
    
    @abstractmethod
    async def create(self, entity: T) -> T:
        """
        Create new entity.
        
        Args:
            entity: Entity to create
            
        Returns:
            T: Created entity with ID
        """
        pass
    
    @abstractmethod
    async def get_by_id(self, entity_id: str) -> Optional[T]:
        """
        Get entity by ID.
        
        Args:
            entity_id: Entity identifier
            
        Returns:
            Optional[T]: Entity if found, None otherwise
        """
        pass
    
    @abstractmethod
    async def update(self, entity_id: str, updates: Dict[str, Any]) -> Optional[T]:
        """
        Update entity.
        
        Args:
            entity_id: Entity identifier
            updates: Fields to update
            
        Returns:
            Optional[T]: Updated entity if found, None otherwise
        """
        pass
    
    @abstractmethod
    async def delete(self, entity_id: str) -> bool:
        """
        Delete entity.
        
        Args:
            entity_id: Entity identifier
            
        Returns:
            bool: True if deleted, False if not found
        """
        pass
    
    @abstractmethod
    async def list(self, filters: Optional[Dict[str, Any]] = None, 
                   limit: Optional[int] = None, 
                   offset: Optional[int] = None) -> List[T]:
        """
        List entities with optional filtering and pagination.
        
        Args:
            filters: Optional filters to apply
            limit: Maximum number of results
            offset: Number of results to skip
            
        Returns:
            List[T]: List of entities
        """
        pass
    
    @abstractmethod
    async def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """
        Count entities matching filters.
        
        Args:
            filters: Optional filters to apply
            
        Returns:
            int: Number of matching entities
        """
        pass
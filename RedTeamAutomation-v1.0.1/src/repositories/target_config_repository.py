"""
Repository for TargetConfig entities.
Handles CRUD operations for target configurations.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime

from .mongodb_base import MongoDBRepository
from ..core.interfaces.data_models import TargetConfig, AuthorizationLevel


class TargetConfigRepository(MongoDBRepository[TargetConfig]):
    """Repository for target configuration management."""
    
    def __init__(self):
        super().__init__("target_configs", TargetConfig)
    
    async def find_by_domain(self, domain: str) -> Optional[TargetConfig]:
        """
        Find target configuration by domain.
        
        Args:
            domain: Domain name to search for
            
        Returns:
            Optional[TargetConfig]: Target config if found
        """
        return await self.find_one({"domain": domain})
    
    async def find_by_authorization_level(self, level: AuthorizationLevel) -> List[TargetConfig]:
        """
        Find target configurations by authorization level.
        
        Args:
            level: Authorization level to filter by
            
        Returns:
            List[TargetConfig]: List of matching target configs
        """
        return await self.list({"authorization_level": level.value})
    
    async def find_by_authorized_by(self, authorized_by: str) -> List[TargetConfig]:
        """
        Find target configurations by authorizer.
        
        Args:
            authorized_by: Name of the person who authorized
            
        Returns:
            List[TargetConfig]: List of matching target configs
        """
        return await self.list({"authorized_by": authorized_by})
    
    async def find_active_configs(self) -> List[TargetConfig]:
        """
        Find all active target configurations (created in last 30 days).
        
        Returns:
            List[TargetConfig]: List of active target configs
        """
        thirty_days_ago = datetime.utcnow().replace(day=datetime.utcnow().day - 30)
        return await self.list({
            "created_at": {"$gte": thirty_days_ago}
        })
    
    async def search_by_ip_range(self, ip_address: str) -> List[TargetConfig]:
        """
        Find target configurations that include a specific IP address.
        
        Args:
            ip_address: IP address to search for
            
        Returns:
            List[TargetConfig]: List of matching target configs
        """
        # This is a simplified search - in production, you'd want more sophisticated IP range matching
        return await self.list({
            "$or": [
                {"ip_ranges": {"$regex": ip_address}},
                {"ip_ranges": ip_address}
            ]
        })
    
    async def validate_authorization(self, config_id: str) -> bool:
        """
        Validate that a target configuration has proper authorization.
        
        Args:
            config_id: Target configuration ID
            
        Returns:
            bool: True if authorization is valid
        """
        config = await self.get_by_id(config_id)
        if not config:
            return False
        
        return config.validate_authorization()
    
    async def get_authorization_summary(self, config_id: str) -> Optional[Dict[str, Any]]:
        """
        Get authorization summary for audit purposes.
        
        Args:
            config_id: Target configuration ID
            
        Returns:
            Optional[Dict[str, Any]]: Authorization summary if config exists
        """
        config = await self.get_by_id(config_id)
        if not config:
            return None
        
        return config.get_authorization_summary()
    
    async def update_contact_info(self, config_id: str, 
                                  contact_email: Optional[str] = None,
                                  contact_phone: Optional[str] = None,
                                  emergency_contact: Optional[str] = None) -> Optional[TargetConfig]:
        """
        Update contact information for a target configuration.
        
        Args:
            config_id: Target configuration ID
            contact_email: New contact email
            contact_phone: New contact phone
            emergency_contact: New emergency contact
            
        Returns:
            Optional[TargetConfig]: Updated config if successful
        """
        updates = {}
        if contact_email is not None:
            updates["contact_email"] = contact_email
        if contact_phone is not None:
            updates["contact_phone"] = contact_phone
        if emergency_contact is not None:
            updates["emergency_contact"] = emergency_contact
        
        if not updates:
            return await self.get_by_id(config_id)
        
        return await self.update(config_id, updates)
    
    async def add_ip_range(self, config_id: str, ip_range: str) -> Optional[TargetConfig]:
        """
        Add IP range to target configuration.
        
        Args:
            config_id: Target configuration ID
            ip_range: IP range to add
            
        Returns:
            Optional[TargetConfig]: Updated config if successful
        """
        config = await self.get_by_id(config_id)
        if not config:
            return None
        
        if ip_range not in config.ip_ranges:
            updated_ranges = config.ip_ranges + [ip_range]
            return await self.update(config_id, {"ip_ranges": updated_ranges})
        
        return config
    
    async def remove_ip_range(self, config_id: str, ip_range: str) -> Optional[TargetConfig]:
        """
        Remove IP range from target configuration.
        
        Args:
            config_id: Target configuration ID
            ip_range: IP range to remove
            
        Returns:
            Optional[TargetConfig]: Updated config if successful
        """
        config = await self.get_by_id(config_id)
        if not config:
            return None
        
        if ip_range in config.ip_ranges:
            updated_ranges = [r for r in config.ip_ranges if r != ip_range]
            return await self.update(config_id, {"ip_ranges": updated_ranges})
        
        return config
    
    async def setup_indexes(self):
        """Set up database indexes for optimal performance."""
        # Index on domain for fast lookups
        await self.create_index({"domain": 1}, unique=True)
        
        # Index on authorization level
        await self.create_index({"authorization_level": 1})
        
        # Index on authorized_by for audit queries
        await self.create_index({"authorized_by": 1})
        
        # Index on created_at for time-based queries
        await self.create_index({"created_at": -1})
        
        # Compound index for active config queries
        await self.create_index({
            "created_at": -1,
            "authorization_level": 1
        })
        
        self.logger.info("Target configuration indexes created successfully")
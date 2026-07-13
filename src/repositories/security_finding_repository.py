"""
Repository for SecurityFinding entities.
Handles CRUD operations for security findings.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta

from .mongodb_base import MongoDBRepository
from ..core.interfaces.data_models import SecurityFinding, Severity, FindingType


class SecurityFindingRepository(MongoDBRepository[SecurityFinding]):
    """Repository for security finding management."""
    
    def __init__(self):
        super().__init__("security_findings", SecurityFinding)
    
    async def find_by_severity(self, severity: Severity) -> List[SecurityFinding]:
        """
        Find security findings by severity.
        
        Args:
            severity: Severity level to filter by
            
        Returns:
            List[SecurityFinding]: List of matching findings
        """
        return await self.list({"severity": severity.value}, sort_by="discovered_at", sort_order=-1)
    
    async def find_by_type(self, finding_type: FindingType) -> List[SecurityFinding]:
        """
        Find security findings by type.
        
        Args:
            finding_type: Finding type to filter by
            
        Returns:
            List[SecurityFinding]: List of matching findings
        """
        return await self.list({"finding_type": finding_type.value}, sort_by="discovered_at", sort_order=-1)
    
    async def find_by_asset(self, asset: str) -> List[SecurityFinding]:
        """
        Find security findings affecting a specific asset.
        
        Args:
            asset: Asset identifier to search for
            
        Returns:
            List[SecurityFinding]: List of findings affecting the asset
        """
        return await self.list({"affected_assets": asset}, sort_by="severity")
    
    async def find_by_module_source(self, module_source: str) -> List[SecurityFinding]:
        """
        Find security findings by source module.
        
        Args:
            module_source: Source module name
            
        Returns:
            List[SecurityFinding]: List of findings from the module
        """
        return await self.list({"module_source": module_source}, sort_by="discovered_at", sort_order=-1)
    
    async def find_recent_findings(self, hours: int = 24) -> List[SecurityFinding]:
        """
        Find security findings discovered in the last N hours.
        
        Args:
            hours: Number of hours to look back
            
        Returns:
            List[SecurityFinding]: List of recent findings
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        return await self.list({
            "discovered_at": {"$gte": cutoff_time}
        }, sort_by="discovered_at", sort_order=-1)
    
    async def find_critical_findings(self) -> List[SecurityFinding]:
        """
        Find all critical security findings.
        
        Returns:
            List[SecurityFinding]: List of critical findings
        """
        return await self.find_by_severity(Severity.CRITICAL)
    
    async def find_by_cvss_range(self, min_score: float, max_score: float) -> List[SecurityFinding]:
        """
        Find security findings by CVSS score range.
        
        Args:
            min_score: Minimum CVSS score
            max_score: Maximum CVSS score
            
        Returns:
            List[SecurityFinding]: List of matching findings
        """
        return await self.list({
            "cvss_score": {
                "$gte": min_score,
                "$lte": max_score
            }
        }, sort_by="cvss_score", sort_order=-1)
    
    async def search_findings(self, search_term: str) -> List[SecurityFinding]:
        """
        Search findings by title or description.
        
        Args:
            search_term: Term to search for
            
        Returns:
            List[SecurityFinding]: List of matching findings
        """
        return await self.list({
            "$or": [
                {"title": {"$regex": search_term, "$options": "i"}},
                {"description": {"$regex": search_term, "$options": "i"}}
            ]
        }, sort_by="discovered_at", sort_order=-1)
    
    async def get_findings_statistics(self, days: int = 30) -> Dict[str, Any]:
        """
        Get findings statistics for the last N days.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dict[str, Any]: Findings statistics
        """
        try:
            collection = await self._get_collection()
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Aggregation pipeline for statistics
            pipeline = [
                {
                    "$match": {
                        "discovered_at": {"$gte": cutoff_date}
                    }
                },
                {
                    "$group": {
                        "_id": None,
                        "total_findings": {"$sum": 1},
                        "critical_count": {
                            "$sum": {
                                "$cond": [{"$eq": ["$severity", "critical"]}, 1, 0]
                            }
                        },
                        "high_count": {
                            "$sum": {
                                "$cond": [{"$eq": ["$severity", "high"]}, 1, 0]
                            }
                        },
                        "medium_count": {
                            "$sum": {
                                "$cond": [{"$eq": ["$severity", "medium"]}, 1, 0]
                            }
                        },
                        "low_count": {
                            "$sum": {
                                "$cond": [{"$eq": ["$severity", "low"]}, 1, 0]
                            }
                        },
                        "info_count": {
                            "$sum": {
                                "$cond": [{"$eq": ["$severity", "info"]}, 1, 0]
                            }
                        },
                        "avg_cvss_score": {"$avg": "$cvss_score"},
                        "max_cvss_score": {"$max": "$cvss_score"},
                        "unique_assets": {"$addToSet": "$affected_assets"},
                        "unique_modules": {"$addToSet": "$module_source"}
                    }
                },
                {
                    "$project": {
                        "_id": 0,
                        "total_findings": 1,
                        "critical_count": 1,
                        "high_count": 1,
                        "medium_count": 1,
                        "low_count": 1,
                        "info_count": 1,
                        "avg_cvss_score": 1,
                        "max_cvss_score": 1,
                        "unique_assets_count": {"$size": "$unique_assets"},
                        "unique_modules_count": {"$size": "$unique_modules"}
                    }
                }
            ]
            
            result = await collection.aggregate(pipeline).to_list(length=1)
            
            if result:
                return result[0]
            else:
                return {
                    "total_findings": 0,
                    "critical_count": 0,
                    "high_count": 0,
                    "medium_count": 0,
                    "low_count": 0,
                    "info_count": 0,
                    "avg_cvss_score": 0.0,
                    "max_cvss_score": 0.0,
                    "unique_assets_count": 0,
                    "unique_modules_count": 0
                }
                
        except Exception as e:
            self.logger.error(f"Failed to get findings statistics: {e}")
            raise RepositoryError(f"Statistics query failed: {e}")
    
    async def get_top_affected_assets(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get assets with the most security findings.
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List[Dict[str, Any]]: Top affected assets with counts
        """
        try:
            collection = await self._get_collection()
            
            pipeline = [
                {"$unwind": "$affected_assets"},
                {
                    "$group": {
                        "_id": "$affected_assets",
                        "finding_count": {"$sum": 1},
                        "critical_count": {
                            "$sum": {
                                "$cond": [{"$eq": ["$severity", "critical"]}, 1, 0]
                            }
                        },
                        "high_count": {
                            "$sum": {
                                "$cond": [{"$eq": ["$severity", "high"]}, 1, 0]
                            }
                        },
                        "avg_cvss_score": {"$avg": "$cvss_score"},
                        "latest_finding": {"$max": "$discovered_at"}
                    }
                },
                {"$sort": {"finding_count": -1}},
                {"$limit": limit}
            ]
            
            result = await collection.aggregate(pipeline).to_list(length=None)
            
            return [
                {
                    "asset": item["_id"],
                    "finding_count": item["finding_count"],
                    "critical_count": item["critical_count"],
                    "high_count": item["high_count"],
                    "avg_cvss_score": round(item["avg_cvss_score"] or 0.0, 2),
                    "latest_finding": item["latest_finding"]
                }
                for item in result
            ]
            
        except Exception as e:
            self.logger.error(f"Failed to get top affected assets: {e}")
            raise RepositoryError(f"Top assets query failed: {e}")
    
    async def get_findings_by_type_stats(self) -> Dict[str, int]:
        """
        Get findings count by type.
        
        Returns:
            Dict[str, int]: Findings count by type
        """
        try:
            collection = await self._get_collection()
            
            pipeline = [
                {
                    "$group": {
                        "_id": "$finding_type",
                        "count": {"$sum": 1}
                    }
                }
            ]
            
            result = await collection.aggregate(pipeline).to_list(length=None)
            
            # Initialize with all finding types
            stats = {finding_type.value: 0 for finding_type in FindingType}
            
            # Update with actual counts
            for item in result:
                finding_type = item['_id']
                count = item['count']
                if finding_type in stats:
                    stats[finding_type] = count
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get findings by type stats: {e}")
            raise RepositoryError(f"Findings type statistics query failed: {e}")
    
    async def update_remediation(self, finding_id: str, remediation: str) -> Optional[SecurityFinding]:
        """
        Update remediation information for a finding.
        
        Args:
            finding_id: Finding ID
            remediation: New remediation text
            
        Returns:
            Optional[SecurityFinding]: Updated finding
        """
        return await self.update(finding_id, {"remediation": remediation})
    
    async def add_reference(self, finding_id: str, reference: str) -> Optional[SecurityFinding]:
        """
        Add a reference to a finding.
        
        Args:
            finding_id: Finding ID
            reference: Reference to add
            
        Returns:
            Optional[SecurityFinding]: Updated finding
        """
        finding = await self.get_by_id(finding_id)
        if not finding:
            return None
        
        if reference not in finding.references:
            updated_references = finding.references + [reference]
            return await self.update(finding_id, {"references": updated_references})
        
        return finding
    
    async def mark_as_false_positive(self, finding_id: str) -> Optional[SecurityFinding]:
        """
        Mark a finding as false positive by updating its severity to INFO.
        
        Args:
            finding_id: Finding ID
            
        Returns:
            Optional[SecurityFinding]: Updated finding
        """
        updates = {
            "severity": Severity.INFO.value,
            "title": f"[FALSE POSITIVE] {await self.get_by_id(finding_id).title if await self.get_by_id(finding_id) else 'Unknown'}"
        }
        return await self.update(finding_id, updates)
    
    async def setup_indexes(self):
        """Set up database indexes for optimal performance."""
        # Index on severity for filtering
        await self.create_index({"severity": 1})
        
        # Index on finding_type
        await self.create_index({"finding_type": 1})
        
        # Index on affected_assets for asset-based queries
        await self.create_index({"affected_assets": 1})
        
        # Index on module_source
        await self.create_index({"module_source": 1})
        
        # Index on discovered_at for time-based queries
        await self.create_index({"discovered_at": -1})
        
        # Index on CVSS score for score-based queries
        await self.create_index({"cvss_score": -1})
        
        # Text index for search functionality
        await self.create_index({
            "title": "text",
            "description": "text"
        })
        
        # Compound indexes for common query patterns
        await self.create_index({
            "severity": 1,
            "discovered_at": -1
        })
        
        await self.create_index({
            "finding_type": 1,
            "severity": 1
        })
        
        self.logger.info("Security finding indexes created successfully")
"""
Repository for ExerciseResult entities.
Handles CRUD operations for exercise results and findings.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta

from .mongodb_base import MongoDBRepository
from ..core.interfaces.data_models import ExerciseResult, ExerciseStatus, Severity


class ExerciseResultRepository(MongoDBRepository[ExerciseResult]):
    """Repository for exercise result management."""
    
    def __init__(self):
        super().__init__("exercise_results", ExerciseResult)
    
    async def find_by_status(self, status: ExerciseStatus) -> List[ExerciseResult]:
        """
        Find exercise results by status.
        
        Args:
            status: Exercise status to filter by
            
        Returns:
            List[ExerciseResult]: List of matching exercise results
        """
        return await self.list({"status": status.value})
    
    async def find_by_target_domain(self, domain: str) -> List[ExerciseResult]:
        """
        Find exercise results by target domain.
        
        Args:
            domain: Target domain to search for
            
        Returns:
            List[ExerciseResult]: List of matching exercise results
        """
        return await self.list({"target_config.domain": domain})
    
    async def find_recent_exercises(self, days: int = 30) -> List[ExerciseResult]:
        """
        Find exercise results from the last N days.
        
        Args:
            days: Number of days to look back
            
        Returns:
            List[ExerciseResult]: List of recent exercise results
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        return await self.list({
            "start_time": {"$gte": cutoff_date}
        }, sort_by="start_time", sort_order=-1)
    
    async def find_by_risk_score_range(self, min_score: float, max_score: float) -> List[ExerciseResult]:
        """
        Find exercise results by risk score range.
        
        Args:
            min_score: Minimum risk score
            max_score: Maximum risk score
            
        Returns:
            List[ExerciseResult]: List of matching exercise results
        """
        return await self.list({
            "risk_score": {
                "$gte": min_score,
                "$lte": max_score
            }
        }, sort_by="risk_score", sort_order=-1)
    
    async def find_high_risk_exercises(self, risk_threshold: float = 7.0) -> List[ExerciseResult]:
        """
        Find high-risk exercise results.
        
        Args:
            risk_threshold: Minimum risk score to consider high-risk
            
        Returns:
            List[ExerciseResult]: List of high-risk exercise results
        """
        return await self.find_by_risk_score_range(risk_threshold, 10.0)
    
    async def find_by_findings_severity(self, severity: Severity) -> List[ExerciseResult]:
        """
        Find exercise results that contain findings of specific severity.
        
        Args:
            severity: Severity level to search for
            
        Returns:
            List[ExerciseResult]: List of matching exercise results
        """
        return await self.list({
            "findings.severity": severity.value
        })
    
    async def find_critical_findings_exercises(self) -> List[ExerciseResult]:
        """
        Find exercise results with critical findings.
        
        Returns:
            List[ExerciseResult]: List of exercises with critical findings
        """
        return await self.find_by_findings_severity(Severity.CRITICAL)
    
    async def get_exercise_statistics(self, days: int = 30) -> Dict[str, Any]:
        """
        Get exercise statistics for the last N days.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dict[str, Any]: Exercise statistics
        """
        try:
            collection = await self._get_collection()
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Aggregation pipeline for statistics
            pipeline = [
                {
                    "$match": {
                        "start_time": {"$gte": cutoff_date}
                    }
                },
                {
                    "$group": {
                        "_id": None,
                        "total_exercises": {"$sum": 1},
                        "completed_exercises": {
                            "$sum": {
                                "$cond": [{"$eq": ["$status", "completed"]}, 1, 0]
                            }
                        },
                        "failed_exercises": {
                            "$sum": {
                                "$cond": [{"$eq": ["$status", "failed"]}, 1, 0]
                            }
                        },
                        "avg_risk_score": {"$avg": "$risk_score"},
                        "max_risk_score": {"$max": "$risk_score"},
                        "avg_duration": {"$avg": "$duration_seconds"},
                        "total_findings": {"$sum": {"$size": "$findings"}},
                        "avg_success_rate": {"$avg": "$success_rate"}
                    }
                }
            ]
            
            result = await collection.aggregate(pipeline).to_list(length=1)
            
            if result:
                stats = result[0]
                stats.pop('_id', None)  # Remove the _id field
                
                # Calculate completion rate
                total = stats.get('total_exercises', 0)
                completed = stats.get('completed_exercises', 0)
                stats['completion_rate'] = (completed / total) if total > 0 else 0.0
                
                return stats
            else:
                return {
                    "total_exercises": 0,
                    "completed_exercises": 0,
                    "failed_exercises": 0,
                    "completion_rate": 0.0,
                    "avg_risk_score": 0.0,
                    "max_risk_score": 0.0,
                    "avg_duration": 0.0,
                    "total_findings": 0,
                    "avg_success_rate": 0.0
                }
                
        except Exception as e:
            self.logger.error(f"Failed to get exercise statistics: {e}")
            raise RepositoryError(f"Statistics query failed: {e}")
    
    async def get_findings_by_severity_stats(self, days: int = 30) -> Dict[str, int]:
        """
        Get findings count by severity for the last N days.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dict[str, int]: Findings count by severity
        """
        try:
            collection = await self._get_collection()
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            pipeline = [
                {
                    "$match": {
                        "start_time": {"$gte": cutoff_date}
                    }
                },
                {"$unwind": "$findings"},
                {
                    "$group": {
                        "_id": "$findings.severity",
                        "count": {"$sum": 1}
                    }
                }
            ]
            
            result = await collection.aggregate(pipeline).to_list(length=None)
            
            # Initialize with all severity levels
            stats = {severity.value: 0 for severity in Severity}
            
            # Update with actual counts
            for item in result:
                severity = item['_id']
                count = item['count']
                if severity in stats:
                    stats[severity] = count
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get findings by severity stats: {e}")
            raise RepositoryError(f"Findings statistics query failed: {e}")
    
    async def update_exercise_status(self, exercise_id: str, status: ExerciseStatus, 
                                     end_time: Optional[datetime] = None) -> Optional[ExerciseResult]:
        """
        Update exercise status and optionally set end time.
        
        Args:
            exercise_id: Exercise ID
            status: New status
            end_time: End time (defaults to current time if status is completed/failed)
            
        Returns:
            Optional[ExerciseResult]: Updated exercise result
        """
        updates = {"status": status.value}
        
        if status in [ExerciseStatus.COMPLETED, ExerciseStatus.FAILED, ExerciseStatus.CANCELLED]:
            if end_time is None:
                end_time = datetime.utcnow()
            updates["end_time"] = end_time
            
            # Calculate duration if start_time exists
            exercise = await self.get_by_id(exercise_id)
            if exercise and exercise.start_time:
                duration = (end_time - exercise.start_time).total_seconds()
                updates["duration_seconds"] = duration
        
        return await self.update(exercise_id, updates)
    
    async def add_finding(self, exercise_id: str, finding_data: Dict[str, Any]) -> Optional[ExerciseResult]:
        """
        Add a finding to an exercise result.
        
        Args:
            exercise_id: Exercise ID
            finding_data: Finding data to add
            
        Returns:
            Optional[ExerciseResult]: Updated exercise result
        """
        exercise = await self.get_by_id(exercise_id)
        if not exercise:
            return None
        
        # Add the finding to the findings list
        updated_findings = exercise.findings + [finding_data]
        
        # Recalculate risk score
        updates = {
            "findings": [f.model_dump() for f in updated_findings],
        }
        
        # Update the exercise
        updated_exercise = await self.update(exercise_id, updates)
        
        # Recalculate risk score after update
        if updated_exercise:
            new_risk_score = updated_exercise.calculate_risk_score()
            await self.update(exercise_id, {"risk_score": new_risk_score})
            updated_exercise.risk_score = new_risk_score
        
        return updated_exercise
    
    async def get_top_targets_by_risk(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get top targets by average risk score.
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List[Dict[str, Any]]: Top targets with risk statistics
        """
        try:
            collection = await self._get_collection()
            
            pipeline = [
                {
                    "$group": {
                        "_id": "$target_config.domain",
                        "avg_risk_score": {"$avg": "$risk_score"},
                        "max_risk_score": {"$max": "$risk_score"},
                        "exercise_count": {"$sum": 1},
                        "total_findings": {"$sum": {"$size": "$findings"}},
                        "last_exercise": {"$max": "$start_time"}
                    }
                },
                {"$sort": {"avg_risk_score": -1}},
                {"$limit": limit}
            ]
            
            result = await collection.aggregate(pipeline).to_list(length=None)
            
            return [
                {
                    "domain": item["_id"],
                    "avg_risk_score": round(item["avg_risk_score"], 2),
                    "max_risk_score": round(item["max_risk_score"], 2),
                    "exercise_count": item["exercise_count"],
                    "total_findings": item["total_findings"],
                    "last_exercise": item["last_exercise"]
                }
                for item in result
            ]
            
        except Exception as e:
            self.logger.error(f"Failed to get top targets by risk: {e}")
            raise RepositoryError(f"Top targets query failed: {e}")
    
    async def setup_indexes(self):
        """Set up database indexes for optimal performance."""
        # Index on exercise_id for fast lookups
        await self.create_index({"exercise_id": 1}, unique=True)
        
        # Index on status for filtering
        await self.create_index({"status": 1})
        
        # Index on target domain
        await self.create_index({"target_config.domain": 1})
        
        # Index on start_time for time-based queries
        await self.create_index({"start_time": -1})
        
        # Index on risk_score for risk-based queries
        await self.create_index({"risk_score": -1})
        
        # Index on findings severity for finding queries
        await self.create_index({"findings.severity": 1})
        
        # Compound indexes for common query patterns
        await self.create_index({
            "status": 1,
            "start_time": -1
        })
        
        await self.create_index({
            "target_config.domain": 1,
            "start_time": -1
        })
        
        self.logger.info("Exercise result indexes created successfully")
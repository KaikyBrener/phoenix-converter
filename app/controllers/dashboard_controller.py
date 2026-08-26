"""Controller for dashboard operations"""

from typing import List, Dict
from datetime import datetime, timedelta

from app.repositories.conversion_repository import ConversionRepository
from app.database.database_manager import DatabaseManager
from app.utils.constants import ConversionState
from app.services.logging_service import LoggingService


class DashboardController:
    """Controller for dashboard operations"""
    
    def __init__(self):
        """Initialize dashboard controller"""
        self._db_manager = DatabaseManager()
        self._conversion_repo = ConversionRepository(self._db_manager.get_connection())
        self._logger = LoggingService.get_logger()
    
    def get_statistics(self) -> Dict:
        """Get dashboard statistics"""
        try:
            all_conversions = self._conversion_repo.get_all(limit=10000)
            
            total = len(all_conversions)
            completed = sum(1 for c in all_conversions if c.state == ConversionState.COMPLETED.value)
            failed = sum(1 for c in all_conversions if c.state == ConversionState.FAILED.value)
            
            total_input_size = sum(c.file_size_input or 0 for c in all_conversions)
            total_output_size = sum(c.file_size_output or 0 for c in all_conversions)
            
            success_rate = (completed / total * 100) if total > 0 else 0
            
            return {
                'total_conversions': total,
                'completed': completed,
                'failed': failed,
                'success_rate': success_rate,
                'total_input_size': total_input_size,
                'total_output_size': total_output_size,
            }
        except Exception as e:
            self._logger.error(f"Error getting statistics: {e}")
            return {}
    
    def get_recent_conversions(self, limit: int = 20) -> List[Dict]:
        """Get recent conversions"""
        try:
            conversions = self._conversion_repo.get_all(limit=limit)
            return [c.to_dict() for c in conversions]
        except Exception as e:
            self._logger.error(f"Error getting recent conversions: {e}")
            return []
    
    def get_conversion_history(self, days: int = 30, limit: int = 100) -> List[Dict]:
        """Get conversion history for given period"""
        try:
            conversions = self._conversion_repo.get_all(limit=limit)
            
            cutoff_date = datetime.now() - timedelta(days=days)
            filtered = [
                c for c in conversions
                if c.created_at and c.created_at.replace(tzinfo=None) >= cutoff_date
            ]
            
            return [c.to_dict() for c in filtered]
        except Exception as e:
            self._logger.error(f"Error getting conversion history: {e}")
            return []
    
    def get_failure_report(self) -> List[Dict]:
        """Get failed conversions report"""
        try:
            failed = self._conversion_repo.get_by_state(ConversionState.FAILED.value)
            return [c.to_dict() for c in failed]
        except Exception as e:
            self._logger.error(f"Error getting failure report: {e}")
            return []

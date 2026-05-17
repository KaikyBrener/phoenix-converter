"""Controller for queue operations"""

from typing import List, Dict

from app.services.queue_service import QueueService
from app.services.logging_service import LoggingService


class QueueController:
    """Controller for queue operations"""
    
    def __init__(self):
        """Initialize queue controller"""
        self._queue_service = QueueService()
        self._logger = LoggingService.get_logger()
    
    def get_queue_status(self) -> Dict:
        """Get current queue status"""
        return self._queue_service.get_queue_status()
    
    def get_all_items(self) -> List[Dict]:
        """Get all queue items"""
        try:
            items = self._queue_service.get_all_items()
            return [item.to_dict() for item in items]
        except Exception as e:
            self._logger.error(f"Error getting queue items: {e}")
            return []
    
    def clear_completed(self) -> int:
        """Clear completed items from queue"""
        try:
            count = self._queue_service.clear_completed()
            self._logger.info(f"Cleared {count} completed items")
            return count
        except Exception as e:
            self._logger.error(f"Error clearing queue: {e}")
            return 0

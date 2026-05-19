"""Controller for queue operations"""

from typing import List, Dict

from app.services.state_manager import ConversionStateManager
from app.services.logging_service import LoggingService


class QueueController:
    """Controller for queue operations"""
    
    def __init__(self):
        """Initialize queue controller"""
        self._state_manager = ConversionStateManager()
        self._logger = LoggingService.get_logger()
        self._logger = LoggingService.get_logger()
    
    def get_queue_status(self) -> Dict:
        """Get current queue status"""
        # Note: broadcast_state emits a signal, but we can also manually calculate it or rely on signals.
        # StateManager doesn't have a direct return get_queue_status method now, so I will trigger a broadcast.
        self._state_manager.broadcast_state()
        return {} # UI should consume the state_changed signal instead
    
    def get_all_items(self) -> List[Dict]:
        """Get all queue items"""
        try:
            items = self._state_manager.get_all_items()
            return [item.to_dict() for item in items]
        except Exception as e:
            self._logger.error(f"Error getting queue items: {e}")
            return []
    
    def clear_completed(self) -> int:
        """Clear completed items from queue"""
        try:
            count = self._state_manager.clear_completed()
            self._logger.info(f"Cleared {count} completed items")
            return count
        except Exception as e:
            self._logger.error(f"Error clearing queue: {e}")
            return 0

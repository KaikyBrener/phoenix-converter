"""Centralized Notification Service"""

from typing import Optional
from PySide6.QtWidgets import QSystemTrayIcon, QApplication, QMainWindow
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor
from PySide6.QtCore import QObject, Qt, QTimer

from app.ui.components.toast_notification import ToastNotification
from app.services.state_manager import ConversionStateManager
from app.services.logging_service import LoggingService


class NotificationService(QObject):
    """Service to handle all application notifications centrally"""
    
    _instance: Optional['NotificationService'] = None
    
    def __new__(cls) -> 'NotificationService':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
        
    def __init__(self):
        if self._initialized:
            return
            
        super().__init__()
        self._logger = LoggingService.get_logger()
        self._main_window: Optional[QMainWindow] = None
        self._tray_icon: Optional[QSystemTrayIcon] = None
        self._active_toasts = []
        
        self._initialized = True
        
    def initialize(self, main_window: QMainWindow):
        """Initialize with main window context"""
        self._main_window = main_window
        self._setup_tray_icon()
        self._connect_to_state_manager()
        
    def _setup_tray_icon(self):
        """Setup OS system tray notification"""
        app = QApplication.instance()
        
        # Create a dynamic fallback icon if no specific logo exists
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setBrush(QColor("#FF8A00"))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(4, 4, 24, 24)
        painter.end()
        
        self._tray_icon = QSystemTrayIcon(QIcon(pixmap), app)
        self._tray_icon.setToolTip("PHOENIX Converter")
        self._tray_icon.show()
        
    def _connect_to_state_manager(self):
        """Wire up state manager signals to notification handlers"""
        state_manager = ConversionStateManager()
        state_manager.job_completed.connect(self._on_job_completed)
        state_manager.job_failed.connect(self._on_job_failed)
        state_manager.job_canceled.connect(self._on_job_canceled)
        
    def _on_job_completed(self, task_id: str, output_path: str):
        filename = output_path.split('/')[-1] if '/' in output_path else output_path.split('\\')[-1]
        self.notify_success("Conversão Concluída", f"O arquivo {filename} foi processado com sucesso.")
        
    def _on_job_failed(self, task_id: str, error_message: str):
        self.notify_error("Falha na Conversão", error_message)
        
    def _on_job_canceled(self, task_id: str):
        self.notify_warning("Cancelado", f"A tarefa {task_id} foi cancelada pelo usuário.")
        
    def notify_success(self, title: str, message: str):
        """Show success notification"""
        self._logger.info(f"Notification [SUCCESS]: {title} - {message}")
        self._show_tray(title, message, QSystemTrayIcon.Information)
        self._show_toast(title, message, "success")
        # Play sound logic here (if desired)
        
    def notify_error(self, title: str, message: str):
        """Show error notification"""
        self._logger.error(f"Notification [ERROR]: {title} - {message}")
        self._show_tray(title, message, QSystemTrayIcon.Critical)
        self._show_toast(title, message, "error")
        
    def notify_warning(self, title: str, message: str):
        """Show warning notification"""
        self._logger.warning(f"Notification [WARNING]: {title} - {message}")
        self._show_tray(title, message, QSystemTrayIcon.Warning)
        self._show_toast(title, message, "warning")
        
    def _show_tray(self, title: str, message: str, icon_type):
        """Show OS-level notification only if app is inactive/minimized"""
        if self._tray_icon and self._tray_icon.isSystemTrayAvailable():
            if self._main_window and (self._main_window.isActiveWindow() and not self._main_window.isMinimized()):
                return # Do not show OS notification if app is focused (avoid double notification)
            self._tray_icon.showMessage(title, message, icon_type, 3000)
            
    def _show_toast(self, title: str, message: str, type_str: str):
        """Show non-blocking in-app toast"""
        if not self._main_window:
            return
            
        toast = ToastNotification(title, message, type_str, self._main_window)
        
        # Calculate positioning (bottom right stacked)
        padding = 20
        toast.adjustSize()
        x = max(padding, self._main_window.width() - toast.width() - padding)
        
        # Stack vertically if multiple toasts exist
        y_offset = self._main_window.height() - padding
        
        # Clean up dead toasts from list
        self._active_toasts = [t for t in self._active_toasts if t.isVisible()]
        
        for active_toast in self._active_toasts:
            y_offset -= (active_toast.height() + 10)
            
        y = y_offset - toast.height()
        
        # Prevent rendering off screen if too many toasts
        if y < 50:
            return 
            
        toast.move(x, y)
        self._active_toasts.append(toast)
        toast.show_animation()

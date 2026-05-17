"""Theme manager for PHOENIX Converter"""

from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont

from app.utils.constants import UIColors


class ThemeManager:
    """Manager for application themes"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize theme manager"""
        self._current_theme = "dark"
        self._qss_content = self._load_dark_theme()
    
    def _load_dark_theme(self) -> str:
        """Load dark theme QSS"""
        return f"""
            * {{
                background-color: {UIColors.BACKGROUND.value};
                color: {UIColors.TEXT_PRIMARY.value};
                border: none;
            }}
            
            QMainWindow {{
                background-color: {UIColors.BACKGROUND.value};
            }}
            
            QWidget {{
                background-color: {UIColors.BACKGROUND.value};
                color: {UIColors.TEXT_PRIMARY.value};
            }}
            
            QFrame {{
                background-color: {UIColors.SURFACE.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 8px;
            }}
            
            QLabel {{
                background-color: transparent;
                color: {UIColors.TEXT_PRIMARY.value};
            }}
            
            QPushButton {{
                background-color: {UIColors.PRIMARY.value};
                color: {UIColors.TEXT_PRIMARY.value};
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: bold;
                font-size: 12px;
            }}
            
            QPushButton:hover {{
                background-color: {UIColors.PRIMARY_DARK.value};
            }}
            
            QPushButton:pressed {{
                background-color: {UIColors.PRIMARY_DARK.value};
            }}
            
            QLineEdit, QTextEdit {{
                background-color: {UIColors.SURFACE_LIGHT.value};
                color: {UIColors.TEXT_PRIMARY.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 6px;
                padding: 8px;
                font-size: 12px;
            }}
            
            QLineEdit:focus, QTextEdit:focus {{
                border: 2px solid {UIColors.PRIMARY.value};
            }}
            
            QComboBox {{
                background-color: {UIColors.SURFACE_LIGHT.value};
                color: {UIColors.TEXT_PRIMARY.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 6px;
                padding: 6px;
                font-size: 12px;
            }}
            
            QComboBox::drop-down {{
                background-color: transparent;
                border: none;
            }}
            
            QListWidget {{
                background-color: {UIColors.SURFACE.value};
                color: {UIColors.TEXT_PRIMARY.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 6px;
            }}
            
            QListWidget::item:selected {{
                background-color: {UIColors.PRIMARY.value};
            }}
            
            QProgressBar {{
                background-color: {UIColors.SURFACE_LIGHT.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 6px;
                height: 24px;
            }}
            
            QProgressBar::chunk {{
                background-color: {UIColors.PRIMARY.value};
                border-radius: 4px;
            }}
            
            QScrollBar:vertical {{
                background-color: {UIColors.SURFACE.value};
                width: 12px;
                border-radius: 6px;
            }}
            
            QScrollBar::handle:vertical {{
                background-color: {UIColors.BORDER.value};
                border-radius: 6px;
                min-height: 20px;
            }}
            
            QScrollBar::handle:vertical:hover {{
                background-color: {UIColors.TEXT_SECONDARY.value};
            }}
            
            QTabBar::tab {{
                background-color: {UIColors.SURFACE.value};
                color: {UIColors.TEXT_SECONDARY.value};
                padding: 8px 16px;
                border: none;
            }}
            
            QTabBar::tab:selected {{
                background-color: {UIColors.PRIMARY.value};
                color: {UIColors.TEXT_PRIMARY.value};
                border-bottom: 3px solid {UIColors.PRIMARY.value};
            }}
            
            QToolTip {{
                background-color: {UIColors.SURFACE_LIGHT.value};
                color: {UIColors.TEXT_PRIMARY.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 4px;
                padding: 4px 8px;
            }}
        """
    
    def get_qss(self) -> str:
        """Get current theme QSS"""
        return self._qss_content
    
    def apply_theme(self, app: QApplication) -> None:
        """Apply theme to application"""
        app.setStyle('Fusion')
        app.setStyleSheet(self.get_qss())

"""Theme manager for PHOENIX Converter"""

from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont

class PremiumColors:
    BACKGROUND = "#0f1115"
    SURFACE = "#161A21"
    SURFACE_LIGHT = "#1A1F28"
    CARDS = "#1E232B"
    BORDER = "#2B313C"
    PRIMARY = "#FF8A00"
    PRIMARY_DARK = "#e07900"
    TEXT_PRIMARY = "#E6E7EA"
    TEXT_SECONDARY = "#A0A4AE"


class ThemeManager:
    """Manager for application themes"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize theme manager"""
        self._current_theme = "premium_dark"
        self._qss_content = self._load_premium_dark_theme()
    
    def _load_premium_dark_theme(self) -> str:
        """Load premium dark theme QSS"""
        return f"""
            * {{
                background-color: {PremiumColors.BACKGROUND};
                color: {PremiumColors.TEXT_PRIMARY};
                border: none;
                font-family: 'Segoe UI', Arial, sans-serif;
            }}
            
            QMainWindow {{
                background-color: {PremiumColors.BACKGROUND};
            }}
            
            QWidget {{
                background-color: transparent;
                color: {PremiumColors.TEXT_PRIMARY};
            }}
            
            /* Frames and Cards */
            QFrame {{
                background-color: {PremiumColors.CARDS};
                border: 1px solid {PremiumColors.BORDER};
                border-radius: 10px;
            }}
            
            QLabel {{
                background-color: transparent;
                color: {PremiumColors.TEXT_PRIMARY};
            }}
            
            /* Buttons */
            QPushButton {{
                background-color: {PremiumColors.SURFACE};
                color: {PremiumColors.TEXT_PRIMARY};
                border: 1px solid {PremiumColors.BORDER};
                border-radius: 8px;
                padding: 10px 18px;
                font-weight: bold;
                font-size: 13px;
            }}
            
            QPushButton:hover {{
                background-color: {PremiumColors.CARDS};
                border: 1px solid {PremiumColors.PRIMARY};
                color: {PremiumColors.PRIMARY};
            }}
            
            QPushButton:pressed {{
                background-color: {PremiumColors.PRIMARY_DARK};
                color: white;
            }}
            
            QPushButton#primary_button {{
                background-color: {PremiumColors.PRIMARY};
                color: #ffffff;
                border: none;
            }}
            
            QPushButton#primary_button:hover {{
                background-color: {PremiumColors.PRIMARY_DARK};
                border: none;
            }}
            
            /* Inputs */
            QLineEdit, QTextEdit {{
                background-color: {PremiumColors.SURFACE};
                color: {PremiumColors.TEXT_PRIMARY};
                border: 1px solid {PremiumColors.BORDER};
                border-radius: 8px;
                padding: 10px;
                font-size: 13px;
            }}
            
            QLineEdit:focus, QTextEdit:focus {{
                border: 1px solid {PremiumColors.PRIMARY};
                background-color: {PremiumColors.CARDS};
            }}
            
            /* ComboBox */
            QComboBox {{
                background-color: {PremiumColors.SURFACE};
                color: {PremiumColors.TEXT_PRIMARY};
                border: 1px solid {PremiumColors.BORDER};
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 13px;
            }}
            
            QComboBox:hover {{
                border: 1px solid {PremiumColors.PRIMARY};
            }}
            
            QComboBox::drop-down {{
                background-color: transparent;
                border: none;
            }}
            
            QComboBox QAbstractItemView {{
                background-color: {PremiumColors.CARDS};
                border: 1px solid {PremiumColors.BORDER};
                selection-background-color: {PremiumColors.PRIMARY};
                selection-color: white;
            }}
            
            /* Progress Bar */
            QProgressBar {{
                background-color: {PremiumColors.SURFACE};
                color: transparent;
                border: 1px solid {PremiumColors.BORDER};
                border-radius: 8px;
                height: 18px;
                text-align: center;
            }}
            
            QProgressBar::chunk {{
                background-color: {PremiumColors.PRIMARY};
                border-radius: 7px;
            }}
            
            /* ScrollBar */
            QScrollBar:vertical {{
                background-color: transparent;
                width: 10px;
                margin: 0px;
                border-radius: 5px;
            }}
            
            QScrollBar::handle:vertical {{
                background-color: {PremiumColors.BORDER};
                min-height: 30px;
                border-radius: 5px;
            }}
            
            QScrollBar::handle:vertical:hover {{
                background-color: {PremiumColors.TEXT_SECONDARY};
            }}
            
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            
            /* Tooltips */
            QToolTip {{
                background-color: {PremiumColors.CARDS};
                color: {PremiumColors.TEXT_PRIMARY};
                border: 1px solid {PremiumColors.PRIMARY};
                border-radius: 6px;
                padding: 6px;
                font-size: 12px;
            }}
        """
    
    def get_qss(self) -> str:
        """Get current theme QSS"""
        return self._qss_content
    
    def apply_theme(self, app: QApplication) -> None:
        """Apply theme to application"""
        app.setStyle('Fusion')
        app.setStyleSheet(self.get_qss())
        
        # Set a default global font
        default_font = QFont("Segoe UI", 10)
        app.setFont(default_font)

"""Custom button component"""

from PySide6.QtWidgets import QPushButton
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from app.utils.constants import UIColors


class CustomButton(QPushButton):
    """Custom styled button"""
    
    def __init__(self, text: str, parent=None, primary: bool = True):
        """Initialize custom button"""
        super().__init__(text, parent)
        self.setMinimumHeight(42)
        self.setMinimumWidth(100)
        self.setCursor(Qt.PointingHandCursor)
        
        font = QFont()
        font.setPointSize(10)
        font.setBold(True)
        self.setFont(font)
        
        if primary:
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: {UIColors.PRIMARY.value};
                    color: white;
                    border: none;
                    border-radius: 6px;
                    padding: 10px 20px;
                    font-weight: bold;
                    font-size: 11px;
                    outline: none;
                }}
                QPushButton:hover {{
                    background-color: {UIColors.PRIMARY_DARK.value};
                }}
                QPushButton:pressed {{
                    background-color: {UIColors.PRIMARY_DARK.value};
                    padding: 11px 19px;
                }}
                QPushButton:focus {{
                    outline: 2px solid {UIColors.PRIMARY.value};
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: {UIColors.SURFACE_LIGHT.value};
                    color: {UIColors.TEXT_PRIMARY.value};
                    border: 1px solid {UIColors.BORDER.value};
                    border-radius: 6px;
                    padding: 10px 20px;
                    font-weight: bold;
                    font-size: 11px;
                    outline: none;
                }}
                QPushButton:hover {{
                    background-color: {UIColors.SURFACE.value};
                    border: 1px solid {UIColors.PRIMARY.value};
                }}
                QPushButton:pressed {{
                    background-color: {UIColors.SURFACE.value};
                    padding: 11px 19px;
                }}
                QPushButton:focus {{
                    border: 1px solid {UIColors.PRIMARY.value};
                }}
            """)

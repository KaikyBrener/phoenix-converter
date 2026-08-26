"""Status badge component"""

from PySide6.QtWidgets import QLabel
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from app.utils.constants import UIColors, ConversionState


class StatusBadge(QLabel):
    """Status badge component"""
    
    STATUS_COLORS = {
        ConversionState.PENDING.value: (UIColors.TEXT_SECONDARY.value, UIColors.SURFACE_LIGHT.value),
        ConversionState.QUEUED.value: (UIColors.TEXT_PRIMARY.value, UIColors.SURFACE_LIGHT.value),
        ConversionState.PROCESSING.value: (UIColors.TEXT_PRIMARY.value, UIColors.PRIMARY.value),
        ConversionState.COMPLETED.value: (UIColors.TEXT_PRIMARY.value, UIColors.SUCCESS.value),
        ConversionState.FAILED.value: (UIColors.TEXT_PRIMARY.value, UIColors.ERROR.value),
        ConversionState.CANCELLED.value: (UIColors.TEXT_PRIMARY.value, UIColors.WARNING.value),
        ConversionState.PAUSED.value: (UIColors.TEXT_PRIMARY.value, UIColors.WARNING.value),
    }
    
    def __init__(self, status: str, parent=None):
        """Initialize status badge"""
        super().__init__(status.upper(), parent)
        self.setAlignment(Qt.AlignCenter)
        
        font = QFont()
        font.setPointSize(9)
        font.setBold(True)
        self.setFont(font)
        
        self.set_status(status)
    
    def set_status(self, status: str) -> None:
        """Set badge status"""
        text_color, bg_color = self.STATUS_COLORS.get(
            status,
            (UIColors.TEXT_PRIMARY.value, UIColors.SURFACE_LIGHT.value)
        )
        
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {bg_color};
                color: {text_color};
                border-radius: 4px;
                padding: 4px 8px;
                font-weight: bold;
            }}
        """)

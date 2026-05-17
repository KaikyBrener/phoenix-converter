"""Progress card component"""

from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel, QProgressBar, QHBoxLayout
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from app.utils.constants import UIColors
from app.utils.file_utils import format_file_size


class ProgressCard(QFrame):
    """Card showing conversion progress"""
    
    def __init__(self, title: str, parent=None):
        """Initialize progress card"""
        super().__init__(parent)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {UIColors.SURFACE.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 8px;
                padding: 12px;
            }}
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(8)
        
        # Title
        self.title_label = QLabel(title)
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(11)
        self.title_label.setFont(title_font)
        self.title_label.setStyleSheet(f"color: {UIColors.TEXT_PRIMARY.value};")
        layout.addWidget(self.title_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setStyleSheet(f"""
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
        """)
        layout.addWidget(self.progress_bar)
        
        # Info layout
        info_layout = QHBoxLayout()
        
        self.status_label = QLabel("Aguardando...")
        self.status_label.setStyleSheet(f"color: {UIColors.TEXT_SECONDARY.value};")
        info_layout.addWidget(self.status_label)
        
        info_layout.addStretch()
        
        self.time_label = QLabel("--:--")
        self.time_label.setStyleSheet(f"color: {UIColors.TEXT_SECONDARY.value};")
        info_layout.addWidget(self.time_label)
        
        layout.addLayout(info_layout)
        self.setLayout(layout)
    
    def set_progress(self, value: int) -> None:
        """Set progress value"""
        self.progress_bar.setValue(value)
    
    def set_status(self, text: str) -> None:
        """Set status text"""
        self.status_label.setText(text)
    
    def set_time(self, seconds: int) -> None:
        """Set time remaining"""
        minutes, secs = divmod(seconds, 60)
        self.time_label.setText(f"{minutes:02d}:{secs:02d}")

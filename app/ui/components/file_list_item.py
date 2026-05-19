"""Component for displaying a selected input file"""

from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCursor

from app.ui.themes.theme_manager import PremiumColors


class FileListItem(QWidget):
    """Widget representing a selected file in the input list"""
    
    remove_requested = Signal(str)  # Emits file path to remove
    
    def __init__(self, file_path: str, file_size_mb: float = 0.0, duration_str: str = "--:--:--", parent=None):
        super().__init__(parent)
        self.file_path = file_path
        
        # Extract filename
        self.filename = file_path.split('/')[-1] if '/' in file_path else file_path.split('\\')[-1]
        
        self.setFixedHeight(35)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)
        layout.setSpacing(15)
        
        # Icon
        icon_label = QLabel("📄")
        icon_label.setStyleSheet("font-size: 14px; background: transparent;")
        icon_label.setFixedWidth(20)
        
        # Name
        name_label = QLabel(self.filename)
        name_label.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-size: 11px;")
        
        # Size
        size_str = f"{file_size_mb:.2f} MB"
        if file_size_mb > 1024:
            size_str = f"{(file_size_mb/1024):.2f} GB"
            
        size_label = QLabel(size_str)
        size_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 11px;")
        size_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        size_label.setFixedWidth(60)
        
        # Duration
        duration_label = QLabel(duration_str)
        duration_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 11px;")
        duration_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        duration_label.setFixedWidth(60)
        
        # Remove button
        self.btn_remove = QPushButton("❌")
        self.btn_remove.setFixedSize(20, 20)
        self.btn_remove.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_remove.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: #ff4d4f;
                font-size: 10px;
            }}
            QPushButton:hover {{
                font-size: 12px;
            }}
        """)
        self.btn_remove.clicked.connect(lambda: self.remove_requested.emit(self.file_path))
        
        layout.addWidget(icon_label)
        layout.addWidget(name_label, stretch=1)
        layout.addWidget(size_label)
        layout.addWidget(duration_label)
        layout.addWidget(self.btn_remove)

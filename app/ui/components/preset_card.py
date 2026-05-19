"""Component for preset selection cards"""

from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel, QHBoxLayout, QWidget
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCursor

from app.ui.themes.theme_manager import PremiumColors


class PresetCard(QFrame):
    """Clickable preset card widget"""
    
    clicked = Signal(str)  # Emits preset ID when clicked
    
    def __init__(self, preset_id: str, icon: str, title: str, subtitle: str, parent=None):
        super().__init__(parent)
        self.preset_id = preset_id
        self._is_active = False
        
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self.setFixedSize(160, 90)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(5)
        
        # Header (Icon + Title)
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        
        self.icon_label = QLabel(icon)
        self.icon_label.setStyleSheet("font-size: 16px; background: transparent;")
        
        self.title_label = QLabel(title)
        self.title_label.setStyleSheet(f"font-weight: bold; font-size: 12px; color: {PremiumColors.TEXT_PRIMARY}; background: transparent;")
        
        header_layout.addWidget(self.icon_label)
        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        
        # Subtitle
        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 10px; background: transparent;")
        
        layout.addLayout(header_layout)
        layout.addWidget(self.subtitle_label)
        layout.addStretch()
        
        self._apply_style()
        
    def _apply_style(self):
        """Apply active or inactive styles"""
        if self._is_active:
            self.setStyleSheet(f"""
                PresetCard {{
                    background-color: {PremiumColors.SURFACE};
                    border: 2px solid {PremiumColors.PRIMARY};
                    border-radius: 8px;
                }}
            """)
            self.icon_label.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-size: 16px; background: transparent;")
            self.title_label.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-weight: bold; font-size: 12px; background: transparent;")
        else:
            self.setStyleSheet(f"""
                PresetCard {{
                    background-color: {PremiumColors.SURFACE};
                    border: 1px solid {PremiumColors.BORDER};
                    border-radius: 8px;
                }}
                PresetCard:hover {{
                    border: 1px solid {PremiumColors.TEXT_SECONDARY};
                }}
            """)
            self.icon_label.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-size: 16px; background: transparent;")
            self.title_label.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-weight: bold; font-size: 12px; background: transparent;")
            
    def set_active(self, active: bool):
        """Set card state"""
        self._is_active = active
        self._apply_style()
        
    def mousePressEvent(self, event):
        """Handle click event"""
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.preset_id)
        super().mousePressEvent(event)

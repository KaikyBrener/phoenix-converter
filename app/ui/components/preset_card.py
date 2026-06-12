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
        self.setFixedHeight(50)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(12)
        
        # Icon
        self.icon_label = QLabel(icon)
        self.icon_label.setFixedWidth(24)
        self.icon_label.setAlignment(Qt.AlignCenter)
        self.icon_label.setStyleSheet("font-size: 16px; background: transparent;")
        
        # Text Column
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)
        
        self.title_label = QLabel(title)
        self.title_label.setStyleSheet(f"font-weight: bold; font-size: 12px; color: {PremiumColors.TEXT_PRIMARY}; background: transparent;")
        
        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 10px; background: transparent;")
        
        text_layout.addWidget(self.title_label)
        text_layout.addWidget(self.subtitle_label)
        text_layout.addStretch()
        
        layout.addWidget(self.icon_label)
        layout.addLayout(text_layout)
        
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

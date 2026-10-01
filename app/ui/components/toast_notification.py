"""In-App Toast Notification Component"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QGraphicsOpacityEffect
)
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QFont

from app.ui.themes.theme_manager import PremiumColors


class ToastNotification(QFrame):
    """Modern In-App Toast Notification"""
    
    def __init__(self, title: str, message: str, notification_type: str = "success", parent=None):
        super().__init__(parent)
        self.notification_type = notification_type
        self.setup_ui(title, message)
        
        # Setup fade out timer for success/warning
        if self.notification_type != "error":
            self.timer = QTimer(self)
            self.timer.timeout.connect(self.fade_out)
            self.timer.setSingleShot(True)
            self.timer.start(4000)  # 4 seconds auto dismiss
            
        # Opacity effect for animation
        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity_effect)
        self.opacity_effect.setOpacity(0.0)
        
    def setup_ui(self, title: str, message: str):
        self.setMinimumWidth(300)
        self.setMaximumWidth(400)
        
        # Color based on type
        if self.notification_type == "success":
            border_color = "#00d084"
            icon = "✅"
        elif self.notification_type == "error":
            border_color = "#ff4d4f"
            icon = "❌"
        else:
            border_color = PremiumColors.PRIMARY
            icon = "⚠️"
            
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {PremiumColors.CARDS};
                border: 1px solid {PremiumColors.BORDER};
                border-left: 4px solid {border_color};
                border-radius: 6px;
            }}
            QLabel {{
                background-color: transparent;
                border: none;
            }}
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 12, 15, 12)
        
        # Icon
        icon_label = QLabel(icon)
        font = QFont()
        font.setPointSize(16)
        icon_label.setFont(font)
        layout.addWidget(icon_label)
        
        # Text layout
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)
        
        title_label = QLabel(title)
        title_label.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-weight: bold; font-size: 13px;")
        
        msg_label = QLabel(message)
        msg_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 11px;")
        msg_label.setWordWrap(True)
        
        text_layout.addWidget(title_label)
        text_layout.addWidget(msg_label)
        
        layout.addLayout(text_layout, stretch=1)
        
    def show_animation(self):
        """Play fade in animation"""
        self.show()
        self.anim = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.anim.setDuration(300)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setEasingCurve(QEasingCurve.OutQuad)
        self.anim.start()
        
    def fade_out(self):
        """Play fade out animation and destroy"""
        self.anim = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.anim.setDuration(300)
        self.anim.setStartValue(1.0)
        self.anim.setEndValue(0.0)
        self.anim.setEasingCurve(QEasingCurve.InQuad)
        self.anim.finished.connect(self.close)
        self.anim.start()
        
    def mousePressEvent(self, event):
        """Dismiss on click"""
        self.fade_out()
        super().mousePressEvent(event)

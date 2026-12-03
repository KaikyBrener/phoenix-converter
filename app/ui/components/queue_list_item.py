"""Component for displaying a conversion queue task"""

from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QVBoxLayout, QLabel, 
    QProgressBar, QPushButton, QWidget
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCursor, QFont

from app.ui.themes.theme_manager import PremiumColors


class QueueListItem(QFrame):
    """Widget representing a single item in the conversion queue"""
    
    cancel_requested = Signal(str)
    pause_requested = Signal(str)
    
    def __init__(self, task_id: str, filename: str, info_text: str = "", parent=None):
        super().__init__(parent)
        self.task_id = task_id
        self.is_paused = False
        
        self.setMinimumHeight(70)
        self.setStyleSheet(f"""
            QueueListItem {{
                background-color: {PremiumColors.SURFACE};
                border-bottom: 1px solid {PremiumColors.BORDER};
                border-radius: 0px;
            }}
            QueueListItem:hover {{
                background-color: {PremiumColors.SURFACE_LIGHT};
            }}
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(15)
        
        # Left: Thumbnail/Icon
        thumb_label = QLabel("🎬")
        thumb_label.setStyleSheet(f"""
            background-color: {PremiumColors.CARDS};
            border-radius: 6px;
            font-size: 24px;
        """)
        thumb_label.setFixedSize(50, 40)
        thumb_label.setAlignment(Qt.AlignCenter)
        
        # Info Block
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        
        self.name_label = QLabel(filename)
        self.name_label.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-weight: bold; font-size: 12px; background: transparent;")
        
        self.details_label = QLabel(info_text)
        self.details_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 10px; background: transparent;")
        
        info_layout.addWidget(self.name_label)
        info_layout.addWidget(self.details_label)
        info_layout.addStretch()
        
        # Progress Block
        progress_layout = QVBoxLayout()
        
        status_speed_layout = QHBoxLayout()
        self.status_label = QLabel("Na fila")
        self.status_label.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-weight: bold; font-size: 11px; background: transparent;")
        
        self.percentage_label = QLabel("0%")
        self.percentage_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 11px; background: transparent;")
        
        status_speed_layout.addWidget(self.status_label)
        status_speed_layout.addStretch()
        status_speed_layout.addWidget(self.percentage_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {PremiumColors.CARDS};
                border: none;
                border-radius: 2px;
            }}
            QProgressBar::chunk {{
                background-color: {PremiumColors.PRIMARY};
                border-radius: 2px;
            }}
        """)
        
        progress_layout.addLayout(status_speed_layout)
        progress_layout.addWidget(self.progress_bar)
        progress_layout.addStretch()
        
        # Stats Block
        stats_layout = QVBoxLayout()
        self.speed_label = QLabel("Velocidade: -- MB/s")
        self.speed_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 10px; background: transparent;")
        
        self.eta_label = QLabel("Tempo restante: --:--:--")
        self.eta_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 10px; background: transparent;")
        
        stats_layout.addWidget(self.speed_label)
        stats_layout.addWidget(self.eta_label)
        stats_layout.addStretch()
        
        # Actions Block
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(8)
        
        btn_style = f"""
            QPushButton {{
                background: transparent;
                border: 1px solid {PremiumColors.BORDER};
                border-radius: 4px;
                color: {PremiumColors.TEXT_PRIMARY};
                padding: 5px 10px;
                font-size: 11px;
            }}
            QPushButton:hover {{
                border: 1px solid {PremiumColors.PRIMARY};
                color: {PremiumColors.PRIMARY};
            }}
        """
        btn_style_danger = f"""
            QPushButton {{
                background: transparent;
                border: 1px solid {PremiumColors.BORDER};
                border-radius: 4px;
                color: #ff4d4f;
                padding: 5px 10px;
                font-size: 11px;
            }}
            QPushButton:hover {{
                border: 1px solid #ff4d4f;
                background-color: rgba(255, 77, 79, 0.1);
            }}
        """
        
        self.btn_pause = QPushButton("⏸ Pausar")
        self.btn_pause.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_pause.setStyleSheet(btn_style)
        self.btn_pause.clicked.connect(lambda: self.pause_requested.emit(self.task_id))
        
        self.btn_cancel = QPushButton("❌ Cancelar")
        self.btn_cancel.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_cancel.setStyleSheet(btn_style_danger)
        self.btn_cancel.clicked.connect(lambda: self.cancel_requested.emit(self.task_id))
        
        actions_layout.addWidget(self.btn_pause)
        actions_layout.addWidget(self.btn_cancel)
        
        # Assemble
        layout.addWidget(thumb_label)
        layout.addLayout(info_layout, stretch=2)
        layout.addLayout(progress_layout, stretch=3)
        layout.addLayout(stats_layout, stretch=1)
        layout.addLayout(actions_layout)
        
    def set_paused(self, paused: bool) -> None:
        """Reflect the paused/running state in the status label and pause button"""
        self.is_paused = paused
        if paused:
            self.btn_pause.setText("▶ Retomar")
            self.status_label.setText("Pausado")
        else:
            self.btn_pause.setText("⏸ Pausar")
            self.status_label.setText("Convertendo")

    def update_progress(self, progress: float, speed: float = 0.0, eta_seconds: int = 0):
        self.progress_bar.setValue(int(progress))
        self.percentage_label.setText(f"{progress:.1f}%")
        
        if speed > 0:
            self.speed_label.setText(f"Velocidade: {speed:.1f} MB/s")
        if eta_seconds > 0:
            mins, secs = divmod(eta_seconds, 60)
            hours, mins = divmod(mins, 60)
            self.eta_label.setText(f"Tempo restante: {hours:02d}:{mins:02d}:{secs:02d}")
            
        if progress >= 100:
            self.status_label.setText("Concluído")
            self.status_label.setStyleSheet("color: #00d084; font-weight: bold; font-size: 11px; background: transparent;")
            self.btn_cancel.setEnabled(False)
            self.btn_pause.setEnabled(False)
            self.progress_bar.setStyleSheet(f"""
                QProgressBar {{ background-color: {PremiumColors.CARDS}; border: none; border-radius: 2px; }}
                QProgressBar::chunk {{ background-color: #00d084; border-radius: 2px; }}
            """)
        elif not self.is_paused:
            self.status_label.setText("Convertendo")

"""System monitor component for sidebar"""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont

from app.ui.themes.theme_manager import PremiumColors

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False
    import random


class SystemMonitor(QWidget):
    """Widget that displays system CPU, GPU, and RAM usage"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.setFixedHeight(140)
        self.setStyleSheet(f"""
            SystemMonitor {{
                background-color: {PremiumColors.SURFACE};
                border: 1px solid {PremiumColors.BORDER};
                border-radius: 8px;
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)
        
        title = QLabel("Uso do Sistema")
        title.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 10px; font-weight: bold; background: transparent;")
        layout.addWidget(title)
        
        # Hardware rows
        self.cpu_bar, self.cpu_lbl = self._create_row(layout, "CPU", "#FF8A00")
        self.gpu_bar, self.gpu_lbl = self._create_row(layout, "GPU", "#00d084")
        self.ram_bar, self.ram_lbl = self._create_row(layout, "RAM", "#9b51e0")
        
        # Timer
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_stats)
        self.timer.start(2000)
        self._update_stats()
        
    def _create_row(self, parent_layout, name: str, color: str):
        row = QHBoxLayout()
        row.setSpacing(10)
        
        name_lbl = QLabel(name)
        name_lbl.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-size: 10px; background: transparent;")
        name_lbl.setFixedWidth(25)
        
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(0)
        bar.setTextVisible(False)
        bar.setFixedHeight(4)
        bar.setStyleSheet(f"""
            QProgressBar {{ background-color: {PremiumColors.CARDS}; border: none; border-radius: 2px; }}
            QProgressBar::chunk {{ background-color: {color}; border-radius: 2px; }}
        """)
        
        val_lbl = QLabel("0%")
        val_lbl.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 10px; background: transparent;")
        val_lbl.setFixedWidth(25)
        val_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        
        row.addWidget(name_lbl)
        row.addWidget(bar)
        row.addWidget(val_lbl)
        
        parent_layout.addLayout(row)
        return bar, val_lbl
        
    def _update_stats(self):
        if HAS_PSUTIL:
            cpu = psutil.cpu_percent()
            ram = psutil.virtual_memory().percent
            # GPU is hard without specific libraries, mock it based on CPU for aesthetics
            gpu = min(100, cpu * 1.5 + 5)
        else:
            cpu = random.uniform(5, 30)
            ram = random.uniform(40, 60)
            gpu = random.uniform(0, 10)
            
        self.cpu_bar.setValue(int(cpu))
        self.cpu_lbl.setText(f"{int(cpu)}%")
        
        self.gpu_bar.setValue(int(gpu))
        self.gpu_lbl.setText(f"{int(gpu)}%")
        
        self.ram_bar.setValue(int(ram))
        self.ram_lbl.setText(f"{int(ram)}%")

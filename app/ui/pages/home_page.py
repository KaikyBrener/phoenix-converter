"""Home page for PHOENIX Converter"""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout, QGridLayout, QFrame
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPixmap
from datetime import datetime

from app.utils.constants import UIColors
from app.controllers.dashboard_controller import DashboardController
from app.ui.components.custom_button import CustomButton


class HomePage(QWidget):
    """Home page of the application"""
    
    def __init__(self, parent=None):
        """Initialize home page"""
        super().__init__(parent)
        self._dashboard_controller = DashboardController()
        self._setup_ui()
        self._load_statistics()
    
    def _setup_ui(self) -> None:
        """Setup home page UI"""
        layout = QVBoxLayout()
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)
        
        # Header
        header_layout = QHBoxLayout()
        
        title = QLabel("🏠 PHOENIX Converter")
        title_font = QFont()
        title_font.setPointSize(28)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setStyleSheet(f"color: {UIColors.PRIMARY.value};")
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        layout.addLayout(header_layout)
        
        # Statistics
        stats_frame = QFrame()
        stats_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {UIColors.SURFACE.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 8px;
                padding: 16px;
            }}
        """)
        
        stats_layout = QGridLayout(stats_frame)
        stats_layout.setSpacing(16)
        
        # Stat boxes
        self.total_conversions_label = self._create_stat_box("Conversões Totais", "0")
        self.completed_label = self._create_stat_box("Completadas", "0")
        self.success_rate_label = self._create_stat_box("Taxa de Sucesso", "0%")
        self.total_saved_label = self._create_stat_box("Tamanho Total", "0 B")
        
        stats_layout.addWidget(self.total_conversions_label, 0, 0)
        stats_layout.addWidget(self.completed_label, 0, 1)
        stats_layout.addWidget(self.success_rate_label, 0, 2)
        stats_layout.addWidget(self.total_saved_label, 0, 3)
        
        layout.addWidget(stats_frame)
        
        # Info section
        info_frame = QFrame()
        info_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {UIColors.SURFACE.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 8px;
                padding: 16px;
            }}
        """)
        
        info_layout = QVBoxLayout(info_frame)
        
        welcome_label = QLabel("Bem-vindo ao PHOENIX Converter")
        welcome_font = QFont()
        welcome_font.setPointSize(14)
        welcome_font.setBold(True)
        welcome_label.setFont(welcome_font)
        welcome_label.setStyleSheet(f"color: {UIColors.TEXT_PRIMARY.value};")
        info_layout.addWidget(welcome_label)
        
        desc_label = QLabel(
            "Um conversor de mídia profissional e de alto desempenho para conversão "
            "DAV → MP4 e muitos outros formatos. Processamento 100% local com suporte a GPU."
        )
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet(f"color: {UIColors.TEXT_SECONDARY.value};")
        info_layout.addWidget(desc_label)
        
        # Features
        features_label = QLabel("✨ Recursos:")
        features_font = QFont()
        features_font.setBold(True)
        features_label.setFont(features_font)
        features_label.setStyleSheet(f"color: {UIColors.TEXT_PRIMARY.value};")
        info_layout.addWidget(features_label)
        
        features_text = QLabel(
            "✓ Conversão de vídeo de alta qualidade\n"
            "✓ Suporte a aceleração GPU (NVIDIA, Intel, AMD)\n"
            "✓ Conversão em lote com fila inteligente\n"
            "✓ Processamento 100% local e offline\n"
            "✓ Presets de conversão pré-configurados\n"
            "✓ Histórico detalhado de conversões"
        )
        features_text.setStyleSheet(f"color: {UIColors.TEXT_SECONDARY.value};")
        info_layout.addWidget(features_text)
        
        layout.addWidget(info_frame)
        
        layout.addStretch()
        
        self.setLayout(layout)
    
    def _create_stat_box(self, title: str, value: str) -> QFrame:
        """Create a statistics box"""
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {UIColors.SURFACE_LIGHT.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 6px;
                padding: 16px;
            }}
            QFrame:hover {{
                border: 1px solid {UIColors.PRIMARY.value};
                background-color: {UIColors.SURFACE.value};
            }}
        """)
        
        layout = QVBoxLayout(frame)
        layout.setSpacing(8)
        layout.setContentsMargins(0, 0, 0, 0)
        
        title_label = QLabel(title)
        title_font = QFont()
        title_font.setPointSize(9)
        title_label.setFont(title_font)
        title_label.setStyleSheet(f"color: {UIColors.TEXT_SECONDARY.value};")
        layout.addWidget(title_label)
        
        value_label = QLabel(value)
        value_font = QFont()
        value_font.setPointSize(16)
        value_font.setBold(True)
        value_label.setFont(value_font)
        value_label.setStyleSheet(f"color: {UIColors.PRIMARY.value};")
        layout.addWidget(value_label)

        frame.value_label = value_label
        return frame
    
    def _load_statistics(self) -> None:
        """Load and display statistics"""
        try:
            stats = self._dashboard_controller.get_statistics()
            
            self.total_conversions_label.value_label.setText(str(stats.get('total_conversions', 0)))
            self.completed_label.value_label.setText(str(stats.get('completed', 0)))
            self.success_rate_label.value_label.setText(f"{stats.get('success_rate', 0):.1f}%")
            
            total_size = stats.get('total_output_size', 0)
            from app.utils.file_utils import format_file_size
            self.total_saved_label.value_label.setText(format_file_size(total_size))
        
        except Exception as e:
            pass

"""Conversion page for PHOENIX Converter"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QScrollArea, QMessageBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from app.utils.constants import UIColors, SUPPORTED_INPUT_FORMATS, SUPPORTED_OUTPUT_FORMATS
from app.controllers.conversion_controller import ConversionController
from app.ui.components.custom_button import CustomButton
from app.ui.components.custom_input import CustomInput
from app.ui.components.file_selector import FileSelector
from app.ui.components.progress_card import ProgressCard


class ConversionPage(QWidget):
    """Conversion page of the application"""
    
    conversion_started = Signal(str)  # task_id
    
    def __init__(self, parent=None):
        """Initialize conversion page"""
        super().__init__(parent)
        self._conversion_controller = ConversionController()
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Setup conversion page UI"""
        layout = QVBoxLayout()
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)
        
        # Title
        title = QLabel("Nova Conversão")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setStyleSheet(f"color: {UIColors.TEXT_PRIMARY.value};")
        layout.addWidget(title)
        
        # Scroll area for inputs
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: {UIColors.BACKGROUND.value};
                border: none;
            }}
            QScrollBar:vertical {{
                background-color: {UIColors.SURFACE.value};
                width: 12px;
            }}
        """)
        
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setSpacing(12)
        
        # File selection
        file_frame = QFrame()
        file_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {UIColors.SURFACE.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 8px;
                padding: 16px;
            }}
        """)
        
        file_layout = QVBoxLayout(file_frame)
        file_layout.setSpacing(12)
        
        input_label = QLabel("Arquivo de Entrada")
        input_label.setStyleSheet(f"color: {UIColors.TEXT_PRIMARY.value}; font-weight: bold;")
        file_layout.addWidget(input_label)
        
        # Build comprehensive input filter including DAV
        input_formats_list = SUPPORTED_INPUT_FORMATS['video'] + SUPPORTED_INPUT_FORMATS['audio']
        input_formats_filter = " ".join([f"*.{fmt}" for fmt in input_formats_list])
        input_video_filter = " ".join([f"*.{fmt}" for fmt in SUPPORTED_INPUT_FORMATS['video']])
        input_audio_filter = " ".join([f"*.{fmt}" for fmt in SUPPORTED_INPUT_FORMATS['audio']])
        
        # Create comprehensive filter string - Ensure DAV is visible
        filter_string = (
            f"Todos os Formatos Suportados ({input_formats_filter})|"
            f"{input_formats_filter};;Vídeos ({input_video_filter})|"
            f"{input_video_filter};;Áudio ({input_audio_filter})|"
            f"{input_audio_filter};;Todos os Arquivos (*.*)|*.*"
        )
        
        self.input_selector = FileSelector(filter_string, self)
        self.input_selector.setToolTip("Selecione um arquivo de vídeo ou áudio para converter (ex: .dav, .mp4, .avi)")
        file_layout.addWidget(self.input_selector)
        
        output_label = QLabel("Arquivo de Saída")
        output_label.setStyleSheet(f"color: {UIColors.TEXT_PRIMARY.value}; font-weight: bold;")
        file_layout.addWidget(output_label)
        
        output_layout = QHBoxLayout()
        output_layout.setSpacing(12)
        
        self.output_selector = FileSelector("All Files (*.*)", save_mode=True, parent=self)
        self.output_selector.setToolTip("Escolha onde salvar o arquivo convertido")
        output_layout.addWidget(self.output_selector, 1)
        
        self.output_format_input = CustomInput(
            "Formato",
            "select",
            SUPPORTED_OUTPUT_FORMATS['video'],
            parent=self
        )
        self.output_format_input.set_value("mp4")
        self.output_format_input.setToolTip("Selecione o formato de saída desejado")
        self.output_format_input.setMinimumWidth(140)
        output_layout.addWidget(self.output_format_input)
        
        file_layout.addLayout(output_layout)
        
        scroll_layout.addWidget(file_frame)
        
        # Conversion settings
        settings_frame = QFrame()
        settings_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {UIColors.SURFACE.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 8px;
                padding: 16px;
            }}
        """)
        
        settings_layout = QVBoxLayout(settings_frame)
        settings_layout.setSpacing(12)
        
        settings_title = QLabel("Configurações de Conversão")
        settings_title.setStyleSheet(f"color: {UIColors.TEXT_PRIMARY.value}; font-weight: bold;")
        settings_layout.addWidget(settings_title)
        
        # Settings grid
        settings_grid = QHBoxLayout()
        settings_grid.setSpacing(12)
        
        self.quality_input = CustomInput("Qualidade", "select", ["low", "medium", "high", "hq"], parent=self)
        self.quality_input.set_value("medium")
        self.quality_input.setToolTip("Qualidade de saída da conversão")
        settings_grid.addWidget(self.quality_input)
        
        self.fps_input = CustomInput("FPS", "number", min_value=24, max_value=60, parent=self)
        self.fps_input.set_value(30)
        self.fps_input.setToolTip("Quadros por segundo (24-60)")
        settings_grid.addWidget(self.fps_input)
        
        self.resolution_input = CustomInput(
            "Resolução",
            "select",
            ["original", "4k", "1080p", "720p", "480p"],
            parent=self
        )
        self.resolution_input.set_value("original")
        self.resolution_input.setToolTip("Resolução de saída do vídeo")
        settings_grid.addWidget(self.resolution_input)
        
        self.gpu_input = CustomInput("Usar GPU", "select", ["Sim", "Não"], parent=self)
        self.gpu_input.set_value("Sim")
        self.gpu_input.setToolTip("Ativar aceleração GPU (se disponível)")
        settings_grid.addWidget(self.gpu_input)
        
        settings_layout.addLayout(settings_grid)
        scroll_layout.addWidget(settings_frame)
        
        # Progress
        self.progress_card = ProgressCard("Progresso")
        scroll_layout.addWidget(self.progress_card)
        
        scroll_layout.addStretch()
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)
        
        # Action buttons
        button_layout = QHBoxLayout()
        button_layout.setSpacing(12)
        
        button_layout.addStretch()
        
        self.clear_button = CustomButton("Limpar", primary=False)
        self.clear_button.clicked.connect(self._clear_form)
        self.clear_button.setToolTip("Limpar todos os campos")
        button_layout.addWidget(self.clear_button)
        
        self.convert_button = CustomButton("Iniciar Conversão", primary=True)
        self.convert_button.clicked.connect(self._start_conversion)
        self.convert_button.setToolTip("Iniciar processo de conversão")
        button_layout.addWidget(self.convert_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def _clear_form(self) -> None:
        """Clear form inputs"""
        self.input_selector.set_file("")
        self.output_selector.set_file("")
        self.output_format_input.set_value("mp4")
        self.quality_input.set_value("medium")
        self.fps_input.set_value(30)
        self.resolution_input.set_value("original")
        self.gpu_input.set_value("Sim")
        self.progress_card.set_progress(0)
        self.progress_card.set_status("Aguardando...")
        self.progress_card.set_time(0)
    
    def _start_conversion(self) -> None:
        """Start conversion process"""
        input_path = self.input_selector.get_file()
        output_path = self.output_selector.get_file()
        
        if not input_path:
            QMessageBox.warning(self, "Aviso", "Selecione um arquivo de entrada")
            return
        
        if not output_path:
            QMessageBox.warning(self, "Aviso", "Selecione um caminho de saída")
            return
        
        try:
            task_id = self._conversion_controller.create_and_queue_conversion(
                input_path=input_path,
                output_path=output_path,
                output_format=self.output_format_input.get_value(),
                preset=self.quality_input.get_value(),
                fps=int(self.fps_input.get_value()),
                resolution=self.resolution_input.get_value(),
                gpu_enabled=self.gpu_input.get_value() == "Sim",
            )
            
            self.progress_card.set_status("Na fila")
            self.progress_card.set_progress(0)
            QMessageBox.information(self, "Sucesso", f"Conversão enfileirada: {task_id}")
            self.conversion_started.emit(task_id)
        
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao iniciar conversão: {str(e)}")
    
    def update_progress(self, progress: float) -> None:
        """Update progress bar"""
        self.progress_card.set_progress(int(progress))
        if progress >= 100:
            self.progress_card.set_status("Finalizado")
        else:
            self.progress_card.set_status("Convertendo...")
    
    def update_status(self, status: str) -> None:
        """Update status text"""
        self.progress_card.set_status(status)

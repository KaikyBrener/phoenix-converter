"""Conversion page for PHOENIX Converter"""

import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QScrollArea, QMessageBox, QGridLayout, QPushButton,
    QComboBox, QListWidget, QListWidgetItem, QSizePolicy,
    QProgressBar, QFileDialog
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QCursor

from app.utils.constants import SUPPORTED_INPUT_FORMATS, SUPPORTED_OUTPUT_FORMATS
from app.controllers.conversion_controller import ConversionController
from app.ui.themes.theme_manager import PremiumColors
from app.ui.components.file_selector import FileSelector
from app.ui.components.preset_card import PresetCard
from app.ui.components.file_list_item import FileListItem
from app.ui.components.queue_list_item import QueueListItem
from PySide6.QtWidgets import QFileDialog


class DragDropArea(QFrame):
    """Custom frame for handling drag and drop of files"""
    
    files_dropped = Signal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {PremiumColors.CARDS};
                border: 2px dashed {PremiumColors.BORDER};
                border-radius: 12px;
            }}
            QFrame:hover {{
                border: 2px dashed {PremiumColors.PRIMARY};
                background-color: {PremiumColors.SURFACE};
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        
        icon = QLabel("📤")
        icon.setStyleSheet("font-size: 32px; background: transparent; border: none;")
        icon.setAlignment(Qt.AlignCenter)
        
        title = QLabel("Arraste e solte arquivos aqui\nou clique para selecionar")
        title.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-weight: bold; background: transparent; border: none;")
        title.setAlignment(Qt.AlignCenter)
        
        subtitle = QLabel("Suporta múltiplos arquivos")
        subtitle.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 11px; background: transparent; border: none;")
        subtitle.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(icon)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.accept()
        else:
            event.ignore()
            
    def dropEvent(self, event):
        files = [u.toLocalFile() for u in event.mimeData().urls()]
        if files:
            self.files_dropped.emit(files)


class ConversionPage(QWidget):
    """Premium Conversion page of the application"""
    
    conversion_started = Signal(str)  # task_id
    
    def __init__(self, parent=None):
        """Initialize conversion page"""
        super().__init__(parent)
        self._conversion_controller = ConversionController()
        
        self.selected_files = []
        self.active_preset = "medium"
        self._queue_widgets = {}
        
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Setup premium conversion page UI"""
        main_scroll = QScrollArea()
        main_scroll.setWidgetResizable(True)
        main_scroll.setStyleSheet("background: transparent; border: none;")
        
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 20, 30, 80) # Bottom margin for absolute bar
        
        # Header
        header_layout = QHBoxLayout()
        
        title_layout = QVBoxLayout()
        title = QLabel("Nova Conversão")
        title.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-size: 24px; font-weight: bold;")
        subtitle = QLabel("Selecione arquivos e configure as opções de conversão")
        subtitle.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 13px;")
        
        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)
        
        header_layout.addLayout(title_layout)
        header_layout.addStretch()
        
        layout.addLayout(header_layout)
        
        # Section 1: ARQUIVOS
        sec1_title = QLabel("1  ARQUIVOS")
        sec1_title.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-weight: bold; font-size: 12px;")
        layout.addWidget(sec1_title)
        
        files_frame = QFrame()
        files_frame.setStyleSheet(f"background-color: {PremiumColors.SURFACE}; border-radius: 12px;")
        files_layout = QHBoxLayout(files_frame)
        files_layout.setContentsMargins(15, 15, 15, 15)
        files_layout.setSpacing(15)
        
        # Left buttons
        buttons_layout = QVBoxLayout()
        btn_add_files = QPushButton("+ Adicionar Arquivos")
        btn_add_files.setStyleSheet(f"""
            QPushButton {{ background-color: {PremiumColors.PRIMARY}; color: white; border-radius: 6px; padding: 10px; font-weight: bold; }}
            QPushButton:hover {{ background-color: {PremiumColors.PRIMARY_DARK}; }}
        """)
        btn_add_files.clicked.connect(self._browse_files)
        
        btn_add_folder = QPushButton("+ Adicionar Pasta")
        btn_add_folder.setStyleSheet(f"""
            QPushButton {{ background-color: transparent; border: 1px solid {PremiumColors.BORDER}; color: {PremiumColors.TEXT_PRIMARY}; border-radius: 6px; padding: 10px; }}
            QPushButton:hover {{ border-color: {PremiumColors.PRIMARY}; color: {PremiumColors.PRIMARY}; }}
        """)
        btn_add_folder.clicked.connect(self._browse_input_folder)
        
        buttons_layout.addWidget(btn_add_files)
        buttons_layout.addWidget(btn_add_folder)
        buttons_layout.addStretch()
        
        # Center Drag Area
        self.dnd_area = DragDropArea()
        self.dnd_area.files_dropped.connect(self._add_files_to_list)
        
        # Right List Area
        list_layout = QVBoxLayout()
        self.files_list_widget = QListWidget()
        self.files_list_widget.setStyleSheet(f"""
            QListWidget {{ background-color: {PremiumColors.CARDS}; border: 1px solid {PremiumColors.BORDER}; border-radius: 8px; }}
            QListWidget::item {{ border-bottom: 1px solid {PremiumColors.BORDER}; }}
        """)
        
        list_footer = QHBoxLayout()
        self.files_count_label = QLabel("0 arquivo(s) selecionado(s)")
        self.files_count_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 11px;")
        
        self.files_size_label = QLabel("Tamanho total: 0.00 MB")
        self.files_size_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 11px;")
        
        btn_clear_list = QPushButton("🗑️ Limpar Tudo")
        btn_clear_list.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; border: none; background: transparent;")
        btn_clear_list.setCursor(QCursor(Qt.PointingHandCursor))
        btn_clear_list.clicked.connect(self._clear_files)
        
        list_footer.addWidget(self.files_count_label)
        list_footer.addStretch()
        list_footer.addWidget(self.files_size_label)
        list_footer.addWidget(btn_clear_list)
        
        list_layout.addWidget(self.files_list_widget)
        list_layout.addLayout(list_footer)
        
        files_layout.addLayout(buttons_layout, stretch=1)
        files_layout.addWidget(self.dnd_area, stretch=2)
        files_layout.addLayout(list_layout, stretch=2)
        
        layout.addWidget(files_frame)
        
        # Section 2 & 3 row
        configs_row = QHBoxLayout()
        
        # Section 2: CONFIGURAÇÕES DE SAÍDA
        sec2_layout = QVBoxLayout()
        sec2_title = QLabel("2  CONFIGURAÇÕES DE SAÍDA")
        sec2_title.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-weight: bold; font-size: 12px;")
        sec2_layout.addWidget(sec2_title)
        
        sec2_frame = QFrame()
        sec2_frame.setStyleSheet(f"background-color: {PremiumColors.SURFACE}; border-radius: 12px;")
        sec2_frame_layout = QVBoxLayout(sec2_frame)
        
        lbl_fmt = QLabel("Formato de Saída")
        lbl_fmt.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 11px;")
        self.combo_format = QComboBox()
        for fmt in SUPPORTED_OUTPUT_FORMATS['video']:
            self.combo_format.addItem(f"{fmt.upper()} (Vídeo)", fmt)
        self.combo_format.setStyleSheet(f"""
            QComboBox {{ background-color: {PremiumColors.CARDS}; border: 1px solid {PremiumColors.BORDER}; border-radius: 6px; padding: 8px; color: {PremiumColors.TEXT_PRIMARY}; }}
        """)
        
        lbl_folder = QLabel("Pasta de Saída")
        lbl_folder.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 11px;")
        self.output_selector = FileSelector(directory_mode=True, parent=self)
        # Default output folder to user videos
        default_out = str(Path.home() / "Videos" / "PHOENIX Converter")
        os.makedirs(default_out, exist_ok=True)
        self.output_selector.set_file(default_out)
        
        sec2_frame_layout.addWidget(lbl_fmt)
        sec2_frame_layout.addWidget(self.combo_format)
        sec2_frame_layout.addSpacing(10)
        sec2_frame_layout.addWidget(lbl_folder)
        sec2_frame_layout.addWidget(self.output_selector)
        
<<<<<<< HEAD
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
=======
        sec2_layout.addWidget(sec2_frame)
>>>>>>> b929fa8 (Fix errors)
        
        # Section 3: PREDEFINIÇÕES DE CONVERSÃO
        sec3_layout = QVBoxLayout()
        sec3_title = QLabel("3  PREDEFINIÇÕES DE CONVERSÃO")
        sec3_title.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-weight: bold; font-size: 12px;")
        sec3_layout.addWidget(sec3_title)
        
<<<<<<< HEAD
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
=======
        sec3_frame = QFrame()
        sec3_frame.setStyleSheet(f"background-color: {PremiumColors.SURFACE}; border-radius: 12px;")
        sec3_frame_layout = QHBoxLayout(sec3_frame)
        
        self.preset_cards = []
        presets_data = [
            ("low", "📱", "Qualidade Baixa", "Arquivo menor, qualidade normal"),
            ("medium", "HD", "Qualidade Média", "Equilíbrio entre qualidade e tamanho"),
            ("high", "HQ", "Qualidade Alta", "Alta qualidade de vídeo"),
            ("cctv", "🎥", "CFTV/Vigilância", "Para arquivos .dav"),
            ("custom", "⚙️", "Personalizado", "Configure opções próprias")
        ]
        
        for pid, icon, title, sub in presets_data:
            card = PresetCard(pid, icon, title, sub)
            card.clicked.connect(self._on_preset_clicked)
            self.preset_cards.append(card)
            sec3_frame_layout.addWidget(card)
>>>>>>> b929fa8 (Fix errors)
            
        self._on_preset_clicked("medium") # Default
        
        sec3_layout.addWidget(sec3_frame)
        
        configs_row.addLayout(sec2_layout, stretch=1)
        configs_row.addLayout(sec3_layout, stretch=2)
        
        layout.addLayout(configs_row)
        
        # Section 4: RESUMO E FILA
        resumo_row = QHBoxLayout()
        
        sec4_layout = QVBoxLayout()
        sec4_title = QLabel("4  RESUMO DA CONVERSÃO")
        sec4_title.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-weight: bold; font-size: 12px;")
        sec4_layout.addWidget(sec4_title)
        
        sec4_frame = QFrame()
        sec4_frame.setStyleSheet(f"background-color: {PremiumColors.SURFACE}; border-radius: 12px;")
        sec4_frame_layout = QHBoxLayout(sec4_frame)
        
        # Just mock summary placeholders for UI feel
        stats = [
            ("Arquivos", "0", "0.00 MB"),
            ("Formato", "MP4", "H.264"),
            ("Resolução", "Original", "Manter original"),
            ("Qualidade", "Média", "Padrão recomendado"),
        ]
        
        self.summary_labels = {}
        for title, val, sub in stats:
            col = QVBoxLayout()
            lbl_title = QLabel(title)
            lbl_title.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 11px;")
            lbl_val = QLabel(val)
            lbl_val.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-weight: bold; font-size: 14px;")
            lbl_sub = QLabel(sub)
            lbl_sub.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 10px;")
            col.addWidget(lbl_title)
            col.addWidget(lbl_val)
            col.addWidget(lbl_sub)
            sec4_frame_layout.addLayout(col)
            self.summary_labels[title] = lbl_val
            
        sec4_layout.addWidget(sec4_frame)
        
        # Fila Visual Direita
        fila_layout = QVBoxLayout()
        fila_header = QHBoxLayout()
        fila_title = QLabel("Fila de Conversões")
        fila_title.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-size: 14px; font-weight: bold;")
        fila_header.addWidget(fila_title)
        fila_header.addStretch()
        fila_layout.addLayout(fila_header)
        
        self.queue_scroll = QScrollArea()
        self.queue_scroll.setWidgetResizable(True)
        self.queue_scroll.setStyleSheet(f"background-color: {PremiumColors.CARDS}; border-radius: 8px;")
        self.queue_scroll.setMinimumHeight(200)
        
        self.queue_container = QWidget()
        self.queue_layout = QVBoxLayout(self.queue_container)
        self.queue_layout.setAlignment(Qt.AlignTop)
        self.queue_layout.setSpacing(0)
        self.queue_layout.setContentsMargins(0,0,0,0)
        self.queue_scroll.setWidget(self.queue_container)
        
        fila_layout.addWidget(self.queue_scroll)
        
        resumo_row.addLayout(sec4_layout, stretch=1)
        resumo_row.addLayout(fila_layout, stretch=2)
        
        layout.addLayout(resumo_row)
        
        main_scroll.setWidget(container)
        
        # Main layout wrap to allow absolute bottom bar
        wrapper = QVBoxLayout(self)
        wrapper.setContentsMargins(0,0,0,0)
        wrapper.addWidget(main_scroll)
        
        # BOTTOM BAR (Fixed)
        bottom_bar = QFrame()
        bottom_bar.setFixedHeight(80)
        bottom_bar.setStyleSheet(f"background-color: {PremiumColors.SURFACE}; border-top: 1px solid {PremiumColors.BORDER};")
        
        bottom_layout = QHBoxLayout(bottom_bar)
        bottom_layout.setContentsMargins(30, 10, 30, 10)
        
        prog_col = QVBoxLayout()
        prog_header = QHBoxLayout()
        self.global_prog_label = QLabel("PROGRESSO GERAL")
        self.global_prog_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 11px; font-weight: bold;")
        self.global_pct_label = QLabel("0%")
        self.global_pct_label.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-size: 11px;")
        prog_header.addWidget(self.global_prog_label)
        prog_header.addStretch()
        prog_header.addWidget(self.global_pct_label)
        
        self.global_progress = QProgressBar()
        self.global_progress.setFixedHeight(4)
        self.global_progress.setTextVisible(False)
        self.global_progress.setStyleSheet(f"""
            QProgressBar {{ background-color: {PremiumColors.CARDS}; border: none; border-radius: 2px; }}
            QProgressBar::chunk {{ background-color: {PremiumColors.PRIMARY}; border-radius: 2px; }}
        """)
        prog_col.addLayout(prog_header)
        prog_col.addWidget(self.global_progress)
        
        bottom_layout.addLayout(prog_col, stretch=2)
        bottom_layout.addSpacing(30)
        
        self.btn_start_all = QPushButton("▶ Iniciar Conversão")
        self.btn_start_all.setFixedHeight(45)
        self.btn_start_all.setMinimumWidth(180)
        self.btn_start_all.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_start_all.setStyleSheet(f"""
            QPushButton {{ background-color: {PremiumColors.PRIMARY}; color: white; border: none; border-radius: 6px; font-weight: bold; font-size: 14px; }}
            QPushButton:hover {{ background-color: {PremiumColors.PRIMARY_DARK}; }}
        """)
        self.btn_start_all.clicked.connect(self._start_conversion_batch)
        
        bottom_layout.addWidget(self.btn_start_all)
        
        wrapper.addWidget(bottom_bar)

    def _on_preset_clicked(self, preset_id: str):
        self.active_preset = preset_id
        for card in self.preset_cards:
            card.set_active(card.preset_id == preset_id)
            
    def _browse_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Selecionar Arquivos", "", "Vídeos (*.mp4 *.avi *.mkv *.dav *.mov);;Todos os arquivos (*.*)")
        if files:
            self._add_files_to_list(files)
            
    def _browse_input_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Selecionar Pasta")
        if folder:
            # Simple recursive search for known video extensions
            exts = ('.mp4', '.avi', '.mkv', '.dav', '.mov')
            files = []
            for root, _, filenames in os.walk(folder):
                for f in filenames:
                    if f.lower().endswith(exts):
                        files.append(os.path.join(root, f))
            self._add_files_to_list(files)
            
    def _add_files_to_list(self, files: list):
        for f in files:
            if f not in self.selected_files:
                self.selected_files.append(f)
                
                # Try get size
                size_mb = 0
                try:
                    size_mb = os.path.getsize(f) / (1024 * 1024)
                except: pass
                
                item_widget = FileListItem(f, size_mb)
                item_widget.remove_requested.connect(self._remove_file)
                
                list_item = QListWidgetItem()
                list_item.setSizeHint(item_widget.sizeHint())
                self.files_list_widget.addItem(list_item)
                self.files_list_widget.setItemWidget(list_item, item_widget)
                
        self._update_files_summary()
        
    def _remove_file(self, file_path: str):
        if file_path in self.selected_files:
            self.selected_files.remove(file_path)
            # Find and remove widget
            for i in range(self.files_list_widget.count()):
                item = self.files_list_widget.item(i)
                widget = self.files_list_widget.itemWidget(item)
                if widget and widget.file_path == file_path:
                    self.files_list_widget.takeItem(i)
                    break
            self._update_files_summary()
            
    def _clear_files(self):
        self.selected_files.clear()
        self.files_list_widget.clear()
        self._update_files_summary()
        
    def _update_files_summary(self):
        count = len(self.selected_files)
        self.files_count_label.setText(f"{count} arquivo(s) selecionado(s)")
        
        total_size = 0
        for f in self.selected_files:
            try: total_size += os.path.getsize(f)
            except: pass
            
        total_mb = total_size / (1024*1024)
        if total_mb > 1024:
            self.files_size_label.setText(f"Tamanho total: {(total_mb/1024):.2f} GB")
        else:
            self.files_size_label.setText(f"Tamanho total: {total_mb:.2f} MB")
            
        self.summary_labels["Arquivos"].setText(str(count))
            
    def _start_conversion_batch(self):
        """Start conversion process for all selected files"""
        if not self.selected_files:
            QMessageBox.warning(self, "Aviso", "Selecione arquivos primeiro.")
            return
            
        out_dir = self.output_selector.get_file()
        if not out_dir or not os.path.isdir(out_dir):
            QMessageBox.warning(self, "Aviso", "Pasta de saída inválida.")
            return
            
        fmt = self.combo_format.currentData()
        
        for input_path in self.selected_files:
            filename = Path(input_path).stem
            # Resolve collision
            out_file = Path(out_dir) / f"{filename}.{fmt}"
            counter = 1
            while out_file.exists():
                out_file = Path(out_dir) / f"{filename} ({counter}).{fmt}"
                counter += 1
                
            try:
                task_id = self._conversion_controller.create_and_queue_conversion(
                    input_path=input_path,
                    output_path=str(out_file),
                    output_format=fmt,
                    preset=self.active_preset,
                    fps=30,
                    resolution="original",
                    gpu_enabled=True,
                )
                
                self._add_to_visual_queue(task_id, out_file.name, f"{self.active_preset.upper()} • {fmt.upper()}")
                self.conversion_started.emit(task_id)
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Falha ao iniciar {filename}: {str(e)}")
                
        # Clear selection after enqueueing
        self._clear_files()
        
    def _add_to_visual_queue(self, task_id: str, filename: str, info_text: str):
        """Add a queue item widget"""
        item = QueueListItem(task_id, filename, info_text)
        item.cancel_requested.connect(self._on_cancel_requested)
        item.pause_requested.connect(self._on_pause_requested)
        
        self.queue_layout.addWidget(item)
        self._queue_widgets[task_id] = item
        
    def _on_cancel_requested(self, task_id: str):
        self._conversion_controller.cancel_conversion(task_id)
        
    def _on_pause_requested(self, task_id: str):
        pass
        
    def update_task_progress(self, task_id: str, progress: float) -> None:
        """Update specific task progress"""
        if task_id in self._queue_widgets:
            self._queue_widgets[task_id].update_progress(progress)

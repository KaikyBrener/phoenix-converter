"""Conversion page for PHOENIX Converter"""

import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QScrollArea, QMessageBox, QGridLayout, QPushButton,
    QComboBox, QListWidget, QListWidgetItem, QSizePolicy,
    QProgressBar, QFileDialog, QSplitter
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
        layout.setSpacing(10)

        # Added some layout improvements
        layout.addStretch()

        icon = QLabel("📥")
        icon.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-size: 48px; background: transparent; border: none;")
        icon.setAlignment(Qt.AlignCenter)

        title = QLabel("Arraste e solte seus arquivos aqui")
        title.setStyleSheet(
            f"color: {PremiumColors.TEXT_PRIMARY}; font-size: 16px; font-weight: bold; background: transparent; border: none;"
        )
        title.setAlignment(Qt.AlignCenter)

        subtitle = QLabel("ou clique nos botões acima para navegar")
        subtitle.setStyleSheet(
            f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 13px; background: transparent; border: none;"
        )
        subtitle.setAlignment(Qt.AlignCenter)

        layout.addWidget(icon)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        
        layout.addStretch()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            self.setStyleSheet(f"""
                QFrame {{
                    background-color: {PremiumColors.SURFACE};
                    border: 2px solid {PremiumColors.PRIMARY};
                    border-radius: 12px;
                }}
            """)
            event.accept()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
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

    def dropEvent(self, event):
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
        """Setup premium conversion page UI with 2 main areas (Main and Side Panel)"""
        # Import QSplitter inside method just to be safe if it's missing at the top
        from PySide6.QtWidgets import QSplitter
        
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # --- LEFT AREA (Área Principal) ---
        main_area = QWidget()
        main_area.setStyleSheet(f"background-color: {PremiumColors.BACKGROUND};")
        main_area_layout = QVBoxLayout(main_area)
        main_area_layout.setContentsMargins(30, 30, 30, 30)
        main_area_layout.setSpacing(20)
        
        # Header
        header_layout = QVBoxLayout()
        header_layout.setSpacing(4)
        title = QLabel("Conversão de Arquivos")
        title.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-size: 24px; font-weight: bold;")
        subtitle = QLabel("Adicione arquivos e gerencie sua fila de conversões.")
        subtitle.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 14px;")
        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        main_area_layout.addLayout(header_layout)
        
        # Splitter between drag&drop/files list and queue
        vertical_splitter = QSplitter(Qt.Vertical)
        vertical_splitter.setStyleSheet("QSplitter::handle { background: transparent; }")
        
        # Top part of splitter (Arquivos)
        files_widget = QWidget()
        files_vbox = QVBoxLayout(files_widget)
        files_vbox.setContentsMargins(0, 0, 0, 0)
        files_vbox.setSpacing(12)
        
        sec1_title = QLabel("ARQUIVOS")
        sec1_title.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-weight: bold; font-size: 12px; letter-spacing: 1px;")
        files_vbox.addWidget(sec1_title)
        
        files_frame = QFrame()
        files_frame.setStyleSheet(f"background-color: {PremiumColors.SURFACE}; border-radius: 12px;")
        files_layout = QHBoxLayout(files_frame)
        files_layout.setContentsMargins(15, 15, 15, 15)
        files_layout.setSpacing(15)
        
        # Left buttons
        buttons_layout = QVBoxLayout()
        btn_add_files = QPushButton("+ Adicionar Arquivos")
        btn_add_files.setStyleSheet(f"""
            QPushButton {{ background-color: {PremiumColors.PRIMARY}; color: white; border-radius: 6px; padding: 12px; font-weight: bold; font-size: 13px; }}
            QPushButton:hover {{ background-color: {PremiumColors.PRIMARY_DARK}; }}
        """)
        btn_add_files.clicked.connect(self._browse_files)

        btn_add_folder = QPushButton("+ Adicionar Pasta")
        btn_add_folder.setStyleSheet(f"""
            QPushButton {{ background-color: transparent; border: 1px solid {PremiumColors.BORDER}; color: {PremiumColors.TEXT_PRIMARY}; border-radius: 6px; padding: 12px; font-weight: bold; font-size: 13px; }}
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
            QListWidget {{ background-color: {PremiumColors.CARDS}; border: 1px solid {PremiumColors.BORDER}; border-radius: 8px; outline: none; }}
            QListWidget::item {{ border-bottom: 1px solid {PremiumColors.BORDER}; }}
        """)

        list_footer = QHBoxLayout()
        list_footer.setContentsMargins(0, 5, 0, 0)
        
        self.files_count_label = QLabel("0 selecionados")
        self.files_count_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 11px;")

        self.files_size_label = QLabel("0.00 MB")
        self.files_size_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 11px;")

        btn_clear_list = QPushButton("Limpar Tudo")
        btn_clear_list.setStyleSheet(f"""
            QPushButton {{ color: {PremiumColors.TEXT_SECONDARY}; border: none; background: transparent; font-size: 11px; text-decoration: underline; }}
            QPushButton:hover {{ color: {PremiumColors.PRIMARY}; }}
        """)
        btn_clear_list.setCursor(QCursor(Qt.PointingHandCursor))
        btn_clear_list.clicked.connect(self._clear_files)

        list_footer.addWidget(self.files_count_label)
        list_footer.addWidget(self.files_size_label)
        list_footer.addStretch()
        list_footer.addWidget(btn_clear_list)

        list_layout.addWidget(self.files_list_widget)
        list_layout.addLayout(list_footer)

        files_layout.addLayout(buttons_layout, stretch=1)
        files_layout.addWidget(self.dnd_area, stretch=2)
        files_layout.addLayout(list_layout, stretch=2)
        
        files_vbox.addWidget(files_frame)
        vertical_splitter.addWidget(files_widget)
        
        # Bottom part of splitter (Queue)
        queue_widget = QWidget()
        queue_vbox = QVBoxLayout(queue_widget)
        queue_vbox.setContentsMargins(0, 10, 0, 0)
        queue_vbox.setSpacing(12)
        
        queue_header = QHBoxLayout()
        fila_title = QLabel("FILA DE CONVERSÕES")
        fila_title.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-weight: bold; font-size: 12px; letter-spacing: 1px;")
        queue_header.addWidget(fila_title)
        queue_header.addStretch()

        btn_clear_queue = QPushButton("🗑 Limpar Fila")
        btn_clear_queue.setStyleSheet(f"""
            QPushButton {{ color: {PremiumColors.TEXT_SECONDARY}; border: none; background: transparent; font-size: 11px; text-decoration: underline; }}
            QPushButton:hover {{ color: {PremiumColors.PRIMARY}; }}
        """)
        btn_clear_queue.setCursor(QCursor(Qt.PointingHandCursor))
        btn_clear_queue.clicked.connect(self._clear_queue)
        queue_header.addWidget(btn_clear_queue)

        queue_vbox.addLayout(queue_header)

        self.queue_scroll = QScrollArea()
        self.queue_scroll.setWidgetResizable(True)
        self.queue_scroll.setStyleSheet(f"""
            QScrollArea {{ background-color: transparent; border: none; }}
            QScrollBar:vertical {{ background-color: {PremiumColors.BACKGROUND}; width: 8px; }}
        """)

        self.queue_container = QWidget()
        self.queue_container.setStyleSheet(f"background-color: {PremiumColors.SURFACE}; border-radius: 12px;")
        self.queue_layout = QVBoxLayout(self.queue_container)
        self.queue_layout.setAlignment(Qt.AlignTop)
        self.queue_layout.setSpacing(2)
        self.queue_layout.setContentsMargins(8, 8, 8, 8)
        self.queue_scroll.setWidget(self.queue_container)

        queue_vbox.addWidget(self.queue_scroll)
        vertical_splitter.addWidget(queue_widget)
        
        # Set initial proportions (40% files, 60% queue)
        vertical_splitter.setSizes([400, 600])
        main_area_layout.addWidget(vertical_splitter)
        
        # --- RIGHT AREA (Painel Lateral / Configurações) ---
        side_panel = QFrame()
        side_panel.setFixedWidth(320)
        side_panel.setStyleSheet(f"""
            QFrame {{
                background-color: {PremiumColors.SURFACE};
                border-left: 1px solid {PremiumColors.BORDER};
            }}
        """)
        side_layout = QVBoxLayout(side_panel)
        side_layout.setContentsMargins(25, 30, 25, 30)
        side_layout.setSpacing(25)
        
        panel_title = QLabel("Configurações")
        panel_title.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-size: 18px; font-weight: bold;")
        side_layout.addWidget(panel_title)
        
        # Scroll area inside panel
        panel_scroll = QScrollArea()
        panel_scroll.setWidgetResizable(True)
        panel_scroll.setStyleSheet("background: transparent; border: none;")
        panel_scroll_content = QWidget()
        panel_scroll_layout = QVBoxLayout(panel_scroll_content)
        panel_scroll_layout.setContentsMargins(0, 0, 0, 0)
        panel_scroll_layout.setSpacing(25)
        
        # Section 2: CONFIGURAÇÕES DE SAÍDA
        sec2_layout = QVBoxLayout()
        sec2_layout.setSpacing(12)
        sec2_title = QLabel("SAÍDA")
        sec2_title.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-weight: bold; font-size: 11px; letter-spacing: 1px;")
        sec2_layout.addWidget(sec2_title)

        lbl_fmt = QLabel("Formato")
        lbl_fmt.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 12px;")
        self.combo_format = QComboBox()
        for fmt in SUPPORTED_OUTPUT_FORMATS['video']:
            self.combo_format.addItem(f"{fmt.upper()}", fmt)
        self.combo_format.setStyleSheet(f"""
            QComboBox {{ background-color: {PremiumColors.CARDS}; border: 1px solid {PremiumColors.BORDER}; border-radius: 6px; padding: 10px; color: {PremiumColors.TEXT_PRIMARY}; font-weight: bold; }}
            QComboBox::drop-down {{ border: none; }}
        """)

        lbl_folder = QLabel("Pasta de Destino")
        lbl_folder.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 12px;")
        self.output_selector = FileSelector(directory_mode=True, parent=self)
        default_out = str(Path.home() / "Videos" / "PHOENIX Converter")
        os.makedirs(default_out, exist_ok=True)
        self.output_selector.set_file(default_out)

        sec2_layout.addWidget(lbl_fmt)
        sec2_layout.addWidget(self.combo_format)
        sec2_layout.addSpacing(5)
        sec2_layout.addWidget(lbl_folder)
        sec2_layout.addWidget(self.output_selector)
        
        panel_scroll_layout.addLayout(sec2_layout)
        
        # Separator
        sep1 = QFrame()
        sep1.setFixedHeight(1)
        sep1.setStyleSheet(f"background-color: {PremiumColors.BORDER};")
        panel_scroll_layout.addWidget(sep1)
        
        # Section 3: PREDEFINIÇÕES DE CONVERSÃO
        sec3_layout = QVBoxLayout()
        sec3_layout.setSpacing(10)
        sec3_title = QLabel("QUALIDADE")
        sec3_title.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-weight: bold; font-size: 11px; letter-spacing: 1px;")
        sec3_layout.addWidget(sec3_title)

        self.preset_cards = []
        presets_data = [
            ("medium", "HD", "Qualidade Média", "Equilíbrio entre tamanho e qualidade"),
            ("high", "HQ", "Qualidade Alta", "Melhor qualidade possível"),
            ("low", "📱", "Qualidade Baixa", "Priorizar tamanho do arquivo"),
            ("cctv", "🎥", "CFTV/Vigilância", "Otimizado para .dav"),
            ("custom", "⚙️", "Personalizado", "Configurações avançadas"),
        ]

        for pid, icon, title, sub in presets_data:
            card = PresetCard(pid, icon, title, sub)
            card.clicked.connect(self._on_preset_clicked)
            self.preset_cards.append(card)
            sec3_layout.addWidget(card)

        self._on_preset_clicked("medium")  # Default

        panel_scroll_layout.addLayout(sec3_layout)
        panel_scroll_layout.addStretch()
        
        panel_scroll.setWidget(panel_scroll_content)
        side_layout.addWidget(panel_scroll)
        
        # Bottom of Panel Lateral: Resumo + Progress + Button
        bottom_panel = QVBoxLayout()
        bottom_panel.setSpacing(15)
        
        # Resumo mockup labels
        self.summary_labels = {}
        self.summary_labels["Arquivos"] = QLabel("0")
        
        # Global Progress
        prog_header = QHBoxLayout()
        self.global_prog_label = QLabel("PROGRESSO GERAL")
        self.global_prog_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 10px; font-weight: bold;")
        self.global_pct_label = QLabel("0%")
        self.global_pct_label.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-size: 12px; font-weight: bold;")
        prog_header.addWidget(self.global_prog_label)
        prog_header.addStretch()
        prog_header.addWidget(self.global_pct_label)

        self.global_progress = QProgressBar()
        self.global_progress.setFixedHeight(6)
        self.global_progress.setTextVisible(False)
        self.global_progress.setStyleSheet(f"""
            QProgressBar {{ background-color: {PremiumColors.CARDS}; border: none; border-radius: 3px; }}
            QProgressBar::chunk {{ background-color: {PremiumColors.PRIMARY}; border-radius: 3px; }}
        """)
        
        bottom_panel.addLayout(prog_header)
        bottom_panel.addWidget(self.global_progress)
        
        # Start button
        self.btn_start_all = QPushButton("▶ Iniciar Conversão")
        self.btn_start_all.setFixedHeight(50)
        self.btn_start_all.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_start_all.setStyleSheet(f"""
            QPushButton {{ background-color: {PremiumColors.PRIMARY}; color: white; border: none; border-radius: 8px; font-weight: bold; font-size: 14px; }}
            QPushButton:hover {{ background-color: {PremiumColors.PRIMARY_DARK}; }}
            QPushButton:pressed {{ background-color: {PremiumColors.PRIMARY}; opacity: 0.8; }}
        """)
        self.btn_start_all.clicked.connect(self._start_conversion_batch)
        
        bottom_panel.addWidget(self.btn_start_all)
        side_layout.addLayout(bottom_panel)
        
        main_layout.addWidget(main_area, stretch=1)
        main_layout.addWidget(side_panel)

    def _on_preset_clicked(self, preset_id: str):
        self.active_preset = preset_id
        for card in self.preset_cards:
            card.set_active(card.preset_id == preset_id)

    def _browse_files(self):
        input_formats_list = SUPPORTED_INPUT_FORMATS['video'] + SUPPORTED_INPUT_FORMATS['audio']
        input_formats_filter = " ".join([f"*.{fmt}" for fmt in input_formats_list])
        input_video_filter = " ".join([f"*.{fmt}" for fmt in SUPPORTED_INPUT_FORMATS['video']])
        input_audio_filter = " ".join([f"*.{fmt}" for fmt in SUPPORTED_INPUT_FORMATS['audio']])

        filter_string = (
            f"Todos os Formatos Suportados ({input_formats_filter})|"
            f"{input_formats_filter};;Vídeos ({input_video_filter})|"
            f"{input_video_filter};;Áudio ({input_audio_filter})|"
            f"{input_audio_filter};;Todos os Arquivos (*.*)|*.*"
        )

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Selecionar Arquivos",
            "",
            filter_string
        )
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
                except Exception:
                    pass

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
            try:
                total_size += os.path.getsize(f)
            except Exception:
                pass

        total_mb = total_size / (1024 * 1024)
        if total_mb > 1024:
            self.files_size_label.setText(f"Tamanho total: {(total_mb / 1024):.2f} GB")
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

                self._add_to_visual_queue(
                    task_id,
                    out_file.name,
                    f"{self.active_preset.upper()} • {fmt.upper()}"
                )
                self.conversion_started.emit(task_id)
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Falha ao iniciar {filename}: {str(e)}")

        # Clear selection after enqueueing
        self._clear_files()

    def _clear_queue(self):
        """Remove all items from the visual queue (visual only, not canceling tasks)"""
        for task_id, widget in list(self._queue_widgets.items()):
            try:
                self.queue_layout.removeWidget(widget)
                widget.setParent(None)  # More reliable than deleteLater
                widget.deleteLater()
            except RuntimeError:
                pass  # Widget already deleted
        self._queue_widgets.clear()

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

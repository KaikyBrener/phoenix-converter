"""Settings page for PHOENIX Converter"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QScrollArea, QMessageBox
)
from PySide6.QtGui import QFont

from app.utils.constants import UIColors
from app.controllers.settings_controller import SettingsController
from app.ui.components.custom_button import CustomButton
from app.ui.components.custom_input import CustomInput
from app.models.settings_model import Settings


class SettingsPage(QWidget):
    """Settings page for application configuration"""
    
    def __init__(self, parent=None):
        """Initialize settings page"""
        super().__init__(parent)
        self._settings_controller = SettingsController()
        self._current_settings = None
        self._setup_ui()
        self._load_settings()
    
    def _setup_ui(self) -> None:
        """Setup settings page UI"""
        layout = QVBoxLayout()
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)
        
        # Title
        title = QLabel("⚙️ Configurações")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setStyleSheet(f"color: {UIColors.TEXT_PRIMARY.value};")
        layout.addWidget(title)
        
        # Scroll area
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
        scroll_layout.setSpacing(16)
        
        # Conversion settings frame
        conversion_frame = self._create_settings_frame("🎬 Conversão")
        conversion_layout = conversion_frame.layout()
        
        self.max_concurrent = CustomInput(
            "Máximo de Conversões Simultâneas",
            "number",
            min_value=1,
            max_value=8,
            parent=self
        )
        conversion_layout.addWidget(self.max_concurrent)
        
        self.auto_cleanup = CustomInput(
            "Limpeza Automática de Temporários",
            "select",
            ["Sim", "Não"],
            parent=self
        )
        conversion_layout.addWidget(self.auto_cleanup)
        
        self.gpu_enabled = CustomInput(
            "Habilitar Aceleração GPU",
            "select",
            ["Sim", "Não"],
            parent=self
        )
        conversion_layout.addWidget(self.gpu_enabled)
        
        self.preserve_metadata = CustomInput(
            "Preservar Metadados",
            "select",
            ["Sim", "Não"],
            parent=self
        )
        conversion_layout.addWidget(self.preserve_metadata)
        
        self.gpu_enabled.setToolTip("Vale para as próximas conversões adicionadas à fila.")

        scroll_layout.addWidget(conversion_frame)
        
        # UI settings frame
        ui_frame = self._create_settings_frame("🎨 Interface")
        ui_layout = ui_frame.layout()
        
        self.theme = CustomInput(
            "Tema",
            "select",
            ["dark", "light"],
            parent=self
        )
        ui_layout.addWidget(self.theme)
        
        self.language = CustomInput(
            "Idioma",
            "select",
            ["pt-BR", "en-US"],
            parent=self
        )
        ui_layout.addWidget(self.language)
        
        self.check_updates = CustomInput(
            "Verificar Atualizações",
            "select",
            ["Sim", "Não"],
            parent=self
        )
        ui_layout.addWidget(self.check_updates)
        
        scroll_layout.addWidget(ui_frame)
        
        # Log settings frame
        log_frame = self._create_settings_frame("📝 Logs")
        log_layout = log_frame.layout()
        
        self.log_level = CustomInput(
            "Nível de Log",
            "select",
            ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
            parent=self
        )
        log_layout.addWidget(self.log_level)
        
        scroll_layout.addWidget(log_frame)

        # Saved but not used by the app yet: shown greyed out instead of pretending.
        # (Concurrency is the fixed MAX_CONCURRENT_CONVERSIONS; temp cleanup always runs at
        # startup; FFmpeg is not told anything about metadata; there is one dark theme, in
        # Portuguese; the app makes no network calls; the log level is LOG_LEVEL.)
        for option in (self.max_concurrent, self.auto_cleanup, self.preserve_metadata,
                       self.theme, self.language, self.check_updates, self.log_level):
            self._mark_not_applied(option)
        
        scroll_layout.addStretch()
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)
        
        # Action buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.cancel_button = CustomButton("Cancelar", primary=False)
        self.cancel_button.clicked.connect(self._load_settings)
        button_layout.addWidget(self.cancel_button)
        
        self.save_button = CustomButton("Salvar", primary=True)
        self.save_button.clicked.connect(self._save_settings)
        button_layout.addWidget(self.save_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    @staticmethod
    def _mark_not_applied(option: CustomInput) -> None:
        option.setEnabled(False)
        option.label.setText(f"{option.label.text()} (ainda não disponível)")
        option.setToolTip("Esta opção ainda não é aplicada às conversões.")

    def _create_settings_frame(self, title: str) -> QFrame:
        """Create a settings section frame"""
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {UIColors.SURFACE.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 8px;
                padding: 16px;
            }}
        """)
        
        layout = QVBoxLayout(frame)
        layout.setSpacing(12)
        
        title_label = QLabel(title)
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(11)
        title_label.setFont(title_font)
        title_label.setStyleSheet(f"color: {UIColors.TEXT_PRIMARY.value};")
        layout.addWidget(title_label)
        
        return frame
    
    def _load_settings(self) -> None:
        """Load current settings"""
        try:
            self._current_settings = self._settings_controller.get_settings()
            
            self.max_concurrent.set_value(self._current_settings.max_concurrent_conversions)
            self.auto_cleanup.set_value("Sim" if self._current_settings.auto_cleanup else "Não")
            self.gpu_enabled.set_value("Sim" if self._current_settings.gpu_enabled else "Não")
            self.preserve_metadata.set_value("Sim" if self._current_settings.preserve_metadata else "Não")
            self.theme.set_value(self._current_settings.theme)
            self.language.set_value(self._current_settings.language)
            self.check_updates.set_value("Sim" if self._current_settings.check_updates else "Não")
            self.log_level.set_value(self._current_settings.log_level)
        
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao carregar configurações: {str(e)}")
    
    def _save_settings(self) -> None:
        """Save settings changes"""
        try:
            settings = Settings(
                max_concurrent_conversions=int(self.max_concurrent.get_value()),
                auto_cleanup=self.auto_cleanup.get_value() == "Sim",
                gpu_enabled=self.gpu_enabled.get_value() == "Sim",
                preserve_metadata=self.preserve_metadata.get_value() == "Sim",
                theme=self.theme.get_value(),
                language=self.language.get_value(),
                check_updates=self.check_updates.get_value() == "Sim",
                log_level=self.log_level.get_value(),
            )
            
            if self._settings_controller.save_settings(settings):
                QMessageBox.information(self, "Sucesso", "Configurações salvas com sucesso")
            else:
                QMessageBox.warning(self, "Aviso", "Erro ao salvar configurações")
        
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao salvar configurações: {str(e)}")

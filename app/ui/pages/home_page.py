"""Home page for PHOENIX Converter"""

from typing import Callable, Optional

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout, QGridLayout, QFrame
from PySide6.QtCore import Qt

from app.ui.themes.theme_manager import PremiumColors
from app.controllers.dashboard_controller import DashboardController
from app.services.state_manager import ConversionStateManager
from app.ui.components.custom_button import CustomButton
from app.utils.file_utils import format_file_size


class HomePage(QWidget):
    """Home page of the application - quick overview and shortcuts"""

    def __init__(self, parent=None, navigate_callback: Optional[Callable[[int], None]] = None):
        """Initialize home page

        navigate_callback: optional callable(page_index) used by the quick
        action buttons to switch pages (wired by MainWindow).
        """
        super().__init__(parent)
        self._dashboard_controller = DashboardController()
        self._navigate_callback = navigate_callback
        self._setup_ui()
        self._load_statistics()

        # Keep the stats in sync as conversions finish, instead of only
        # reflecting whatever existed when the page was first created.
        self._state_manager = ConversionStateManager()
        self._state_manager.job_completed.connect(lambda *_: self._load_statistics())
        self._state_manager.job_failed.connect(lambda *_: self._load_statistics())

    def _setup_ui(self) -> None:
        """Setup home page UI"""
        layout = QVBoxLayout()
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        # Header
        title = QLabel("Painel Inicial")
        title.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-size: 24px; font-weight: bold;")
        layout.addWidget(title)

        subtitle = QLabel("Visão geral das suas conversões")
        subtitle.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 12px;")
        layout.addWidget(subtitle)

        # Statistics
        stats_frame = QFrame()
        stats_layout = QGridLayout(stats_frame)
        stats_layout.setSpacing(16)
        stats_layout.setContentsMargins(16, 16, 16, 16)

        # Stat boxes - all backed by real data from ConversionRepository
        self.total_conversions_box = self._create_stat_box("Conversões Totais", "0")
        self.completed_box = self._create_stat_box("Completadas", "0")
        self.failed_box = self._create_stat_box("Falhas", "0")
        self.success_rate_box = self._create_stat_box("Taxa de Sucesso", "0%")
        self.total_saved_box = self._create_stat_box("Tamanho Total (Saída)", "0 B")

        stats_layout.addWidget(self.total_conversions_box, 0, 0)
        stats_layout.addWidget(self.completed_box, 0, 1)
        stats_layout.addWidget(self.failed_box, 0, 2)
        stats_layout.addWidget(self.success_rate_box, 0, 3)
        stats_layout.addWidget(self.total_saved_box, 0, 4)

        layout.addWidget(stats_frame)

        # Quick actions - real shortcuts into the app instead of decorative buttons
        actions_frame = QFrame()
        actions_layout = QVBoxLayout(actions_frame)
        actions_layout.setContentsMargins(16, 16, 16, 16)
        actions_layout.setSpacing(12)

        actions_title = QLabel("Ações Rápidas")
        actions_title.setStyleSheet(f"color: {PremiumColors.TEXT_PRIMARY}; font-size: 14px; font-weight: bold;")
        actions_layout.addWidget(actions_title)

        buttons_row = QHBoxLayout()
        buttons_row.setSpacing(12)

        new_conversion_btn = CustomButton("🎬  Nova Conversão", primary=True)
        new_conversion_btn.clicked.connect(lambda: self._navigate(1))
        buttons_row.addWidget(new_conversion_btn)

        history_btn = CustomButton("📊  Ver Histórico", primary=False)
        history_btn.clicked.connect(lambda: self._navigate(2))
        buttons_row.addWidget(history_btn)

        settings_btn = CustomButton("⚙️  Configurações", primary=False)
        settings_btn.clicked.connect(lambda: self._navigate(3))
        buttons_row.addWidget(settings_btn)

        buttons_row.addStretch()
        actions_layout.addLayout(buttons_row)

        layout.addWidget(actions_frame)

        layout.addStretch()

        self.setLayout(layout)

    def _create_stat_box(self, title: str, value: str) -> QFrame:
        """Create a statistics box"""
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {PremiumColors.SURFACE};
                border: 1px solid {PremiumColors.BORDER};
                border-radius: 8px;
            }}
            QFrame:hover {{
                border: 1px solid {PremiumColors.PRIMARY};
            }}
        """)

        box_layout = QVBoxLayout(frame)
        box_layout.setSpacing(6)
        box_layout.setContentsMargins(14, 14, 14, 14)

        title_label = QLabel(title)
        title_label.setWordWrap(True)
        title_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 10px; font-weight: bold;")
        box_layout.addWidget(title_label)

        value_label = QLabel(value)
        value_label.setStyleSheet(f"color: {PremiumColors.PRIMARY}; font-size: 20px; font-weight: bold;")
        box_layout.addWidget(value_label)

        frame.value_label = value_label
        return frame

    def _navigate(self, page_index: int) -> None:
        """Switch to another page via the callback provided by MainWindow"""
        if self._navigate_callback:
            self._navigate_callback(page_index)

    def _load_statistics(self) -> None:
        """Load and display statistics"""
        try:
            stats = self._dashboard_controller.get_statistics()

            self.total_conversions_box.value_label.setText(str(stats.get('total_conversions', 0)))
            self.completed_box.value_label.setText(str(stats.get('completed', 0)))
            self.failed_box.value_label.setText(str(stats.get('failed', 0)))
            self.success_rate_box.value_label.setText(f"{stats.get('success_rate', 0):.1f}%")

            total_size = stats.get('total_output_size', 0)
            self.total_saved_box.value_label.setText(format_file_size(total_size))

        except Exception as e:
            pass

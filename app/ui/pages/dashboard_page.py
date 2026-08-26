"""Dashboard page for PHOENIX Converter"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QTableWidget, QTableWidgetItem, QHeaderView, QPushButton
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor
from datetime import datetime
import subprocess
import os

from app.utils.constants import UIColors
from app.controllers.dashboard_controller import DashboardController
from app.services.state_manager import ConversionStateManager
from app.ui.components.custom_button import CustomButton
from app.utils.file_utils import format_file_size


class DashboardPage(QWidget):
    """Dashboard page showing conversion history"""

    def __init__(self, parent=None):
        """Initialize dashboard page"""
        super().__init__(parent)
        self._dashboard_controller = DashboardController()
        self._setup_ui()
        self._load_history()

        # Keep the history table in sync with conversions as they finish,
        # instead of only reflecting whatever existed at page construction time.
        self._state_manager = ConversionStateManager()
        self._state_manager.job_completed.connect(lambda *_: self._load_history())
        self._state_manager.job_failed.connect(lambda *_: self._load_history())

    def _setup_ui(self) -> None:
        """Setup dashboard page UI"""
        layout = QVBoxLayout()
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        # Title
        title = QLabel("Histórico de Conversões")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setStyleSheet(f"color: {UIColors.TEXT_PRIMARY.value};")
        layout.addWidget(title)

        # Controls
        control_layout = QHBoxLayout()
        control_layout.addStretch()

        self.refresh_button = CustomButton("Atualizar", primary=False)
        self.refresh_button.clicked.connect(self._load_history)
        control_layout.addWidget(self.refresh_button)

        layout.addLayout(control_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Arquivo de Entrada",
            "Arquivo de Saída",
            "Estado",
            "Progresso",
            "Tamanho (Saída)",
            "Data",
            "Duração",
            "Abrir"
        ])

        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {UIColors.SURFACE.value};
                color: {UIColors.TEXT_PRIMARY.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 6px;
                gridline-color: {UIColors.BORDER.value};
            }}
            QTableWidget::item {{
                padding: 6px;
            }}
            QHeaderView::section {{
                background-color: {UIColors.SURFACE_LIGHT.value};
                color: {UIColors.TEXT_PRIMARY.value};
                padding: 6px;
                border: none;
            }}
        """)

        layout.addWidget(self.table)

        self.setLayout(layout)

    def _load_history(self) -> None:
        """Load conversion history"""
        try:
            conversions = self._dashboard_controller.get_conversion_history(
                days=30,
                limit=100
            )

            self.table.setRowCount(len(conversions))

            for row, conversion in enumerate(conversions):
                # Input file
                input_item = QTableWidgetItem(
                    conversion.get('input_path', '').split('/')[-1]
                )
                input_item.setForeground(QColor(UIColors.TEXT_PRIMARY.value))
                self.table.setItem(row, 0, input_item)

                # Output file
                output_item = QTableWidgetItem(
                    conversion.get('output_path', '').split('/')[-1]
                )
                output_item.setForeground(QColor(UIColors.TEXT_PRIMARY.value))
                self.table.setItem(row, 1, output_item)

                # State
                state_item = QTableWidgetItem(
                    conversion.get('state', 'unknown').upper()
                )
                state_item.setForeground(QColor(UIColors.TEXT_PRIMARY.value))
                self.table.setItem(row, 2, state_item)

                # Progress
                progress = conversion.get('progress', 0)
                progress_item = QTableWidgetItem(f"{progress:.1f}%")
                progress_item.setForeground(QColor(UIColors.TEXT_PRIMARY.value))
                self.table.setItem(row, 3, progress_item)

                # Output size
                size = conversion.get('file_size_output', 0)
                size_item = QTableWidgetItem(format_file_size(size))
                size_item.setForeground(QColor(UIColors.TEXT_PRIMARY.value))
                self.table.setItem(row, 4, size_item)

                # Date
                created_at = conversion.get('created_at', '')
                date_str = created_at[:10] if created_at else ''
                date_item = QTableWidgetItem(date_str)
                date_item.setForeground(QColor(UIColors.TEXT_PRIMARY.value))
                self.table.setItem(row, 5, date_item)

                # Duration
                duration = conversion.get('duration_seconds', 0)
                if duration:
                    minutes, seconds = divmod(int(duration), 60)
                    duration_str = f"{minutes}m {seconds}s"
                else:
                    duration_str = "--"
                duration_item = QTableWidgetItem(duration_str)
                duration_item.setForeground(QColor(UIColors.TEXT_PRIMARY.value))
                self.table.setItem(row, 6, duration_item)

                # Col 7 — "Abrir no Explorer" button
                output_path = conversion.get("output_path", "")
                btn_open = QPushButton("📂")
                btn_open.setMaximumWidth(60)
                btn_open.setMinimumHeight(28)
                btn_open.setToolTip("Abrir no Explorer")
                btn_open.setStyleSheet(
                    "QPushButton { background: transparent; border: none;"
                    " color: #A0A4AE; font-size: 13px; cursor: pointer; font-weight: bold; }"
                    " QPushButton:hover { color: #FF8A00; background-color: rgba(255,138,0,0.1); border-radius: 4px; }"
                )
                btn_open.setToolTip(output_path)
                # capture output_path in closure
                btn_open.clicked.connect(
                    lambda _checked, p=output_path: self._open_in_explorer(p)
                )
                self.table.setCellWidget(row, 7, btn_open)

        except Exception as e:
            pass

    def _open_in_explorer(self, file_path: str) -> None:
        """Open Windows Explorer and select the given file."""
        if not file_path or not isinstance(file_path, str):
            return
        try:
            if os.path.exists(file_path):
                # Select the exact file in Explorer - use raw string to avoid path issues
                subprocess.Popen(
                    ["explorer", rf"/select,{os.path.abspath(file_path)}"],
                    creationflags=subprocess.CREATE_NO_WINDOW
                    if hasattr(subprocess, "CREATE_NO_WINDOW") else 0,
                )
            else:
                parent_dir = os.path.dirname(file_path)
                if parent_dir and os.path.isdir(parent_dir):
                    # File doesn't exist yet — open the parent folder
                    subprocess.Popen(
                        ["explorer", os.path.abspath(parent_dir)],
                        creationflags=subprocess.CREATE_NO_WINDOW
                        if hasattr(subprocess, "CREATE_NO_WINDOW") else 0,
                    )
        except (OSError, ValueError):
            pass  # Invalid path or permission issue

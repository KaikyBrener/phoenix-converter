"""File selector component - Modern UI with multi-format support"""

from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QFileDialog,
    QApplication
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap, QFont, QColor

from app.utils.constants import UIColors


class FileSelector(QWidget):
    """File selector widget with modern UI"""

    def __init__(
        self,
        file_filter: str = "All Files (*.*)",
        save_mode: bool = False,
        directory_mode: bool = False,
        parent=None
    ):
        # Backward compatibility: old calls used FileSelector(filter, parent)
        if parent is None and isinstance(save_mode, QWidget):
            parent = save_mode
            save_mode = False

        super().__init__(parent)

        self._file_filter = file_filter
        self._selected_file = ""
        self._save_mode = bool(save_mode)
        self._directory_mode = bool(directory_mode)

        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Input field with better styling
        self.path_input = QLineEdit()
        self.path_input.setReadOnly(True)
        self.path_input.setPlaceholderText(
            "Selecione uma pasta..." if self._directory_mode else "Selecione um arquivo..."
        )
        self.path_input.setMinimumHeight(36)
        
        # Modern styling for input
        self.path_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {UIColors.SURFACE_LIGHT.value};
                color: {UIColors.TEXT_PRIMARY.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 6px;
                padding: 6px 12px;
                font-size: 11px;
                font-family: 'Segoe UI', 'Roboto', sans-serif;
            }}
            QLineEdit:focus {{
                border: 2px solid {UIColors.PRIMARY.value};
                background-color: {UIColors.SURFACE.value};
            }}
        """)
        layout.addWidget(self.path_input)

        # Browse button with modern styling
        self.browse_button = QPushButton("📁 Procurar")
        if self._directory_mode:
            self.browse_button.setText("📁 Procurar Pasta")
        self.browse_button.setMinimumHeight(36)
        self.browse_button.setMaximumWidth(120)
        self.browse_button.setCursor(Qt.PointingHandCursor)
        
        # Modern button styling inspired by Format Factory
        self.browse_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {UIColors.PRIMARY.value};
                color: white;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
                font-size: 11px;
                font-weight: bold;
                font-family: 'Segoe UI', 'Roboto', sans-serif;
            }}
            QPushButton:hover {{
                background-color: {UIColors.PRIMARY_DARK.value};
            }}
            QPushButton:pressed {{
                background-color: #994c00;
            }}
        """)
        
        self.browse_button.clicked.connect(self._browse_file)
        layout.addWidget(self.browse_button)

        self.setLayout(layout)

    def _browse_file(self) -> None:
        """Open file browser with improved filtering"""

        if self._directory_mode:
            # Use the native OS folder picker (Windows Explorer style, etc.)
            # instead of Qt's built-in non-native dialog, which rendered as a
            # plain black/unstyled window. ShowDirsOnly keeps it focused on
            # directories only, matching the previous behavior.
            file_path = QFileDialog.getExistingDirectory(
                self,
                "Selecionar Pasta",
                "",
                QFileDialog.ShowDirsOnly
            )
        elif self._save_mode:
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salvar arquivo",
                "",
                self._file_filter,
                options=QFileDialog.DontUseNativeDialog
            )
        else:
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "Selecionar arquivo",
                "",
                self._file_filter,
                options=QFileDialog.DontUseNativeDialog
            )

        if file_path:
            self.set_file(file_path)

    def set_file(self, path: str) -> None:
        """Set selected file with validation"""
        self._selected_file = path
        # Show only filename in display, full path in tooltip
        import os
        display_name = os.path.basename(path) if path else ""
        self.path_input.setText(display_name)
        self.path_input.setToolTip(path)

    def get_file(self) -> str:
        """Get selected file path"""
        return self._selected_file

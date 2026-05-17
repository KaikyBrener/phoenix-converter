"""File selector component"""

from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QFileDialog
)


class FileSelector(QWidget):
    """File selector widget"""

    def __init__(
        self,
        file_filter: str = "All Files (*.*)",
        save_mode: bool = False,
        parent=None
    ):
        super().__init__(parent)

        self._file_filter = file_filter
        self._selected_file = ""
        self._save_mode = save_mode

        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)

        # Campo de texto
        self.path_input = QLineEdit()
        self.path_input.setReadOnly(True)
        self.path_input.setPlaceholderText("Selecione um arquivo...")
        layout.addWidget(self.path_input)

        # Botão
        self.browse_button = QPushButton("Procurar")
        self.browse_button.setMaximumWidth(100)
        self.browse_button.clicked.connect(self._browse_file)
        layout.addWidget(self.browse_button)

        self.setLayout(layout)

    def _browse_file(self) -> None:
        """Open file browser"""

        if self._save_mode:

            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salvar arquivo",
                "",
                self._file_filter
            )

        else:

            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "Selecione um arquivo",
                "",
                self._file_filter
            )

        if file_path:
            self.set_file(file_path)

    def set_file(self, path: str) -> None:
        """Set selected file"""

        self._selected_file = path
        self.path_input.setText(path)

    def get_file(self) -> str:
        """Get selected file path"""

        return self._selected_file
"""File selector component"""

from PySide6.QtWidgets import QWidget, QHBoxLayout, QLineEdit, QPushButton, QFileDialog
from PySide6.QtCore import Qt, Signal
from pathlib import Path


class FileSelector(QWidget):
    """File selector widget"""
    
    file_selected = Signal(str)  # file path
    
    def __init__(self, file_filter: str = "All Files (*.*)", parent=None):
        """Initialize file selector"""
        super().__init__(parent)
        self._file_filter = file_filter
        self._selected_file = ""
        
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # File path input
        self.path_input = QLineEdit()
        self.path_input.setReadOnly(True)
        self.path_input.setPlaceholderText("Selecione um arquivo...")
        layout.addWidget(self.path_input)
        
        # Browse button
        self.browse_button = QPushButton("Procurar")
        self.browse_button.setMaximumWidth(100)
        self.browse_button.clicked.connect(self._browse_file)
        layout.addWidget(self.browse_button)
        
        self.setLayout(layout)
    
    def _browse_file(self) -> None:
        """Open file browser"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Selecione um arquivo",
            str(Path.home()),
            self._file_filter
        )
        
        if file_path:
            self.set_file(file_path)
            self.file_selected.emit(file_path)
    
    def set_file(self, path: str) -> None:
        """Set selected file"""
        self._selected_file = path
        self.path_input.setText(Path(path).name)
    
    def get_file(self) -> str:
        """Get selected file path"""
        return self._selected_file

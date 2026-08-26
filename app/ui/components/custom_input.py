"""Custom input component"""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QSpinBox, QComboBox, QDoubleSpinBox
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt
from typing import Union, List

from app.utils.constants import UIColors


class CustomInput(QWidget):
    """Custom input widget with label"""
    
    def __init__(
        self,
        label: str,
        input_type: str = "text",
        options: List[str] = None,
        min_value: int = 0,
        max_value: int = 100,
        parent=None
    ):
        """Initialize custom input"""
        super().__init__(parent)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        
        # Label
        self.label = QLabel(label)
        label_font = QFont()
        label_font.setPointSize(9)
        label_font.setBold(True)
        self.label.setFont(label_font)
        self.label.setStyleSheet(f"color: {UIColors.TEXT_PRIMARY.value};")
        layout.addWidget(self.label)
        
        # Input widget
        if input_type == "text":
            self.input = QLineEdit()
            self.input.setPlaceholderText("Digite um valor...")
        elif input_type == "number":
            self.input = QSpinBox()
            self.input.setMinimum(min_value)
            self.input.setMaximum(max_value)
        elif input_type == "decimal":
            self.input = QDoubleSpinBox()
            self.input.setMinimum(min_value)
            self.input.setMaximum(max_value)
        elif input_type == "select" and options:
            self.input = QComboBox()
            self.input.addItems(options)
        else:
            self.input = QLineEdit()
        
        # Set minimum height for consistency
        self.input.setMinimumHeight(42)
        
        # Apply styling
        if hasattr(self.input, 'setStyleSheet'):
            self.input.setStyleSheet(f"""
                background-color: {UIColors.SURFACE_LIGHT.value};
                color: {UIColors.TEXT_PRIMARY.value};
                border: 1px solid {UIColors.BORDER.value};
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 11px;
                selection-background-color: {UIColors.PRIMARY.value};
            """)
        
        layout.addWidget(self.input)
        self.setLayout(layout)
    
    def get_value(self) -> str:
        """Get input value"""
        if hasattr(self.input, 'value'):
            return str(self.input.value())
        elif hasattr(self.input, 'currentText'):
            return self.input.currentText()
        else:
            return self.input.text()
    
    def set_value(self, value: Union[str, int, float]) -> None:
        """Set input value"""
        if hasattr(self.input, 'setValue'):
            self.input.setValue(int(value) if isinstance(value, (int, float)) else 0)
        elif hasattr(self.input, 'setCurrentText'):
            self.input.setCurrentText(str(value))
        else:
            self.input.setText(str(value))

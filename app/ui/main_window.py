"""Main window for PHOENIX Converter"""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QFrame, QPushButton, QLabel, QStackedWidget
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QFont

from app.utils.constants import (
    UIColors, SIDEBAR_WIDTH, DEFAULT_WINDOW_WIDTH,
    DEFAULT_WINDOW_HEIGHT, ICON_SIZE_LARGE
)
from app.ui.themes.theme_manager import ThemeManager
from app.ui.pages.home_page import HomePage
from app.ui.pages.conversion_page import ConversionPage
from app.ui.pages.dashboard_page import DashboardPage
from app.ui.pages.settings_page import SettingsPage
from app.services.logging_service import LoggingService
from app.workers.queue_worker import QueueWorker


class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        """Initialize main window"""
        super().__init__()
        self._logger = LoggingService.get_logger()
        self._theme_manager = ThemeManager()
        self._queue_worker = None
        
        self.setWindowTitle("PHOENIX Converter")
        self.setGeometry(100, 100, DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT)
        self.setMinimumSize(1000, 700)
        
        # Apply theme
        self._theme_manager.apply_theme(self._get_app())
        
        self._setup_ui()
        self._start_queue_worker()
        self._logger.info("Application started")
    
    def _get_app(self):
        """Get QApplication instance"""
        from PySide6.QtWidgets import QApplication
        return QApplication.instance()
    
    def _setup_ui(self) -> None:
        """Setup main window UI"""
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Sidebar
        sidebar = self._create_sidebar()
        main_layout.addWidget(sidebar, 0)
        
        # Pages
        self.pages_widget = QStackedWidget()
        self.home_page = HomePage()
        self.conversion_page = ConversionPage()
        self.dashboard_page = DashboardPage()
        self.settings_page = SettingsPage()
        
        self.pages_widget.addWidget(self.home_page)      # 0
        self.pages_widget.addWidget(self.conversion_page) # 1
        self.pages_widget.addWidget(self.dashboard_page)  # 2
        self.pages_widget.addWidget(self.settings_page)   # 3
        
        main_layout.addWidget(self.pages_widget, 1)
        
        # Connect signals
        self.conversion_page.conversion_started.connect(self._on_conversion_started)
    
    def _start_queue_worker(self) -> None:
        """Start the queue worker thread"""
        if self._queue_worker is None:
            self._queue_worker = QueueWorker()
            self._queue_worker.task_started.connect(self._on_task_started)
            self._queue_worker.task_progress.connect(self._on_task_progress)
            self._queue_worker.task_finished.connect(self._on_task_finished)
            self._queue_worker.start()
    
    def _create_sidebar(self) -> QFrame:
        """Create sidebar navigation"""
        sidebar = QFrame()
        sidebar.setFixedWidth(SIDEBAR_WIDTH)
        sidebar.setStyleSheet(f"""
            QFrame {{
                background-color: {UIColors.SURFACE.value};
                border-right: 1px solid {UIColors.BORDER.value};
            }}
        """)
        
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        
        # Logo/Title
        logo_label = QLabel("PHOENIX")
        logo_font = QFont()
        logo_font.setPointSize(16)
        logo_font.setBold(True)
        logo_label.setFont(logo_font)
        logo_label.setStyleSheet(f"color: {UIColors.PRIMARY.value};")
        layout.addWidget(logo_label)
        
        version_label = QLabel("v1.0.0")
        version_label.setStyleSheet(f"color: {UIColors.TEXT_SECONDARY.value}; font-size: 9px;")
        layout.addWidget(version_label)
        
        # Separator
        separator = QFrame()
        separator.setFixedHeight(1)
        separator.setStyleSheet(f"background-color: {UIColors.BORDER.value};")
        layout.addWidget(separator)
        
        # Navigation buttons
        buttons_data = [
            ("🏠 Início", 0),
            ("🎬 Converter", 1),
            ("📊 Histórico", 2),
            ("⚙️ Configurações", 3),
        ]
        
        self.nav_buttons = []
        
        for button_text, page_index in buttons_data:
            btn = self._create_nav_button(button_text, page_index)
            self.nav_buttons.append((btn, page_index))
            layout.addWidget(btn)
        
        # Set first button as active
        self._set_active_button(0)
        
        layout.addStretch()
        
        # Exit button
        exit_button = self._create_nav_button("🚪 Sair", -1)
        exit_button.clicked.connect(self.close)
        layout.addWidget(exit_button)
        
        return sidebar
    
    def _create_nav_button(self, text: str, page_index: int) -> QPushButton:
        """Create navigation button"""
        btn = QPushButton(text)
        btn.setMinimumHeight(40)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {UIColors.TEXT_SECONDARY.value};
                border: none;
                border-radius: 6px;
                padding: 8px 12px;
                text-align: left;
                font-size: 11px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {UIColors.SURFACE_LIGHT.value};
            }}
        """)
        
        if page_index >= 0:
            btn.clicked.connect(lambda: self._show_page(page_index))
        
        return btn
    
    def _show_page(self, page_index: int) -> None:
        """Show specific page"""
        self.pages_widget.setCurrentIndex(page_index)
        self._set_active_button(page_index)
    
    def _set_active_button(self, page_index: int) -> None:
        """Set active navigation button"""
        for btn, index in self.nav_buttons:
            if index == page_index:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {UIColors.PRIMARY.value};
                        color: white;
                        border: none;
                        border-radius: 6px;
                        padding: 8px 12px;
                        text-align: left;
                        font-size: 11px;
                        font-weight: bold;
                    }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: transparent;
                        color: {UIColors.TEXT_SECONDARY.value};
                        border: none;
                        border-radius: 6px;
                        padding: 8px 12px;
                        text-align: left;
                        font-size: 11px;
                        font-weight: bold;
                    }}
                    QPushButton:hover {{
                        background-color: {UIColors.SURFACE_LIGHT.value};
                    }}
                """)
    
    def _on_conversion_started(self, task_id: str) -> None:
        """Handle conversion started signal"""
        self._logger.info(f"Conversion started: {task_id}")
        self.conversion_page.update_status("Na fila")
    
    def _on_task_started(self, task_id: str) -> None:
        """Handle task started in worker"""
        self._logger.info(f"Task processing: {task_id}")
        self.conversion_page.update_status("Convertendo...")
    
    def _on_task_progress(self, task_id: str, progress: float) -> None:
        """Handle task progress updates"""
        self.conversion_page.update_progress(progress)
    
    def _on_task_finished(self, task_id: str, success: bool, message: str) -> None:
        """Handle task completion"""
        if success:
            self.conversion_page.update_status("Finalizado")
        else:
            self.conversion_page.update_status(f"Erro: {message}")
        self._logger.info(f"Task finished {task_id}: {message}")

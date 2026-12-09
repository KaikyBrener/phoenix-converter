"""Main window for PHOENIX Converter"""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QFrame, QPushButton, QLabel, QStackedWidget, QMessageBox
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QFont

from app import __version__
from app.utils.constants import (
    SIDEBAR_WIDTH, DEFAULT_WINDOW_WIDTH,
    DEFAULT_WINDOW_HEIGHT, ICON_SIZE_LARGE
)
from app.ui.themes.theme_manager import ThemeManager, PremiumColors
from app.ui.pages.home_page import HomePage
from app.ui.pages.conversion_page import ConversionPage
from app.ui.pages.dashboard_page import DashboardPage
from app.ui.pages.settings_page import SettingsPage
from app.services.logging_service import LoggingService
from app.workers.queue_worker import QueueWorker
from app.services.state_manager import ConversionStateManager
from app.services.notification_service import NotificationService
from app.ui.components.system_monitor import SystemMonitor
from app.utils.process_utils import kill_child_ffmpeg_processes


class MainWindow(QMainWindow):
    """Main application window"""

    # How long closing waits for the cancelled workers (and their FFmpeg) to end
    SHUTDOWN_TIMEOUT_MS = 10000
    
    def __init__(self):
        """Initialize main window"""
        super().__init__()
        self._logger = LoggingService.get_logger()
        self._theme_manager = ThemeManager()
        self._queue_worker = None
        self._shut_down = False
        
        self.setWindowTitle("PHOENIX Converter")
        self.setGeometry(100, 100, DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT)
        self.setMinimumSize(1000, 700)
        
        # Apply theme
        self._theme_manager.apply_theme(self._get_app())
        
        # Initialize services
        self._notification_service = NotificationService()
        self._notification_service.initialize(self)
        self._state_manager = ConversionStateManager()
        
        self._setup_ui()
        self._start_queue_worker()
        
        # Connect to State Manager instead of Worker
        self._state_manager.progress_updated.connect(self._on_task_progress)
        self._state_manager.state_changed.connect(self._on_state_changed)
        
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
        """Start the queue worker thread (Scheduler)"""
        if self._queue_worker is None:
            self._queue_worker = QueueWorker()
            self._queue_worker.start()
    
    def closeEvent(self, event) -> None:
        """Closing the window (X or "Sair") with work left asks first, then stops it cleanly"""
        if not self._shut_down and self._state_manager.has_unfinished_tasks():
            answer = QMessageBox.question(
                self,
                "Sair do PHOENIX Converter",
                "Há conversões em andamento ou na fila.\n\n"
                "Deseja cancelá-las e sair? Os arquivos incompletos serão apagados.",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                event.ignore()
                return
        self.shutdown()
        super().closeEvent(event)

    def shutdown(self) -> None:
        """Stop taking work, cancel what is left, wait for the workers, leave no FFmpeg behind"""
        if self._shut_down:
            return
        self._shut_down = True
        # Cancelling updates the history of each task to "cancelled" (never left "processing")
        self._state_manager.shutdown()
        if self._queue_worker is not None:
            self._queue_worker.stop(self.SHUTDOWN_TIMEOUT_MS)
        killed = kill_child_ffmpeg_processes()
        if killed:
            self._logger.warning(f"{killed} processo(s) FFmpeg encerrado(s) à força no fechamento")
        self._logger.info("Application closed")

    def _create_sidebar(self) -> QFrame:
        """Create sidebar navigation"""
        sidebar = QFrame()
        sidebar.setFixedWidth(SIDEBAR_WIDTH)
        sidebar.setStyleSheet(f"""
            QFrame {{
                background-color: {PremiumColors.SURFACE};
                border-right: 1px solid {PremiumColors.BORDER};
                border-radius: 0px;
            }}
        """)
        
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 20, 16, 16)
        layout.setSpacing(12)
        
        # Logo/Title
        logo_label = QLabel("🎬 PHOENIX")
        logo_font = QFont()
        logo_font.setPointSize(14)
        logo_font.setBold(True)
        logo_label.setFont(logo_font)
        logo_label.setStyleSheet(f"color: {PremiumColors.PRIMARY};")
        layout.addWidget(logo_label)
        
        version_label = QLabel(f"v{__version__} Pro")
        version_label.setStyleSheet(f"color: {PremiumColors.TEXT_SECONDARY}; font-size: 10px; font-weight: bold;")
        layout.addWidget(version_label)
        
        # Separator
        separator = QFrame()
        separator.setFixedHeight(1)
        separator.setStyleSheet(f"background-color: {PremiumColors.BORDER};")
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
        
        # Add System Monitor (psutil)
        self.system_monitor = SystemMonitor()
        layout.addWidget(self.system_monitor)
        layout.addSpacing(10)
        
        # Exit button
        exit_button = self._create_nav_button("🚪 Sair", -1)
        exit_button.clicked.connect(self.close)
        layout.addWidget(exit_button)
        
        return sidebar
    
    def _create_nav_button(self, text: str, page_index: int) -> QPushButton:
        """Create navigation button"""
        btn = QPushButton(text)
        btn.setMinimumHeight(44)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {PremiumColors.TEXT_SECONDARY};
                border: none;
                border-radius: 6px;
                padding: 10px 14px;
                text-align: left;
                font-size: 13px;
                font-weight: bold;
                outline: none;
            }}
            QPushButton:hover {{
                background-color: {PremiumColors.CARDS};
                color: {PremiumColors.TEXT_PRIMARY};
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
                        background-color: {PremiumColors.CARDS};
                        color: {PremiumColors.TEXT_PRIMARY};
                        border: none;
                        border-radius: 6px;
                        border-left: 4px solid {PremiumColors.PRIMARY};
                        padding: 10px 11px;
                        text-align: left;
                        font-size: 13px;
                        font-weight: bold;
                        outline: none;
                    }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: transparent;
                        color: {PremiumColors.TEXT_SECONDARY};
                        border: none;
                        border-radius: 6px;
                        padding: 10px 14px;
                        text-align: left;
                        font-size: 13px;
                        font-weight: bold;
                        outline: none;
                    }}
                    QPushButton:hover {{
                        background-color: {PremiumColors.CARDS};
                        color: {PremiumColors.TEXT_PRIMARY};
                    }}
                """)
    
    def _on_conversion_started(self, task_id: str) -> None:
        """Handle conversion started signal"""
        self._logger.info(f"Conversion queued: {task_id}")
    
    def _on_task_progress(self, task_id: str, progress: float) -> None:
        """Handle task progress updates directly from State Manager"""
        self.conversion_page.update_task_progress(task_id, progress)
        
    def _on_state_changed(self, status: dict) -> None:
        """Handle state changes (global progress)"""
        # Calculate global progress
        total = status.get('total', 0)
        completed = status.get('completed', 0)
        failed = status.get('failed', 0)
        
        if total > 0:
            pct = int(((completed + failed) / total) * 100)
            # Update the global progress bar in conversion page
            if hasattr(self.conversion_page, 'global_progress'):
                self.conversion_page.global_progress.setValue(pct)
                self.conversion_page.global_pct_label.setText(f"{pct}%")

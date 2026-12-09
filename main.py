#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PHOENIX Converter - Professional Multimedia Conversion Application
Version: 2.0.0

A high-performance desktop application for video/audio conversion with GPU acceleration.
Supports DAV to MP4 conversion and many other multimedia formats.

Usage:
    python main.py

Requirements:
    - Python 3.12+
    - PySide6
    - FFmpeg
    - FFprobe
    - psutil
    - loguru

Author: Phoenix Development Team
License: MIT
"""

import sys
import os
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    from PySide6.QtWidgets import QApplication, QMessageBox, QSplashScreen
    from PySide6.QtGui import QPixmap, QFont
    from PySide6.QtCore import Qt, QTimer
    import platform
    import psutil
    
    from app import __version__
    from app.ui.main_window import MainWindow
    from app.services.logging_service import LoggingService
    from app.database.database_manager import DatabaseManager
    from app.utils.system_utils import (
        check_ffmpeg_available,
        check_ffprobe_available,
        get_system_info,
        get_gpu_info,
    )
    from app.utils.exceptions import PhoenixException
    from app.utils.file_utils import cleanup_temp_files
    from app.utils.constants import TEMP_DIR, TEMP_FILE_RETENTION_DAYS

except ImportError as e:
    print(f"Erro ao importar módulos necessários: {e}")
    print("\nPor favor, instale as dependências com:")
    print("pip install -r requirements.txt")
    sys.exit(1)


class PhoenixApp:
    """Main application class"""
    
    def __init__(self):
        """Initialize Phoenix application"""
        self._app = None
        self._main_window = None
        self._logger = None
        self._db_manager = None
    
    def _initialize_services(self) -> None:
        """Initialize all application services"""
        # Setup logging
        self._logger = LoggingService()
        logger = LoggingService.get_logger()
        
        logger.info("="*80)
        logger.info(f"PHOENIX Converter v{__version__} - Starting")
        logger.info("="*80)
        
        # Log system information
        try:
            system_info = get_system_info()
            logger.info(f"Platform: {system_info['platform']} {system_info['platform_release']}")
            logger.info(f"Architecture: {system_info['architecture']}")
            logger.info(f"Python: {system_info['python_version']}")
            logger.info(f"CPUs: {system_info['cpu_count']} cores ({system_info['cpu_count_logical']} logical)")
            logger.info(f"Memory: {system_info['virtual_memory']['total'] / (1024**3):.2f} GB")
        except Exception as e:
            logger.warning(f"Error getting system info: {e}")
        
        # Check FFmpeg
        if not check_ffmpeg_available():
            error_msg = (
                "FFmpeg não encontrado!\n\n"
                "Por favor, instale FFmpeg e adicione ao PATH do sistema.\n\n"
                "Windows: https://ffmpeg.org/download.html\n"
                "macOS: brew install ffmpeg\n"
                "Linux: sudo apt install ffmpeg"
            )
            logger.critical("FFmpeg not available")
            raise PhoenixException(error_msg, "FFMPEG_NOT_FOUND")
        
        logger.info("FFmpeg verificado com sucesso")
        
        # Check FFprobe
        if not check_ffprobe_available():
            logger.warning("FFprobe não encontrado - algumas funções podem estar limitadas")
        else:
            logger.info("FFprobe verificado com sucesso")
        
        # Log GPU info
        try:
            gpu_info = get_gpu_info()
            if gpu_info.get('available'):
                logger.info(f"GPU disponível: {gpu_info.get('primary_gpu')}")
            else:
                logger.info("Nenhuma GPU compatível detectada - usando CPU")
        except Exception as e:
            logger.warning(f"Error detecting GPU: {e}")
        
        # Initialize database
        try:
            self._db_manager = DatabaseManager()
            logger.info("Banco de dados inicializado com sucesso")
        except Exception as e:
            error_msg = f"Erro ao inicializar banco de dados: {e}"
            logger.critical(error_msg)
            raise PhoenixException(error_msg, "DATABASE_ERROR")

        # History rows left "queued"/"processing" by a crash or power loss
        try:
            from app.database.recovery import recover_interrupted_conversions
            recover_interrupted_conversions(self._db_manager.get_connection(), logger)
        except Exception as e:
            logger.warning(f"Error recovering interrupted conversions: {e}")
        
        # Cleanup temporary files
        try:
            deleted, failed = cleanup_temp_files(str(TEMP_DIR), TEMP_FILE_RETENTION_DAYS)
            if deleted > 0:
                logger.info(f"Limpeza de temporários: {deleted} arquivos deletados")
        except Exception as e:
            logger.warning(f"Error cleaning temporary files: {e}")
    
    def _show_splash(self) -> QSplashScreen:
        """Show splash screen"""
        # Create a simple colored splash screen
        splash_pixmap = QPixmap(400, 300)
        splash_pixmap.fill(Qt.transparent)
        
        splash = QSplashScreen(splash_pixmap)
        splash.show()
        
        # Add text to splash
        splash.showMessage(
            "PHOENIX Converter\nCarregando...",
            Qt.AlignCenter | Qt.AlignBottom,
            Qt.white
        )
        
        self._app.processEvents()
        return splash
    
    def _create_main_window(self) -> MainWindow:
        """Create main application window"""
        try:
            main_window = MainWindow()
            return main_window
        except Exception as e:
            self._logger.error(f"Error creating main window: {e}")
            raise
    
    def run(self) -> int:
        """Run application"""
        try:
            # Create QApplication
            self._app = QApplication(sys.argv)
            
            # Initialize services
            self._initialize_services()
            
            # Show splash screen
            splash = self._show_splash()
            
            # Create main window
            self._main_window = self._create_main_window()
            
            # Hide splash and show main window
            splash.finish(self._main_window)
            self._main_window.show()
            
            self._logger.info("Application window opened")
            
            # Run application
            return self._app.exec()
        
        except PhoenixException as e:
            self._logger.critical(f"Phoenix error: {e}")
            error_dialog = QMessageBox()
            error_dialog.setWindowTitle("Erro Fatal")
            error_dialog.setText(f"Erro ao inicializar a aplicação:\n\n{e.message}")
            error_dialog.setIcon(QMessageBox.Critical)
            error_dialog.exec()
            return 1
        
        except Exception as e:
            if self._logger:
                self._logger.critical(f"Unexpected error: {e}", exc_info=True)
            else:
                print(f"Erro inesperado: {e}")
                import traceback
                traceback.print_exc()
            
            error_dialog = QMessageBox()
            error_dialog.setWindowTitle("Erro Inesperado")
            error_dialog.setText(f"Erro inesperado ao inicializar a aplicação:\n\n{str(e)}")
            error_dialog.setIcon(QMessageBox.Critical)
            error_dialog.exec()
            return 1
        
        finally:
            # Cleanup
            if self._db_manager:
                try:
                    self._db_manager.close()
                except Exception as e:
                    if self._logger:
                        self._logger.warning(f"Error closing database: {e}")
            
            if self._logger:
                self._logger.info("Application closed")
                self._logger.info("="*80)


def restore_database_main(argv: list) -> int:
    """PHOENIX_Converter.exe --restore-db <backup.db>: replace the history database with a backup.

    The packaged app has no console, so the result is shown in a message box. Close the app first.
    """
    from app.database.backup import restore_database
    from app.utils.constants import DATABASE_BACKUP_DIR, DATABASE_DIR, DATABASE_NAME

    app = QApplication(argv)
    index = argv.index("--restore-db")
    if index + 1 >= len(argv):
        QMessageBox.critical(None, "Restaurar banco de dados",
                             "Uso: PHOENIX_Converter.exe --restore-db <arquivo de backup .db>\n\n"
                             f"Os backups ficam em:\n{DATABASE_BACKUP_DIR}")
        return 2
    try:
        safety = restore_database(argv[index + 1], DATABASE_DIR / DATABASE_NAME, DATABASE_BACKUP_DIR)
    except Exception as e:
        QMessageBox.critical(None, "Restaurar banco de dados", f"Nada foi alterado.\n\n{e}")
        return 1
    QMessageBox.information(None, "Restaurar banco de dados",
                            "Banco de dados restaurado.\n\n"
                            f"O banco anterior foi guardado em:\n{safety}")
    return 0


def main() -> int:
    """Main entry point"""
    app = PhoenixApp()
    return app.run()


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        # Diagnóstico sem abrir a interface: python main.py --selftest [arquivo.dav]
        from app.selftest import main as selftest_main
        sys.exit(selftest_main(sys.argv[1:]))
    if "--restore-db" in sys.argv:
        sys.exit(restore_database_main(sys.argv))
    exit_code = main()
    sys.exit(exit_code)

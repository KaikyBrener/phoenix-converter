import os

from app.database.database_manager import DatabaseManager
from app.utils.constants import DATABASE_DIR, DATABASE_NAME


def test_get_queue_status_does_not_raise_and_returns_summary(controller):
    status = controller.get_queue_status()

    assert isinstance(status, dict)
    for key in ("total", "pending", "queued", "processing", "completed", "failed"):
        assert key in status


def test_tests_never_open_the_real_database(qapp, isolated_database):
    """Widgets build their own controllers: the database they open must be the temporary one."""
    from app.ui.pages.conversion_page import ConversionPage

    real_db = DATABASE_DIR / DATABASE_NAME
    existed_before = real_db.exists()
    ConversionPage()

    row = DatabaseManager().get_connection().execute("PRAGMA database_list").fetchone()
    same = lambda path: os.path.normcase(os.path.realpath(path))  # noqa: E731 (Windows: case, 8.3)
    assert same(row[2]) == same(isolated_database / DATABASE_NAME)
    assert real_db.exists() == existed_before

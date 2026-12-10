"""The conversions table must follow the real lifecycle of each task."""

from app.utils.constants import ConversionState


def _queue(controller, tmp_path, name="video"):
    src = tmp_path / f"{name}.mp4"
    src.write_bytes(b"x" * 123)
    out = tmp_path / f"{name}_out.mp4"
    task_id = controller.create_and_queue_conversion(
        input_path=str(src), output_path=str(out), output_format="mp4"
    )
    return task_id, out


def _row(controller, task_id=None):
    rows = controller._conversion_repo.get_all()
    return rows[0] if rows else None


def test_new_conversion_is_recorded_as_queued_with_input_size(controller, tmp_path):
    _queue(controller, tmp_path)

    row = _row(controller)
    assert row.state == ConversionState.QUEUED.value
    assert row.file_size_input == 123


def test_started_then_completed_updates_history(controller, fresh_state_manager, tmp_path):
    task_id, out = _queue(controller, tmp_path)

    fresh_state_manager.get_next_task()
    row = _row(controller)
    assert row.state == ConversionState.PROCESSING.value
    assert row.start_time is not None

    out.write_bytes(b"y" * 50)
    fresh_state_manager.mark_completed(task_id)

    row = _row(controller)
    assert row.state == ConversionState.COMPLETED.value
    assert row.progress == 100.0
    assert row.end_time is not None
    assert row.file_size_output == 50


def test_failure_after_retries_is_recorded_with_message(controller, fresh_state_manager, tmp_path):
    task_id, _ = _queue(controller, tmp_path)

    item = fresh_state_manager.get_queue_item(task_id)
    for _ in range(item.max_retries + 1):
        fresh_state_manager.get_next_task()
        fresh_state_manager.mark_failed(task_id, "boom")

    row = _row(controller)
    assert row.state == ConversionState.FAILED.value
    assert row.error_message == "boom"
    assert row.end_time is not None


def test_cancel_is_recorded_and_not_retried(controller, fresh_state_manager, tmp_path):
    task_id, _ = _queue(controller, tmp_path)
    fresh_state_manager.get_next_task()

    controller.cancel_conversion(task_id)
    # the worker reports a cancellation as a failure
    fresh_state_manager.mark_failed(task_id, "Conversão cancelada pelo usuário")

    assert _row(controller).state == ConversionState.CANCELLED.value
    assert fresh_state_manager.get_queue_item(task_id).state == ConversionState.CANCELLED.value
    assert fresh_state_manager.get_next_task() is None


def test_task_cancelled_while_queued_never_starts(controller, fresh_state_manager, tmp_path):
    task_id, _ = _queue(controller, tmp_path)

    controller.cancel_conversion(task_id)

    assert fresh_state_manager.get_next_task() is None
    assert _row(controller).state == ConversionState.CANCELLED.value


def test_statistics_reflect_real_outcomes(controller, fresh_state_manager, tmp_path):
    from app.controllers.dashboard_controller import DashboardController

    ok_id, ok_out = _queue(controller, tmp_path, "ok")
    bad_id, _ = _queue(controller, tmp_path, "bad")

    fresh_state_manager.get_next_task()
    ok_out.write_bytes(b"z")
    fresh_state_manager.mark_completed(ok_id)
    fresh_state_manager.get_next_task()
    fresh_state_manager.mark_failed(bad_id, "boom", force_fail=True)

    dashboard = DashboardController.__new__(DashboardController)
    dashboard._conversion_repo = controller._conversion_repo
    dashboard._logger = controller._logger
    stats = dashboard.get_statistics()

    assert stats["total_conversions"] == 2
    assert stats["completed"] == 1
    assert stats["failed"] == 1
    assert stats["success_rate"] == 50


def test_history_tab_lists_recent_conversions(controller, fresh_state_manager, tmp_path):
    # SQLite gives timestamps back as text: the History tab used to call datetime methods on
    # them, log "str.replace() takes no keyword arguments" and show an empty table.
    from app.controllers.dashboard_controller import DashboardController

    task_id, out = _queue(controller, tmp_path, "recent")
    fresh_state_manager.get_next_task()
    out.write_bytes(b"z")
    fresh_state_manager.mark_completed(task_id)

    dashboard = DashboardController.__new__(DashboardController)
    dashboard._conversion_repo = controller._conversion_repo
    dashboard._logger = controller._logger

    history = dashboard.get_conversion_history(days=30)
    assert [row["state"] for row in history] == [ConversionState.COMPLETED.value]
    assert history[0]["created_at"] and history[0]["end_time"]
    assert len(dashboard.get_recent_conversions()) == 1


def test_history_table_renders_every_column(controller, fresh_state_manager, tmp_path, monkeypatch):
    # The table had never received a row (see the test above), so its drawing code never ran.
    from app.controllers import dashboard_controller as module
    from app.ui.pages.dashboard_page import DashboardPage

    connection = controller._conversion_repo.db

    class FakeDatabaseManager:
        def get_connection(self):
            return connection

    monkeypatch.setattr(module, "DatabaseManager", FakeDatabaseManager)

    done_id, done_out = _queue(controller, tmp_path, "pronto")
    _queue(controller, tmp_path, "esperando")  # still queued: no output size, no duration
    fresh_state_manager.get_next_task()
    done_out.write_bytes(b"z" * 2048)
    fresh_state_manager.mark_completed(done_id)

    page = DashboardPage()
    table = page.table
    assert table.rowCount() == 2
    rows = {table.item(r, 0).text(): [table.item(r, c).text() for c in range(7)]
            for r in range(2)}
    done = rows["pronto.mp4"]
    assert done[1] == "pronto_out.mp4"
    assert done[2] == "COMPLETED" and done[3] == "100.0%" and done[4] == "2.00 KB"
    assert len(done[5]) == 10  # YYYY-MM-DD
    waiting = rows["esperando.mp4"]
    assert waiting[2] == "QUEUED" and waiting[6] == "--"

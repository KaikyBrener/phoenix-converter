"""Conversions interrupted by a crash must not stay "processing" forever."""

from app.database.recovery import INTERRUPTED_MESSAGE, recover_interrupted_conversions
from app.utils.constants import ConversionState


def _queue(controller, tmp_path, name):
    src = tmp_path / f"{name}.mp4"
    src.write_bytes(b"x")
    out = tmp_path / f"{name}_out.mp4"
    task_id = controller.create_and_queue_conversion(
        input_path=str(src), output_path=str(out), output_format="mp4")
    return task_id, out


def test_interrupted_conversions_are_marked_failed_and_partials_removed(
    controller, fresh_state_manager, tmp_path
):
    done, done_out = _queue(controller, tmp_path, "done")
    fresh_state_manager.get_next_task()
    done_out.write_bytes(b"complete")
    fresh_state_manager.mark_completed(done)
    _, running_out = _queue(controller, tmp_path, "running")
    fresh_state_manager.get_next_task()
    running_out.write_bytes(b"half")  # FFmpeg was writing it when the PC went down
    _queue(controller, tmp_path, "waiting")
    connection = controller._conversion_repo.db

    # the app dies here: nothing runs MainWindow.shutdown()
    assert recover_interrupted_conversions(connection) == 2

    rows = {row.output_path: row for row in controller._conversion_repo.get_all()}
    assert rows[str(done_out)].state == ConversionState.COMPLETED.value
    for name in ("running", "waiting"):
        row = rows[str(tmp_path / f"{name}_out.mp4")]
        assert row.state == ConversionState.FAILED.value
        assert row.error_message == INTERRUPTED_MESSAGE
        assert row.end_time is not None
    assert not running_out.exists()
    assert done_out.read_bytes() == b"complete"
    assert recover_interrupted_conversions(connection) == 0  # nothing left on the next start


def test_startup_runs_the_recovery():
    from pathlib import Path
    main = (Path(__file__).parent.parent / "main.py").read_text(encoding="utf-8")
    assert "recover_interrupted_conversions(self._db_manager.get_connection()" in main

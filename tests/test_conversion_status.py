"""get_conversion_status() must report the real progress of the task (audit F14)."""


def _queue(controller, tmp_path):
    src = tmp_path / "video.mp4"
    src.write_bytes(b"x")
    return controller.create_and_queue_conversion(
        input_path=str(src), output_path=str(tmp_path / "out.mp4"), output_format="mp4"
    )


def test_status_reports_the_progress_sent_by_the_worker(controller, fresh_state_manager, tmp_path):
    task_id = _queue(controller, tmp_path)
    assert controller.get_conversion_status(task_id)["progress"] == 0.0

    fresh_state_manager.get_next_task()
    fresh_state_manager.update_progress(task_id, 42.5)

    status = controller.get_conversion_status(task_id)
    assert status["state"] == "processing"
    assert status["progress"] == 42.5


def test_completed_task_reports_full_progress(controller, fresh_state_manager, tmp_path):
    task_id = _queue(controller, tmp_path)
    fresh_state_manager.get_next_task()
    fresh_state_manager.update_progress(task_id, 97.0)  # FFmpeg rarely prints exactly 100 %
    (tmp_path / "out.mp4").write_bytes(b"y")

    fresh_state_manager.mark_completed(task_id)

    assert controller.get_conversion_status(task_id)["progress"] == 100.0


def test_progress_of_an_unknown_task_is_ignored(fresh_state_manager):
    fresh_state_manager.update_progress("does-not-exist", 10.0)  # must not raise

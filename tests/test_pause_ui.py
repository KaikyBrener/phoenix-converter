"""The pause button of a queue item must pause and resume the real task."""

from app.ui.pages.conversion_page import ConversionPage


def _page_with_running_task(qapp, controller, fresh_state_manager, tmp_path):
    src = tmp_path / "v.mp4"
    src.write_bytes(b"x")
    page = ConversionPage()
    page._conversion_controller = controller
    task_id = controller.create_and_queue_conversion(
        input_path=str(src), output_path=str(tmp_path / "o.mp4"), output_format="mp4"
    )
    page._add_to_visual_queue(task_id, "o.mp4", "info")
    return page, task_id


def test_pause_button_toggles_pause_and_resume(qapp, controller, fresh_state_manager, tmp_path):
    page, task_id = _page_with_running_task(qapp, controller, fresh_state_manager, tmp_path)
    item = page._queue_widgets[task_id]

    # still waiting in the queue: nothing to pause, the button must not lie
    item.btn_pause.click()
    assert item.is_paused is False

    fresh_state_manager.get_next_task()

    item.btn_pause.click()
    assert item.is_paused is True
    assert item.status_label.text() == "Pausado"
    assert "Retomar" in item.btn_pause.text()
    assert fresh_state_manager.get_queue_item(task_id).state == "paused"

    item.update_progress(42.0)  # late progress must not overwrite "Pausado"
    assert item.status_label.text() == "Pausado"

    item.btn_pause.click()
    assert item.is_paused is False
    assert item.status_label.text() == "Convertendo"
    assert fresh_state_manager.get_queue_item(task_id).state == "processing"

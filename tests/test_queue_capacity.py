"""Finished tasks must not fill the queue up to its capacity (audit F10)."""

import pytest

from app.models.conversion_model import ConversionTask


def _add(manager, tmp_path, n):
    task = ConversionTask(task_id=f"t{n}", input_path=str(tmp_path / f"{n}.mp4"),
                          output_path=str(tmp_path / f"{n}_out.mp4"), output_format="mp4")
    manager.add_to_queue(task)
    return task.task_id


def test_finished_tasks_are_dropped_when_the_queue_is_full(fresh_state_manager, tmp_path, monkeypatch):
    manager = fresh_state_manager
    monkeypatch.setattr(type(manager), "MAX_QUEUE_CAPACITY", 3)
    done, failed, cancelled = (_add(manager, tmp_path, n) for n in range(3))
    manager.get_next_task()
    manager.mark_completed(done)
    manager.get_next_task()
    manager.mark_failed(failed, "boom", force_fail=True)
    manager.mark_cancelled(cancelled)

    new = _add(manager, tmp_path, 3)  # used to raise BufferError: the queue looked full

    assert [item.task_id for item in manager.get_all_items()] == [new]
    assert manager.get_task(done) is None


def test_a_queue_full_of_unfinished_tasks_still_refuses_more(fresh_state_manager, tmp_path, monkeypatch):
    manager = fresh_state_manager
    monkeypatch.setattr(type(manager), "MAX_QUEUE_CAPACITY", 2)
    _add(manager, tmp_path, 0)
    _add(manager, tmp_path, 1)
    manager.get_next_task()

    with pytest.raises(BufferError):
        _add(manager, tmp_path, 2)
    assert len(manager.get_all_items()) == 2

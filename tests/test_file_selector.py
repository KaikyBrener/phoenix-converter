from pathlib import Path

from app.ui.components.file_selector import FileSelector


def test_directory_mode_uses_directory_dialog(qapp, monkeypatch, tmp_path):
    selector = FileSelector(directory_mode=True)
    expected_dir = str(tmp_path)

    def fail_open(*args, **kwargs):
        raise AssertionError("getOpenFileName should not be used in directory mode")

    def fail_save(*args, **kwargs):
        raise AssertionError("getSaveFileName should not be used in directory mode")

    monkeypatch.setattr(
        "app.ui.components.file_selector.QFileDialog.getOpenFileName",
        fail_open,
    )
    monkeypatch.setattr(
        "app.ui.components.file_selector.QFileDialog.getSaveFileName",
        fail_save,
    )
    monkeypatch.setattr(
        "app.ui.components.file_selector.QFileDialog.getExistingDirectory",
        lambda *args, **kwargs: expected_dir,
    )

    selector._browse_file()

    assert selector.get_file() == expected_dir
    assert selector.path_input.toolTip() == expected_dir
    assert selector.path_input.text() == Path(expected_dir).name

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


def test_file_dialogs_use_the_operating_system_dialog(qapp, monkeypatch, tmp_path):
    """The Qt-drawn dialog inherits the app's dark stylesheet and renders broken on Windows.

    Every dialog must be the native one (no DontUseNativeDialog option).
    """
    from PySide6.QtWidgets import QFileDialog

    seen = []

    def record(name, result):
        def fake(*args, **kwargs):
            seen.append((name, kwargs.get("options", QFileDialog.Options())))
            return result
        return fake

    monkeypatch.setattr("app.ui.components.file_selector.QFileDialog.getExistingDirectory",
                        record("dir", str(tmp_path)))
    monkeypatch.setattr("app.ui.components.file_selector.QFileDialog.getOpenFileName",
                        record("open", (str(tmp_path / "a.mp4"), "")))
    monkeypatch.setattr("app.ui.components.file_selector.QFileDialog.getSaveFileName",
                        record("save", (str(tmp_path / "b.mp4"), "")))

    FileSelector(directory_mode=True)._browse_file()
    FileSelector()._browse_file()
    FileSelector(save_mode=True)._browse_file()

    assert [name for name, _ in seen] == ["dir", "open", "save"]
    for name, options in seen:
        assert not (QFileDialog.Options(options) & QFileDialog.DontUseNativeDialog), name

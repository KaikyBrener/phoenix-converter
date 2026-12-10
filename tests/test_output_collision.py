"""Two conversions must never write the same output file (audit F01)."""

import pytest

from app.ui.pages.conversion_page import ConversionPage
from app.utils.exceptions import ConversionException
from app.utils.file_utils import display_file_name, path_key, reserve_output_path


def _same_name_in_two_folders(tmp_path):
    files = []
    for folder in ("camera1", "camera2"):
        (tmp_path / folder).mkdir()
        src = tmp_path / folder / "video.mp4"
        src.write_bytes(b"x")
        files.append(str(src))
    out_dir = tmp_path / "saida"
    out_dir.mkdir()
    return files, out_dir


def _batch(qapp, controller, files, out_dir):
    page = ConversionPage()
    page._conversion_controller = controller
    page.output_selector.set_file(str(out_dir))
    page.combo_format.setCurrentIndex(page.combo_format.findData("mp4"))
    page.selected_files = list(files)
    page._start_conversion_batch()
    return page


def test_same_file_name_from_two_folders_gets_two_destinations(
    qapp, controller, fresh_state_manager, tmp_path, monkeypatch
):
    files, out_dir = _same_name_in_two_folders(tmp_path)
    errors = []
    monkeypatch.setattr("app.ui.pages.conversion_page.QMessageBox.critical",
                        lambda *args: errors.append(args))

    _batch(qapp, controller, files, out_dir)

    outputs = sorted(item.output_path for item in fresh_state_manager.get_all_items())
    assert errors == []
    assert outputs == [str(out_dir / "video (1).mp4"), str(out_dir / "video.mp4")]


def test_second_batch_does_not_reuse_a_destination_still_in_the_queue(
    qapp, controller, fresh_state_manager, tmp_path
):
    files, out_dir = _same_name_in_two_folders(tmp_path)

    _batch(qapp, controller, files[:1], out_dir)
    _batch(qapp, controller, files[1:], out_dir)

    outputs = {item.output_path for item in fresh_state_manager.get_all_items()}
    assert outputs == {str(out_dir / "video.mp4"), str(out_dir / "video (1).mp4")}


def test_controller_refuses_a_destination_reserved_by_another_task(
    qapp, controller, fresh_state_manager, tmp_path
):
    files, out_dir = _same_name_in_two_folders(tmp_path)
    out = str(out_dir / "video.mp4")
    controller.create_and_queue_conversion(input_path=files[0], output_path=out, output_format="mp4")

    with pytest.raises(ConversionException):
        controller.create_and_queue_conversion(input_path=files[1], output_path=out,
                                               output_format="mp4")


def test_reserve_output_path_skips_disk_and_reserved_names(tmp_path):
    (tmp_path / "video.mp4").write_bytes(b"existing")
    taken = {path_key(tmp_path / "video (1).mp4")}

    chosen = reserve_output_path(str(tmp_path), "video", "mp4", taken)

    assert chosen == tmp_path / "video (2).mp4"
    assert path_key(chosen) in taken


def test_ffmpeg_never_overwrites_an_existing_output(tmp_path):
    from app.services.ffmpeg_service import FFmpegService

    src = tmp_path / "in.mp4"
    src.write_bytes(b"x")
    out = tmp_path / "out.mp4"
    out.write_bytes(b"precious")
    service = object.__new__(FFmpegService)  # not the singleton: it is shared by other tests
    from app.services.logging_service import LoggingService
    service._logger = LoggingService.get_logger()
    service._run_ffmpeg_with_progress = lambda *a, **k: pytest.fail("FFmpeg must not run")

    ok, message = service.convert(str(src), str(out))

    assert ok is False and "já existe" in message
    assert out.read_bytes() == b"precious"


def test_failed_conversion_removes_its_partial_output(tmp_path):
    from app.services.ffmpeg_service import FFmpegService
    from app.services.logging_service import LoggingService

    src = tmp_path / "in.mp4"
    src.write_bytes(b"x")
    out = tmp_path / "out.mp4"
    service = object.__new__(FFmpegService)  # not the singleton: it is shared by other tests
    service._logger = LoggingService.get_logger()
    service.get_media_info = lambda _path: {}

    def failing_run(cmd, *args, **kwargs):
        out.write_bytes(b"half written")
        return False, "Erro no FFmpeg: boom"

    service._run_ffmpeg_with_progress = failing_run

    ok, _message = service.convert(str(src), str(out))

    assert ok is False
    assert not out.exists(), "a retry of the task would be refused by the overwrite guard"


def test_history_shows_only_the_file_name_for_windows_and_dialog_paths():
    assert display_file_name(r"C:\Users\Ana\Desktop\câmera 1.mp4") == "câmera 1.mp4"
    assert display_file_name("C:/Users/Ana/Downloads/câmera 1.dav") == "câmera 1.dav"
    assert display_file_name("") == ""

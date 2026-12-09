"""Settings must either change the app or be shown as unavailable (audit F09)."""

from app.controllers.settings_controller import SettingsController
from app.ui.pages.conversion_page import ConversionPage
from app.ui.pages.settings_page import SettingsPage


def test_options_without_effect_are_disabled_and_gpu_is_not(qapp):
    page = SettingsPage()

    for option in (page.max_concurrent, page.auto_cleanup, page.preserve_metadata,
                   page.theme, page.language, page.check_updates, page.log_level):
        assert not option.isEnabled(), option.label.text()
        assert "ainda não disponível" in option.label.text()
    assert page.gpu_enabled.isEnabled()


def _queued_task_gpu_flag(controller, fresh_state_manager, tmp_path):
    src = tmp_path / "video.mp4"
    src.write_bytes(b"x")
    page = ConversionPage()
    page._conversion_controller = controller
    page.output_selector.set_file(str(tmp_path))
    page.combo_format.setCurrentIndex(page.combo_format.findData("mp4"))
    page.selected_files = [str(src)]
    page._start_conversion_batch()
    (item,) = fresh_state_manager.get_all_items()
    return fresh_state_manager.get_task(item.task_id).gpu_enabled


def test_gpu_is_used_by_default(qapp, controller, fresh_state_manager, tmp_path):
    assert _queued_task_gpu_flag(controller, fresh_state_manager, tmp_path) is True


def test_gpu_turned_off_in_settings_reaches_the_conversion_task(
    qapp, controller, fresh_state_manager, tmp_path
):
    settings_controller = SettingsController()
    settings = settings_controller.get_settings()
    settings.gpu_enabled = False
    assert settings_controller.save_settings(settings)

    # it used to be always True, whatever the settings said
    assert _queued_task_gpu_flag(controller, fresh_state_manager, tmp_path) is False

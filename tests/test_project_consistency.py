"""Guards for the doc/code divergences that were fixed: one version, one disk rule, honest deps."""

import re
from collections import namedtuple
from pathlib import Path

import pytest

from app import __version__
from app.utils import validators
from app.utils.constants import MIN_DISK_SPACE_GB
from app.utils.exceptions import DiskSpaceException

ROOT = Path(__file__).parent.parent
GB = 1024 ** 3
Usage = namedtuple("Usage", "total used free")


def _text(relative):
    return (ROOT / relative).read_text(encoding="utf-8")


def test_version_is_defined_in_a_single_place():
    assert re.fullmatch(r"\d+\.\d+\.\d+", __version__)
    # sidebar and startup log read __version__ instead of hardcoding a number
    assert 'QLabel(f"v{__version__}' in _text("app/ui/main_window.py")
    assert "v{__version__}" in _text("main.py")
    assert not re.search(r'"v\d+\.\d+\.\d+', _text("app/ui/main_window.py"))
    # headers and changelog agree with it
    assert f"Version: {__version__}" in _text("main.py")
    assert f"Version: {__version__}" in _text("app/__init__.py")
    first_release = re.search(r"^## \[(\d+\.\d+\.\d+)\]", _text("CHANGELOG.md"), re.M).group(1)
    assert first_release == __version__


def test_minimum_disk_space_is_2_gb(monkeypatch, tmp_path):
    assert MIN_DISK_SPACE_GB == 2

    monkeypatch.setattr("shutil.disk_usage", lambda _: Usage(100 * GB, 97 * GB, 3 * GB))
    assert validators.validate_disk_space(str(tmp_path))[0] is True

    monkeypatch.setattr("shutil.disk_usage", lambda _: Usage(100 * GB, 99 * GB, 1 * GB))
    with pytest.raises(DiskSpaceException):
        validators.validate_disk_space(str(tmp_path))


def test_config_json_is_gone_and_not_referenced_by_the_build():
    assert not (ROOT / "config.json").exists()
    assert "config.json" not in _text("pyinstaller.spec")


@pytest.mark.parametrize("module, package", [
    ("cv2", "opencv-python"),
    ("numpy", "numpy"),
    ("pydantic", "pydantic"),
])
def test_requirements_match_real_imports(module, package):
    """A library is declared if and only if the code imports it."""
    sources = [ROOT / "main.py", *(ROOT / "app").rglob("*.py")]
    imported = any(
        re.search(rf"^\s*(import|from)\s+{module}\b", path.read_text(encoding="utf-8"), re.M)
        for path in sources
    )
    declared = re.search(rf"^{re.escape(package)}==", _text("requirements.txt"), re.M) is not None
    assert imported == declared, f"{package}: imported={imported}, declared={declared}"


def test_pyinstaller_spec_builds_a_one_folder_app_without_upx():
    """The spec used to mix one-file and one-folder modes (the build failed) and used UPX."""
    spec = _text("pyinstaller.spec")
    assert "exclude_binaries=True" in spec
    assert "upx=True" not in spec


def test_readme_makes_no_claim_the_code_does_not_back():
    readme = _text("README.md")
    # audit F13: none of these is implemented (logs are rotated, not zipped; no size or legal claim)
    for claim in ("LGPD", "40 GB", "40GB", ".zip", "ZIP"):
        assert claim not in readme, claim
    assert 'compression=' not in _text("app/services/logging_service.py")


def test_readme_settings_section_matches_the_settings_screen():
    readme = _text("README.md")
    page = _text("app/ui/pages/settings_page.py")
    disabled = re.search(r"for option in \(([^)]*)\):\s*self\._mark_not_applied", page).group(1)
    assert {name.strip().replace("self.", "") for name in disabled.split(",")} == {
        "max_concurrent", "auto_cleanup", "preserve_metadata",
        "theme", "language", "check_updates", "log_level"}
    for label in ("Máximo de Conversões Simultâneas", "Limpeza Automática de Temporários",
                  "Preservar Metadados", "Tema", "Idioma", "Verificar Atualizações", "Nível de Log"):
        assert f"*{label}*" in readme, label
    assert "greyed out" in readme and "saved, but not applied" not in readme
    assert "gpu_enabled=gpu_enabled" in _text("app/ui/pages/conversion_page.py")
    assert "*Habilitar Aceleração GPU*: applied" in readme


# ---- reproducible, verified build -----------------------------------------------------

def test_build_installs_the_hashed_lock_and_verifies_ffmpeg():
    script = _text("scripts/build_windows.ps1")
    assert "pip install --require-hashes -r requirements-lock.txt" in script
    assert "--upgrade pip" not in script
    sha = re.search(r'\$FfmpegSha256 = "([0-9a-f]+)"', script).group(1)
    assert len(sha) == 64
    assert "Get-FileHash -Algorithm SHA256" in script and "throw" in script
    version = re.search(r'\$FfmpegVersion = "([\d.]+)"', script).group(1)
    notices = _text("THIRD_PARTY_NOTICES.md")
    assert f"FFmpeg {version}" in notices and sha in notices and "GPL v3" in notices
    assert "'THIRD_PARTY_NOTICES.md'" in _text("pyinstaller.spec")


def test_build_survives_a_download_outage_and_prefers_the_lock_python():
    # A release failed because www.gyan.dev answered 503 for a few minutes, and the runner's
    # "py -3" picked Python 3.15 although the lock was compiled for 3.12.
    script = _text("scripts/build_windows.ps1")
    assert "www.gyan.dev/ffmpeg/builds/packages/" in script
    assert "github.com/GyanD/codexffmpeg/releases/download/" in script
    assert "Get-Download $FfmpegUrls $zip" in script and "Start-Sleep" in script
    candidates = re.search(r"\$candidates = (.+)", script).group(1)
    assert candidates.startswith('@(@("py", "-3.12")')
    assert "--python-version 3.12" in _text("docs/build.md")


def test_lock_pins_every_package_with_hashes_and_safe_qt():
    lock = _text("requirements-lock.txt")
    pins = dict(re.findall(r"^([a-z0-9_.-]+)==([^\s\\]+)", lock, re.M))
    assert {"pyside6", "psutil", "loguru", "pyinstaller", "pytest"} <= set(pins)
    assert lock.count("--hash=sha256:") >= len(pins)
    # Qt 6.9.3 / 6.8.5 fix CVE-2025-10728 and CVE-2025-10729 (Qt SVG)
    assert tuple(int(x) for x in pins["pyside6"].split(".")[:3]) >= (6, 9, 3)
    assert "PySide6>=6.9.3" in _text("requirements.txt")


def test_installer_script():
    iss = (ROOT / "installer" / "phoenix_converter.iss").read_bytes()
    assert iss.startswith(b"\xef\xbb\xbf"), "Inno Setup reads accents correctly only in UTF-8 with BOM"
    text = iss.decode("utf-8-sig")
    assert re.search(r"AppId=\{\{[0-9A-F-]{36}\}", text)
    assert "PrivilegesRequired=lowest" in text and "BrazilianPortuguese.isl" in text
    assert 'Source: "{#SourceDir}\\*"' in text and "THIRD_PARTY_NOTICES.md" in text
    # uninstall asks before deleting the user's data, and silent uninstalls keep it
    uninstall = text[text.index("procedure CurUninstallStepChanged"):]
    assert "UninstallSilent" in uninstall and "MsgBox" in uninstall
    assert uninstall.index("MsgBox") < uninstall.index("DelTree")
    assert "{localappdata}\\' + DataFolderName" in uninstall
    assert "DataFolderName = 'PHOENIX Converter'" in text
    from app.utils.paths import APP_NAME
    assert APP_NAME == "PHOENIX Converter"
    script = _text("scripts/build_windows.ps1")
    assert '"/DAppVersion=$version"' in script and "$installer.sha256" in script


def test_ci_and_release_workflows_build_on_windows():
    ci = _text(".github/workflows/ci.yml")
    release = _text(".github/workflows/release.yml")
    for workflow in (ci, release):
        assert "runs-on: windows-latest" in workflow
        assert "./scripts/build_windows.ps1 -RequireInstaller" in workflow
    assert 'tags: ["v*"]' in release and "--prerelease" in release
    assert "__version__" in release  # the tag must match the app version
    assert "secrets.WINDOWS_CERT_PFX_BASE64" in release


def test_ffmpeg_stays_on_a_series_that_drives_older_nvidia_cards():
    # FFmpeg 9 requires NVENC API 13.1 (driver 610+); GTX 900/1000 stop at driver 580, so they
    # would never use the GPU. 8.1 was confirmed on a GTX 960 with driver 582.66.
    script = _text("scripts/build_windows.ps1")
    version = re.search(r'\$FfmpegVersion = "([\d.]+)"', script).group(1)
    assert int(version.split(".")[0]) <= 8

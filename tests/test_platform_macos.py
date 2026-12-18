"""Platform-specific behaviour: where data lives on each OS, and macOS file-open events."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from pdf_notes_reader import app
from pdf_notes_reader import notes as notes_module
from pdf_notes_reader.services import url_scheme


# --- data folder ---------------------------------------------------------------------------------


def test_frozen_mac_app_keeps_data_in_application_support(tmp_path) -> None:
    root = notes_module.app_data_root(platform="darwin", frozen=True, home=tmp_path)
    assert root == tmp_path / "Library" / "Application Support" / "PDFNest"


@pytest.mark.parametrize(("platform", "frozen"), [("darwin", False), ("win32", True), ("win32", False), ("linux", True)])
def test_other_builds_keep_data_next_to_the_program(platform, frozen, tmp_path) -> None:
    assert notes_module.app_data_root(platform=platform, frozen=frozen, home=tmp_path) == notes_module.app_base_dir()


def test_frozen_windows_exe_is_portable(monkeypatch, tmp_path) -> None:
    exe = tmp_path / "PDFNest" / "PDFNest.exe"
    exe.parent.mkdir()
    exe.touch()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe))
    monkeypatch.setattr(sys, "platform", "win32")
    assert notes_module.app_local_data_dir() == exe.parent / ".local-data"


def test_frozen_mac_app_defaults_outside_the_bundle(monkeypatch, tmp_path) -> None:
    exe = tmp_path / "PDFNest.app" / "Contents" / "MacOS" / "PDFNest"
    exe.parent.mkdir(parents=True)
    exe.touch()
    home = tmp_path / "home"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe))
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(Path, "home", lambda: home)
    monkeypatch.delenv("PDF_NOTES_READER_DATA_DIR", raising=False)
    support = home / "Library" / "Application Support" / "PDFNest"

    assert notes_module.app_local_data_dir() == support / ".local-data"
    assert notes_module.default_data_dir() == support / notes_module.STORAGE_DIR_NAME
    assert "PDFNest.app" not in str(notes_module.default_data_dir())


def test_data_dir_override_still_wins_on_mac(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setenv("PDF_NOTES_READER_DATA_DIR", str(tmp_path / "custom"))
    assert notes_module.default_data_dir() == tmp_path / "custom"


# --- pdfnest:// link registration ----------------------------------------------------------------


def test_only_windows_registers_links_itself() -> None:
    assert url_scheme.can_register("win32")
    assert not url_scheme.can_register("darwin")
    assert url_scheme.registration_hint("win32") == ""
    assert "macOS" in url_scheme.registration_hint("darwin")
    assert url_scheme.registration_hint("linux")


def test_set_registered_is_a_no_op_on_mac(monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")

    def fail(*_args, **_kwargs):
        raise AssertionError("the registry must not be touched on macOS")

    monkeypatch.setattr(url_scheme, "register", fail)
    monkeypatch.setattr(url_scheme, "registered_command", fail)
    url_scheme.set_registered(True)
    url_scheme.set_registered(False)


# --- macOS QFileOpenEvent ------------------------------------------------------------------------


def test_file_open_request_picks_pdfs_and_links() -> None:
    link = "pdfnest://open?path=%2FUsers%2Fme%2Fa%2Bb.pdf&page=3"
    assert app.file_open_request("pdfnest", link, "") == link
    assert app.file_open_request("file", "file:///Users/me/book.PDF", "/Users/me/book.PDF") == "/Users/me/book.PDF"
    assert app.file_open_request("file", "file:///Users/me/notes.txt", "/Users/me/notes.txt") is None
    assert app.file_open_request("https", "https://example.com/x.pdf", "") is None


def test_file_open_events_are_held_until_the_window_is_ready(qapp) -> None:
    from PySide6.QtCore import QCoreApplication, QUrl
    from PySide6.QtGui import QFileOpenEvent

    receiver = app.FileOpenReceiver()
    received: list[list[str]] = []
    receiver.requests_received.connect(received.append)
    qapp.installEventFilter(receiver)
    try:
        link = "pdfnest://open?path=%2Ftmp%2Fa%2Bb.pdf&page=2"
        QCoreApplication.sendEvent(qapp, QFileOpenEvent(QUrl(link)))
        QCoreApplication.sendEvent(qapp, QFileOpenEvent(QUrl.fromLocalFile("/tmp/book.pdf")))
        QCoreApplication.sendEvent(qapp, QFileOpenEvent(QUrl.fromLocalFile("/tmp/notes.txt")))
        assert received == []  # the window does not exist yet

        receiver.set_ready()
        assert len(received) == 1
        assert received[0][0] == link  # "+" stays encoded, so the path survives parse_qs
        assert Path(received[0][1]) == Path("/tmp/book.pdf")

        QCoreApplication.sendEvent(qapp, QFileOpenEvent(QUrl.fromLocalFile("/tmp/later.pdf")))
        assert len(received) == 2
        assert Path(received[1][0]) == Path("/tmp/later.pdf")
    finally:
        qapp.removeEventFilter(receiver)


# --- keyboard shortcuts --------------------------------------------------------------------------

from pdf_notes_reader import settings as settings_module  # noqa: E402
from pdf_notes_reader.shortcuts import platform_shortcut  # noqa: E402
from pdf_notes_reader.ui.constants import SELECTION_SHORTCUTS  # noqa: E402


def test_highlight_shortcut_avoids_hide_on_mac() -> None:
    # Cmd+H hides the app on macOS: the highlight shortcut becomes Control+Command+H, as in Preview.
    assert platform_shortcut("highlight_selection_shortcut", "Ctrl+H", platform="darwin") == "Meta+Ctrl+H"
    assert platform_shortcut("highlight_selection_shortcut", "Ctrl+H", platform="win32") == "Ctrl+H"


def test_reserved_mac_shortcut_without_mac_default_gets_control_added() -> None:
    assert platform_shortcut("underline_selection_shortcut", "Ctrl+M", platform="darwin") == "Meta+Ctrl+M"
    assert platform_shortcut("underline_selection_shortcut", "Alt+Ctrl+H", platform="darwin") == "Meta+Ctrl+Alt+H"


def test_no_default_shortcut_is_reserved_on_mac() -> None:
    defaults = {key: settings_module.DEFAULT_SETTINGS[key] for key in [*SELECTION_SHORTCUTS, "append_selection_shortcut"]}
    for key, text in defaults.items():
        mac = platform_shortcut(key, text, platform="darwin")
        assert mac == platform_shortcut(key, mac, platform="darwin"), key
    unchanged = {key for key, text in defaults.items() if platform_shortcut(key, text, platform="darwin") == text}
    assert unchanged == set(defaults) - {"highlight_selection_shortcut"}


def test_shortcuts_are_kept_per_computer() -> None:
    for key in [*SELECTION_SHORTCUTS, "append_selection_shortcut"]:
        assert key in settings_module.MACHINE_SETTINGS


from PySide6.QtGui import QKeySequence  # noqa: E402
from pdf_notes_reader.shortcuts import reserved_shortcut_notice  # noqa: E402
from pdf_notes_reader.ui.find_bar import find_keys_hint  # noqa: E402


def test_reserved_shortcut_notice_names_the_system_action_and_the_replacement(qapp) -> None:
    notice = reserved_shortcut_notice("highlight_selection_shortcut", "Ctrl+H", platform="darwin")
    assert "hides PDFNest" in notice
    assert notice.endswith(f"PDFNest uses {QKeySequence('Meta+Ctrl+H').toString(QKeySequence.NativeText)}.")
    assert reserved_shortcut_notice("highlight_selection_shortcut", "Ctrl+H", platform="win32") == ""
    assert reserved_shortcut_notice("underline_selection_shortcut", "Ctrl+U", platform="darwin") == ""


def test_settings_warn_when_a_reserved_mac_key_is_recorded(qapp, isolated_storage, tmp_path) -> None:
    from pdf_notes_reader.ui.settings_dialog import SettingsDialog

    isolated_storage.mkdir(parents=True, exist_ok=True)
    dialog = SettingsDialog(settings={}, themes={"beige": {}}, data_dir=isolated_storage, note_json_path=None,
                            markdown_dir=tmp_path / "md", theme_dir=tmp_path / "themes")
    # The dialog opens with this computer's values; start from what a Mac would show.
    for setting_key, other in dialog.selection_shortcut_edits.items():
        other.setKeySequence(QKeySequence(platform_shortcut(setting_key, other.keySequence().toString(QKeySequence.PortableText), "darwin")))
    edit = dialog.selection_shortcut_edits["underline_selection_shortcut"]
    edit.setKeySequence(QKeySequence("Ctrl+M"))
    dialog.update_reserved_shortcut_notice(platform="darwin")
    assert not dialog.reserved_shortcut_label.isHidden()
    assert "minimizes the window" in dialog.reserved_shortcut_label.text()
    edit.setKeySequence(QKeySequence("Ctrl+U"))
    dialog.update_reserved_shortcut_notice(platform="darwin")
    assert dialog.reserved_shortcut_label.isHidden()
    edit.setKeySequence(QKeySequence("Ctrl+M"))
    dialog.update_reserved_shortcut_notice(platform="win32")
    assert dialog.reserved_shortcut_label.isHidden()
    dialog.deleteLater()


def test_find_hints_mention_cmd_g_only_on_mac(qapp) -> None:
    assert find_keys_hint(previous=False, platform="win32") == "Enter, F3"
    assert find_keys_hint(previous=True, platform="win32") == "Shift+Enter, Shift+F3"
    mac_next = find_keys_hint(previous=False, platform="darwin")
    assert QKeySequence("Ctrl+G").toString(QKeySequence.NativeText) in mac_next
    assert QKeySequence("Ctrl+Shift+G").toString(QKeySequence.NativeText) in find_keys_hint(previous=True, platform="darwin")

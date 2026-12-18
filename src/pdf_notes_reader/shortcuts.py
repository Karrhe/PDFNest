"""Keyboard shortcuts that differ between Windows and macOS.

Qt writes shortcuts with ``Ctrl``, which on macOS means the Command key (and ``Meta`` the Control
key). Most Ctrl shortcuts therefore become the usual Command shortcuts on a Mac, but a few Command
shortcuts belong to macOS itself: Cmd+H hides the app, Cmd+M minimizes, Cmd+Q quits. A PDFNest
shortcut on one of those never fires on a Mac, and the key does the system action instead.

So on macOS such a shortcut is replaced by the Mac default of that action, which follows Preview
(Control+Command+H highlights there). The saved setting is left as it is: the shortcut settings are
kept per computer (see ``MACHINE_SETTINGS``), and a Windows value read on a Mac is only reinterpreted.
"""

from __future__ import annotations

import sys

from PySide6.QtGui import QKeySequence

# Command shortcuts macOS or Qt's application menu keep for themselves, written as Qt PortableText.
MAC_SYSTEM_ACTIONS: dict[str, str] = {
    "Ctrl+H": "hides PDFNest",
    "Alt+Ctrl+H": "hides the other apps",
    "Ctrl+M": "minimizes the window",
    "Ctrl+Q": "quits PDFNest",
    "Ctrl+,": "opens Settings",
    "Ctrl+Tab": "switches apps",
    "Ctrl+Space": "opens Spotlight",
    "Ctrl+`": "switches windows",
}
MAC_RESERVED_SHORTCUTS: frozenset[str] = frozenset(MAC_SYSTEM_ACTIONS)

# The Mac default of an action whose Windows default is reserved on macOS.
MAC_DEFAULT_SHORTCUTS: dict[str, str] = {
    "highlight_selection_shortcut": "Meta+Ctrl+H",  # Control+Command+H, as in Preview
}

# Used when a reserved shortcut has no Mac default of its own: the same key with Control added.
_MAC_FALLBACK_PREFIX = "Meta+"


def _portable(sequence: QKeySequence) -> str:
    return sequence.toString(QKeySequence.PortableText)


_RESERVED = frozenset(_portable(QKeySequence(text)) for text in MAC_RESERVED_SHORTCUTS)


def is_reserved_on_mac(text: str) -> bool:
    return _portable(QKeySequence(text)) in _RESERVED


def platform_shortcut(setting_key: str, text: str, platform: str | None = None) -> str:
    """The shortcut ``text`` of ``setting_key`` as this OS can use it (PortableText)."""
    platform = sys.platform if platform is None else platform
    portable = _portable(QKeySequence(text))
    if platform != "darwin" or portable not in _RESERVED:
        return portable
    replacement = MAC_DEFAULT_SHORTCUTS.get(setting_key)
    if replacement is None or is_reserved_on_mac(replacement):
        replacement = _MAC_FALLBACK_PREFIX + portable
    return _portable(QKeySequence(replacement))


_SYSTEM_ACTIONS = {_portable(QKeySequence(text)): action for text, action in MAC_SYSTEM_ACTIONS.items()}


def reserved_shortcut_notice(setting_key: str, text: str, platform: str | None = None) -> str:
    """On macOS, why ``text`` will not be used and what is used instead; empty when it is usable."""
    platform = sys.platform if platform is None else platform
    portable = _portable(QKeySequence(text))
    if platform != "darwin" or portable not in _RESERVED:
        return ""
    used = platform_shortcut(setting_key, portable, platform)
    return f"{shortcut_label(portable)} {_SYSTEM_ACTIONS[portable]} on macOS, so PDFNest uses {shortcut_label(used)}."


def shortcut_label(text: str) -> str:
    """The shortcut as this OS shows it: ``Ctrl+Shift+S`` on Windows, ``⇧⌘S`` on a Mac."""
    return QKeySequence(text).toString(QKeySequence.NativeText)

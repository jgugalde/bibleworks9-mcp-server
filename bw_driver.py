"""Drive a running copy of BibleWorks 9 through Windows UI automation.

BibleWorks has no programming interface, so this module works the program the
way a person does: it types into the command line (BibleWorks' own CCCLEDIT
control, which must only receive keystrokes), presses Enter, uses the search
panel's Copy menu, and copies the rich-text Browse and Analysis panes.

Everything runs under one lock: BibleWorks has a single window and a single
command line, so two calls at once would trip over each other.
"""

from __future__ import annotations

import ctypes
import logging
import os
import re
import threading
import time
import warnings
from ctypes import wintypes

warnings.filterwarnings("ignore", category=UserWarning, module="pywinauto")

import psutil  # noqa: E402
import pywinauto.mouse  # noqa: E402
import win32api  # noqa: E402
import win32clipboard  # noqa: E402
import win32con  # noqa: E402
import win32gui  # noqa: E402
import win32process  # noqa: E402
from pywinauto import Application  # noqa: E402
from pywinauto.controls.hwndwrapper import HwndWrapper  # noqa: E402
from pywinauto.keyboard import send_keys  # noqa: E402

import bwgreek  # noqa: E402
import rtf_text  # noqa: E402

log = logging.getLogger("bibleworks")
user32 = ctypes.windll.user32

EXE_NAME = os.environ.get("BW_EXE", "bw900.exe").lower()
RESTORE_CLIPBOARD = os.environ.get("BW_RESTORE_CLIPBOARD", "1") != "0"
# Optional override: the Copy button's position as "x,y" from the main window's top-left corner.
COPY_BUTTON_XY = os.environ.get("BW_COPY_BUTTON_XY", "")

MN_GETHMENU = 0x01E1
MF_BYPOSITION = 0x400
MF_SEPARATOR = 0x800
MF_POPUP = 0x10
WM_SETTEXT = 0x000C
WM_GETTEXT = 0x000D
WM_GETTEXTLENGTH = 0x000E

# Items of the search panel's Copy menu, top to bottom (used if labels can't be read).
COPY_MENU = [
    "repeat last copy command",
    "copy verse list + text",
    "copy selected results list verse",
    "copy browse window verses",
    "popup copy window",
    "copy verse list (no text)",
    "copy format options",
]

LOCK = threading.RLock()


class BWError(Exception):
    """A problem the caller should see in plain words."""


class GUITHREADINFO(ctypes.Structure):
    """Windows GUITHREADINFO structure, used to find which BibleWorks control has keyboard focus."""
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("hwndActive", wintypes.HWND),
        ("hwndFocus", wintypes.HWND),
        ("hwndCapture", wintypes.HWND),
        ("hwndMenuOwner", wintypes.HWND),
        ("hwndMoveSize", wintypes.HWND),
        ("hwndCaret", wintypes.HWND),
        ("rcCaret", wintypes.RECT),
    ]


# Explicit prototypes so handles and pointers are passed correctly on 64-bit Python.
LRESULT = ctypes.c_ssize_t
user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.SendMessageW.restype = LRESULT
user32.GetGUIThreadInfo.argtypes = [wintypes.DWORD, ctypes.POINTER(GUITHREADINFO)]
user32.GetGUIThreadInfo.restype = wintypes.BOOL
user32.GetMenuItemCount.argtypes = [wintypes.HMENU]
user32.GetMenuItemCount.restype = ctypes.c_int
user32.GetMenuState.argtypes = [wintypes.HMENU, wintypes.UINT, wintypes.UINT]
user32.GetMenuState.restype = wintypes.UINT
user32.GetMenuStringW.argtypes = [wintypes.HMENU, wintypes.UINT, wintypes.LPWSTR, ctypes.c_int, wintypes.UINT]
user32.GetMenuStringW.restype = ctypes.c_int
user32.GetOpenClipboardWindow.argtypes = []
user32.GetOpenClipboardWindow.restype = wintypes.HWND


def _addr(buf) -> int:
    """Memory address of a ctypes buffer, for passing it in a window message."""
    return ctypes.cast(buf, ctypes.c_void_p).value or 0


# ---------------------------------------------------------------- helpers ---
def _find_pid() -> int:
    """Process id of the running BibleWorks (``EXE_NAME``); BWError when it is not running."""
    for proc in psutil.process_iter(["pid", "name"]):
        if (proc.info.get("name") or "").lower() == EXE_NAME:
            return proc.info["pid"]
    raise BWError("BibleWorks 9 is not running. Open it, then try again.")


def _top_windows(pid: int, visible_only: bool = True) -> list[int]:
    """Top-level windows of process ``pid`` (only visible ones unless ``visible_only`` is False)."""
    found: list[int] = []

    def cb(hwnd, _):
        if visible_only and not win32gui.IsWindowVisible(hwnd):
            return True
        if win32process.GetWindowThreadProcessId(hwnd)[1] == pid:
            found.append(hwnd)
        return True

    win32gui.EnumWindows(cb, None)
    return found


def _children(hwnd: int) -> list[int]:
    """All descendant windows (controls) of ``hwnd``; an empty list if the window is gone."""
    found: list[int] = []

    def cb(child, _):
        found.append(child)
        return True

    try:
        win32gui.EnumChildWindows(hwnd, cb, None)
    except win32gui.error:
        pass
    return found


def _rect(hwnd: int) -> tuple[int, int, int, int]:
    """Screen rectangle (left, top, right, bottom) of a window."""
    return win32gui.GetWindowRect(hwnd)


def _area(hwnd: int) -> int:
    """Area of a window in pixels (0 for an empty rectangle)."""
    left, top, right, bottom = _rect(hwnd)
    return max(0, right - left) * max(0, bottom - top)


def _get_text(hwnd: int) -> str:
    """Text of a control, read with WM_GETTEXT (works between 64-bit Python and 32-bit BibleWorks)."""
    length = user32.SendMessageW(hwnd, WM_GETTEXTLENGTH, 0, 0)
    buf = ctypes.create_unicode_buffer(length + 2)
    user32.SendMessageW(hwnd, WM_GETTEXT, length + 1, _addr(buf))
    return buf.value




# Longest wait for one copy while BibleWorks shows its progress window (seconds).
COPY_MAX_WAIT = float(os.environ.get("BW_COPY_MAX_WAIT", "300"))

# Status text of a finished search.
FINAL_STATUS = re.compile(r"\d[\d,]*\s+verses?\b|\bno match", re.I)

# Window class of the word-completion list that opens under the command line.
WORD_LIST_CLASSES = ("POPUPWORDLISTMENU",)


def _escape_keys(text: str) -> str:
    """Escape the characters send_keys treats as special (``+ ^ % ~ ( ) { } [ ]``) so they are typed as is."""
    return "".join("{%s}" % c if c in "+^%~(){}[]" else c for c in text)


def _clip_seq() -> int:
    """The clipboard's change counter: it goes up every time any program writes to the clipboard."""
    return win32clipboard.GetClipboardSequenceNumber()


def _open_clipboard() -> None:
    """Open the clipboard, retrying for about a second while another program holds it."""
    for _ in range(20):
        try:
            win32clipboard.OpenClipboard()
            return
        except Exception:
            time.sleep(0.05)
    raise BWError("Could not open the Windows clipboard (another program is holding it).")


def _read_clipboard() -> dict:
    """Return the clipboard's text, HTML and RTF (empty strings when absent)."""
    formats = {
        "html": win32clipboard.RegisterClipboardFormat("HTML Format"),
        "rtf": win32clipboard.RegisterClipboardFormat("Rich Text Format"),
    }
    _open_clipboard()
    try:
        out = {"text": "", "html": "", "rtf": ""}
        if win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
            out["text"] = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT) or ""
        for key, fmt in formats.items():
            if win32clipboard.IsClipboardFormatAvailable(fmt):
                raw = win32clipboard.GetClipboardData(fmt)
                if isinstance(raw, bytes):
                    raw = raw.decode("utf-8" if key == "html" else "latin-1", "replace")
                out[key] = str(raw).rstrip("\x00")
        return out
    finally:
        win32clipboard.CloseClipboard()


# Clipboard formats that hold GDI handles rather than memory. They can't be copied as bytes;
# Windows rebuilds CF_BITMAP and the like from CF_DIB, which is kept.
_GDI_FORMATS = {
    win32con.CF_BITMAP, win32con.CF_METAFILEPICT, win32con.CF_PALETTE, win32con.CF_ENHMETAFILE,
    win32con.CF_OWNERDISPLAY, win32con.CF_DSPBITMAP, win32con.CF_DSPMETAFILEPICT,
    win32con.CF_DSPENHMETAFILE,
}


def _save_clipboard() -> list[tuple[int, bytes]] | None:
    """Copy everything on the clipboard (text, formatting, images, copied files ...).

    Returns (format, bytes) pairs, an empty list for an empty clipboard, or None when
    restoring is turned off or the clipboard can't be read.
    """
    if not RESTORE_CLIPBOARD:
        return None
    try:
        _open_clipboard()
    except BWError:
        return None
    saved: list[tuple[int, bytes]] = []
    seen = 0
    try:
        fmt = 0
        while True:
            fmt = win32clipboard.EnumClipboardFormats(fmt)
            if not fmt:
                break
            seen += 1
            if fmt in _GDI_FORMATS or 0x0200 <= fmt <= 0x03FF:  # private and GDI-object ranges
                continue
            try:
                data = win32clipboard.GetGlobalMemory(win32clipboard.GetClipboardDataHandle(fmt))
            except Exception:
                continue
            saved.append((fmt, data))
        if seen and not saved and win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
            # Nothing could be copied as raw memory: keep at least the text.
            saved.append((win32con.CF_UNICODETEXT, win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)))
    finally:
        win32clipboard.CloseClipboard()
    return saved


def _restore_clipboard(saved: list[tuple[int, bytes]] | None) -> None:
    """Put back what _save_clipboard copied (an empty list empties the clipboard)."""
    if saved is None:
        return
    _open_clipboard()
    try:
        win32clipboard.EmptyClipboard()
        for fmt, data in saved:
            try:
                win32clipboard.SetClipboardData(fmt, data)
            except Exception as exc:
                log.warning("could not restore clipboard format %s: %s", fmt, exc)
    finally:
        win32clipboard.CloseClipboard()


def truncate(text: str, max_chars: int) -> str:
    """Cut ``text`` at ``max_chars`` characters (0 means no limit), saying how much was cut."""
    if max_chars and len(text) > max_chars:
        return text[:max_chars] + f"\n… [cut at {max_chars} of {len(text)} characters]"
    return text


# ----------------------------------------------------------------- driver ---
class BibleWorks:
    """Drives one running BibleWorks 9 window, the way a person would.

    Use the shared instance ``BW``. Methods that act on BibleWorks hold ``LOCK``, so requests
    run one at a time; the connection is re-made if BibleWorks is restarted.
    """

    def __init__(self) -> None:
        self.pid: int | None = None
        self.main = None
        self.cmd_hwnd: int | None = None

    # -- window & focus ---------------------------------------------------
    def connect(self):
        """Find BibleWorks' main window and return it as a pywinauto wrapper (reconnecting after a restart)."""
        pid = _find_pid()
        if pid != self.pid or self.main is None or not win32gui.IsWindow(self.main.handle):
            self.pid = pid
            self.cmd_hwnd = None
            app = Application(backend="win32").connect(process=pid)
            candidates = [h for h in _top_windows(pid) if win32gui.GetWindowText(h).startswith("BibleWorks")]
            if not candidates:
                raise BWError("Found BibleWorks running but not its main window. Is a dialog box open?")
            self.main = app.window(handle=max(candidates, key=_area)).wrapper_object()
        return self.main

    def focus(self) -> None:
        """Bring BibleWorks to the front, restoring it if minimized, so keystrokes reach it."""
        main = self.connect()
        if main.is_minimized():
            main.restore()
        try:
            main.set_focus()
        except Exception as exc:  # focus stealing can be refused; keys may still land
            log.warning("set_focus failed: %s", exc)
        time.sleep(0.15)

    def _main_rect(self):
        """Screen rectangle of BibleWorks' main window."""
        return _rect(self.connect().handle)

    def _focused_hwnd(self) -> int | None:
        """The BibleWorks control that has keyboard focus, or None."""
        tid, _ = win32process.GetWindowThreadProcessId(self.connect().handle)
        info = GUITHREADINFO(cbSize=ctypes.sizeof(GUITHREADINFO))
        if not user32.GetGUIThreadInfo(tid, ctypes.byref(info)):
            return None
        return info.hwndFocus or None

    def _visible_children(self, class_pattern: str) -> list[int]:
        """Visible controls of the main window whose class name matches the regex ``class_pattern``."""
        pat = re.compile(class_pattern, re.I)
        return [
            h for h in _children(self.connect().handle)
            if win32gui.IsWindowVisible(h) and pat.search(win32gui.GetClassName(h))
        ]

    # -- dialogs and popups ----------------------------------------------
    def _popups(self) -> set[int]:
        """BibleWorks' other top-level windows: dialogs, menus, the word list, tooltips."""
        main = self.connect().handle
        return {h for h in _top_windows(self.pid) if h != main}

    def _dialog_info(self, hwnd: int) -> tuple[str, dict[str, int]]:
        """A dialog's message text, and its buttons as {lower-case label without '&': button handle}."""
        texts, buttons = [], {}
        for child in _children(hwnd):
            cls = win32gui.GetClassName(child)
            txt = win32gui.GetWindowText(child)
            if not txt:
                continue
            if re.search(r"button", cls, re.I):
                buttons[txt.replace("&", "").strip().lower()] = child
            else:
                texts.append(txt.strip())
        return " ".join(t for t in texts if t), buttons

    def _is_dialog(self, hwnd: int) -> bool:
        """True for a visible standard (``#32770``) or BibleWorks (``BWDialog``) dialog window."""
        return win32gui.GetClassName(hwnd) in ("#32770", "BWDialog") and win32gui.IsWindowVisible(hwnd)

    def _press(self, dialog: int, button: int) -> None:
        """Press a button of a BibleWorks dialog.

        A posted BM_CLICK is ignored when the dialog is not the active window, which is the
        case once the server has brought the main window forward. So the dialog is sent the
        button's own command (WM_COMMAND with its control ID), which works either way; if the
        dialog is still there, it is activated and the button clicked as a fallback.
        """
        ctrl_id = win32gui.GetDlgCtrlID(button) & 0xFFFF
        win32api.PostMessage(dialog, win32con.WM_COMMAND, ctrl_id, button)
        time.sleep(0.3)
        if win32gui.IsWindow(dialog) and win32gui.IsWindowVisible(dialog):
            try:
                HwndWrapper(dialog).set_focus()
            except Exception:
                pass
            win32api.PostMessage(button, win32con.BM_CLICK, 0, 0)

    def handle_dialogs(self, transfer_only: bool = False) -> list[str]:
        """Answer BibleWorks' own prompts (standard #32770 and its own BWDialog).

        "Ready to transfer N verses" is answered Yes. Any other message is read and
        closed with No, Cancel, Close or OK, in that order (never Yes), or with Escape when no button can be
        seen. A window whose only button is Cancel is a progress window and is left
        alone: closing it cancels the work in progress. With transfer_only (used while
        a copy is running) every window except the transfer prompt is left alone,
        because BibleWorks shows a short-lived window of its own while it copies.
        """
        notes = []
        for hwnd in self._popups():
            if not self._is_dialog(hwnd):
                continue
            text, buttons = self._dialog_info(hwnd)
            text = " ".join(text.split())
            low = text.lower()
            if "transfer" in low and "yes" in buttons:
                self._press(hwnd, buttons["yes"])
                notes.append(f"Answered Yes to: {text}")
                time.sleep(0.3)
                continue
            if transfer_only:
                continue
            if set(buttons) == {"cancel"} or (not text and not buttons):
                continue  # progress window, or a window still being built
            # Never accept: No before Cancel (a settings window's OK would save it), OK only when alone.
            close = next((buttons[b] for b in ("no", "cancel", "close", "ok") if b in buttons), None)
            if close is not None:
                self._press(hwnd, close)
            else:
                # No readable buttons: Escape closes a message without accepting anything.
                try:
                    HwndWrapper(hwnd).set_focus()
                except Exception:
                    pass
                send_keys("{ESC}")
            time.sleep(0.4)
            if win32gui.IsWindow(hwnd) and win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                raise BWError(
                    f"BibleWorks has a dialog open that the server could not close: '{title}' {text} "
                    f"(buttons: {', '.join(buttons) or 'none found'}). Close it and try again."
                )
            notes.append(f"BibleWorks said: {text or win32gui.GetWindowText(hwnd)}")
        return notes

    # -- status -------------------------------------------------------------
    def _status_labels(self) -> list[str]:
        """Texts of the BWStatic labels along the bottom of the window, left to right.

        The first shows the result of the last search ("165 verses, 18 forms, 177 hits
        0.06 secs"); the second shows the search version. GetWindowText reads the stored
        caption without sending the control a message.
        """
        left, top, right, bottom = self._main_rect()
        labels = []
        for h in self._visible_children(r"^BWStatic$"):
            l, t, r, b = _rect(h)
            if t > bottom - 80:
                labels.append((l, win32gui.GetWindowText(h).strip()))
        return [text for _, text in sorted(labels)]

    def status_text(self) -> str:
        """The status bar's first label: the last search's counts, e.g. '12 verses, 3 forms, 13 hits 0.02 secs'."""
        labels = self._status_labels()
        return labels[0] if labels else ""

    def search_version(self) -> str:
        """The status bar's second label: the current search version, e.g. 'KJV'."""
        labels = self._status_labels()
        return labels[1] if len(labels) > 1 else ""

    def browse_header(self) -> list[str]:
        """Texts of the combo boxes above the Browse window (reference, version, book, chapter, verse)."""
        left, top, right, bottom = self._main_rect()
        width, height = right - left, bottom - top
        found = []
        for h in self._visible_children(r"^ComboBox"):
            l, t, r, b = _rect(h)
            if left + width * 0.15 < l < left + width * 0.75 and t < top + height * 0.2:
                txt = "".join(c for c in _get_text(h) if c.isprintable()).strip()
                if txt and txt != "?" and (len(txt) > 1 or txt.isdigit()):
                    found.append((t, l, txt))
        return [txt for _, _, txt in sorted(found)]

    def status(self) -> dict:
        """Summary for ``bw_status``: window title, status labels, search version and Browse header."""
        with LOCK:
            main = self.connect()
            return {
                "running": True,
                "window_title": main.window_text(),
                "status_bar": self.status_text(),
                "search_version": self.search_version(),
                "status_labels": self._status_labels(),
                "browse_header": self.browse_header(),
            }

    # -- command line ---------------------------------------------------------
    def _is_edit(self, hwnd: int | None) -> bool:
        """True if ``hwnd`` is an edit-type control."""
        return bool(hwnd) and bool(re.search(r"edit", win32gui.GetClassName(hwnd), re.I))

    def find_command_line(self) -> int:
        """The command-line control (cached).

        Normally the ``CCCLEDIT`` control. Otherwise the control that gets focus when Escape is
        pressed (BibleWorks' own shortcut), and as a last resort the edit control in the
        command line's usual place.
        """
        if self.cmd_hwnd and win32gui.IsWindow(self.cmd_hwnd) and win32gui.IsWindowVisible(self.cmd_hwnd):
            return self.cmd_hwnd
        known = self._visible_children(r"^CCCLEDIT$")
        if known:
            self.cmd_hwnd = known[0]
            return known[0]
        self.focus()
        # BibleWorks puts the cursor in the command line when Escape is pressed.
        send_keys("{ESC}")
        time.sleep(0.3)
        hwnd = self._focused_hwnd()
        if hwnd and not self._is_edit(hwnd) and re.search(r"combo", win32gui.GetClassName(hwnd), re.I):
            hwnd = win32gui.FindWindowEx(hwnd, 0, None, None) or hwnd
        if not self._is_edit(hwnd):
            hwnd = self._command_line_by_position()
        if not hwnd:
            raise BWError("Could not find the BibleWorks command line. Run bw_inspect and share the result.")
        self.cmd_hwnd = hwnd
        return hwnd

    def _command_line_by_position(self) -> int | None:
        """Fallback: the topmost wide edit control in the upper-left of the window, where the command line sits."""
        left, top, right, bottom = self._main_rect()
        width, height = right - left, bottom - top
        best = None
        for h in self._visible_children(r"edit"):
            l, t, r, b = _rect(h)
            if l < left + width * 0.15 and t < top + height * 0.3 and (r - l) > 60:
                if best is None or t < _rect(best)[1]:
                    best = h
        return best

    def _word_list_open(self) -> bool:
        """True while the word-completion list (``POPUPWORDLISTMENU``) is showing."""
        return any(win32gui.GetClassName(h) in WORD_LIST_CLASSES for h in self._popups())

    def _close_word_list(self) -> None:
        """Close the word-completion list if it is showing, so Enter runs the typed text.

        Only the word list is closed: Escape on the command line with no list open
        clears the whole line, so any other window (the WORDTIP gloss that follows the
        mouse, a list that already closed by itself) must not trigger it.
        """
        for _ in range(2):
            if not self._word_list_open():
                return
            send_keys("{ESC}")
            time.sleep(0.2)

    def run_command(self, command: str, wait_for_status: bool = True, timeout: float = 10.0) -> dict:
        """Enter one line in the command line and press Enter."""
        with LOCK:
            hwnd = self.find_command_line()
            self.focus()
            notes = self.handle_dialogs()
            before_status = self.status_text()
            send_keys("{ESC}")  # BibleWorks' own shortcut to the command line
            time.sleep(0.2)
            if self._focused_hwnd() != hwnd:
                HwndWrapper(hwnd).set_keyboard_focus()

            # Clear the line, then type the command key by key. Typing matters: in a Greek
            # or Hebrew version BibleWorks only treats a leading "." as "search" when it is
            # typed; text put in directly is read as Greek (where "." is an accent).
            # Only keystrokes reach the command line: a direct select-all message closed
            # BibleWorks in testing.
            send_keys("{END}+{HOME}{DEL}")
            send_keys(_escape_keys(command), with_spaces=True, pause=0.02)
            time.sleep(0.35)
            self._close_word_list()
            send_keys("{ENTER}")

            has_status = bool(before_status) or bool(self.status_text())
            if wait_for_status and has_status:
                more, changed = self._wait_for_status(before_status, timeout)
            else:
                more, changed = self._settle(2.0 if wait_for_status else 0.8), None
            notes += more

            said = [n for n in notes if n.startswith("BibleWorks said:")]
            result = {
                "command": command,
                "status_bar": self.status_text(),
                "status_changed": changed,
                "notes": notes,
            }
            if said:
                result["bibleworks_message"] = said[-1][len("BibleWorks said: "):]
            return result

    def _settle(self, seconds: float) -> list[str]:
        """Answer dialogs for ``seconds``, for commands that change no status text; returns the notes."""
        notes: list[str] = []
        deadline = time.time() + seconds
        while time.time() < deadline:
            notes += self.handle_dialogs()
            time.sleep(0.2)
        return notes

    def _wait_for_status(self, before: str, timeout: float) -> tuple[list[str], bool]:
        """Wait up to ``timeout`` seconds for a finished search status different from ``before``.

        Returns (notes, changed): changed is True when new results arrived, and False when
        BibleWorks answered with a message or nothing changed in time.
        """
        notes: list[str] = []
        deadline = time.time() + timeout
        while time.time() < deadline:
            notes += self.handle_dialogs()
            if any(n.startswith("BibleWorks said:") for n in notes):
                return notes, False  # BibleWorks answered with a message instead of results
            current = self.status_text()
            # Accept only a finished search's status ("N verses ..." or "No Matches ..."): a
            # large search first shows an in-between text, which must not be taken as the result.
            if current and current != before and FINAL_STATUS.search(current):
                time.sleep(0.2)
                return notes, True
            time.sleep(0.2)
        return notes, False

    # -- Copy menu -------------------------------------------------------
    def _find_copy_button(self):
        """The search panel's Copy button: its window handle, or screen (x, y) to click when
        ``BW_COPY_BUTTON_XY`` is set or no button labelled Copy is found.
        """
        left, top, right, bottom = self._main_rect()
        if COPY_BUTTON_XY:
            x, y = (int(v) for v in COPY_BUTTON_XY.split(","))
            return (left + x, top + y)
        width = right - left
        for h in _children(self.connect().handle):
            if not win32gui.IsWindowVisible(h):
                continue
            if re.match(r"\s*copy\b", win32gui.GetWindowText(h), re.I):
                l, t, r, b = _rect(h)
                if l < left + width * 0.3:
                    return h
        # Fall back to the spot just under the right end of the command line.
        cmd = self.find_command_line()
        l, t, r, b = _rect(cmd)
        return (r - 20, b + 12)

    def _menu_windows(self) -> list[int]:
        """BibleWorks' open popup menus (window class ``#32768``)."""
        return [h for h in _top_windows(self.pid) if win32gui.GetClassName(h) == "#32768"]

    def _wait_menu(self, count_before: int, timeout: float = 3.0) -> int:
        """Wait for a new popup menu to open and return it; BWError after ``timeout`` seconds."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            menus = self._menu_windows()
            if len(menus) > count_before:
                time.sleep(0.15)
                return menus[0]
            time.sleep(0.05)
        raise BWError("The Copy menu did not open.")

    @staticmethod
    def _menu_labels(menu_hwnd: int) -> list[str | None]:
        """Labels of an open menu's items in order (lower case, None for separators), read from its HMENU."""
        hmenu = user32.SendMessageW(menu_hwnd, MN_GETHMENU, 0, 0)
        if not hmenu:
            return []
        labels: list[str | None] = []
        for i in range(user32.GetMenuItemCount(hmenu)):
            state = user32.GetMenuState(hmenu, i, MF_BYPOSITION)
            if state != 0xFFFFFFFF and state & MF_SEPARATOR and not state & MF_POPUP:
                labels.append(None)
                continue
            buf = ctypes.create_unicode_buffer(256)
            user32.GetMenuStringW(hmenu, i, buf, 256, MF_BYPOSITION)
            labels.append(buf.value.replace("&", "").split("\t")[0].strip().lower())
        return labels

    @staticmethod
    def _steps_to(labels: list[str | None], wanted: str, fallback: int) -> int:
        """Number of Down presses (from no selection) to reach `wanted`."""
        if labels and any(labels):
            steps = 0
            for label in labels:
                if label is None:
                    continue
                steps += 1
                if label.startswith(wanted):
                    return steps
        return fallback + 1

    @staticmethod
    def _verse_lines(text: str) -> int:
        """Count lines that start a verse ("NKJ John 3:16 ..." or "(John 3:16 NKJ) ...")."""
        return sum(1 for line in text.splitlines() if re.match(r"\s*\(?\S+(\s\S+)*?\s\d+:\d+", line))

    def copy_verses_with_text(self, expected: int | None = None) -> str:
        """Copy Verse List + Text, checking nothing went missing.

        BibleWorks sometimes hands over a shortened plain-text copy. The same copy also
        carries rich text, so take whichever is more complete, and copy once more if
        fewer verses arrived than the search found.
        """
        best = ""
        for attempt in range(2):
            data = self.copy_from_menu("copy verse list + text", True, return_all=True)
            candidates = [data.get("text", "")]
            if data.get("rtf"):
                try:
                    candidates.append(rtf_text.rtf_to_text(data["rtf"])[0])
                except Exception as exc:
                    log.warning("RTF conversion failed: %s", exc)
            text = max(candidates, key=lambda t: (self._verse_lines(t), len(t)))
            if (self._verse_lines(text), len(text)) > (self._verse_lines(best), len(best)):
                best = text
            if not expected or self._verse_lines(best) >= expected:
                break
            time.sleep(0.5)
        return best

    def copy_from_menu(self, item: str, to_clipboard_submenu: bool, timeout: float = 60.0, return_all: bool = False):
        """Run an item of the search panel's Copy menu and return what it put on the clipboard."""
        with LOCK:
            self.focus()
            saved = _save_clipboard()
            seq = _clip_seq()
            menus_before = len(self._menu_windows())
            button = self._find_copy_button()
            if isinstance(button, tuple):
                pywinauto.mouse.click(coords=button)
            else:
                HwndWrapper(button).click_input()
            menu = self._wait_menu(menus_before)

            send_keys("{DOWN %d}" % self._steps_to(self._menu_labels(menu), item, COPY_MENU.index(item)))
            if to_clipboard_submenu:
                send_keys("{RIGHT}")
                time.sleep(0.25)
                menus = self._menu_windows()
                sub = [m for m in menus if m != menu]
                labels = self._menu_labels(sub[0]) if sub else []
                steps = self._steps_to(labels, "copy to clipboard", 0) - 1
                if steps > 0:
                    send_keys("{DOWN %d}" % steps)
            send_keys("{ENTER}")

            try:
                data = self._wait_clipboard(seq, timeout)
            finally:
                if saved is not None:
                    self._restore_later(saved)
            return data if return_all else data["text"]

    def _progress_windows(self) -> list[tuple[int, int]]:
        """BibleWorks' progress windows ("Now transferring N references..."): a dialog whose
        only button is Cancel. Returns (window, Cancel button) pairs."""
        found = []
        for hwnd in self._popups():
            if self._is_dialog(hwnd):
                _, buttons = self._dialog_info(hwnd)
                if set(buttons) == {"cancel"}:
                    found.append((hwnd, buttons["cancel"]))
        return found

    def cancel_progress(self) -> bool:
        """Press Cancel on any BibleWorks progress window. True if one was open."""
        windows = self._progress_windows()
        for window, cancel in windows:
            self._press(window, cancel)
        if windows:
            time.sleep(0.5)
        return bool(windows)

    def _wait_clipboard(self, seq: int, timeout: float) -> dict:
        """Wait for the copy to reach the clipboard.

        Long copies run at about 50 references a second behind a progress window, so the
        wait goes on past `timeout` while that window is open, up to COPY_MAX_WAIT. If the
        copy still has not arrived, BibleWorks' copy is cancelled so it is not left running.
        """
        start = time.time()
        deadline = start + timeout
        while True:
            self.handle_dialogs(transfer_only=True)
            if _clip_seq() != seq:
                return self._stable_clipboard(max(deadline, time.time() + 5))
            now = time.time()
            if now >= deadline:
                if now - start < COPY_MAX_WAIT and self._progress_windows():
                    time.sleep(0.5)
                    continue
                if self.cancel_progress():
                    raise BWError(
                        f"BibleWorks was still copying after {int(now - start)} seconds, so the copy "
                        "was cancelled. Narrow the search or copy fewer verses."
                    )
                raise BWError("BibleWorks did not copy anything (no results, or the menu changed).")
            time.sleep(0.15)

    def _stable_clipboard(self, deadline: float, quiet: float = 1.2) -> dict:
        """Read the clipboard once, after BibleWorks has stopped writing to it.

        BibleWorks writes a long copy in several pieces. Opening the clipboard while it
        is between pieces makes its next write fail and the copy stops short, so this
        only watches the clipboard's change counter and which window has it open,
        and reads it a single time once nothing has changed for `quiet` seconds.
        """
        last_seq = _clip_seq()
        last_change = time.time()
        hard_stop = deadline + 30
        while time.time() < hard_stop:
            self.handle_dialogs(transfer_only=True)
            seq = _clip_seq()
            busy = bool(user32.GetOpenClipboardWindow())
            if seq != last_seq or busy:
                last_seq, last_change = seq, time.time()
            elif time.time() - last_change >= quiet:
                break
            time.sleep(0.1)
        return _read_clipboard()

    def set_version(self, code: str) -> dict:
        """Switch the search version and check the version label at the bottom changed."""
        code = code.strip()
        with LOCK:
            result = self.run_command(code, wait_for_status=False)
            for attempt in range(2):
                current = self.search_version().strip()
                if current.lower() == code.lower():
                    result["search_version"] = current
                    return result
                if attempt == 0 and "bibleworks_message" not in result:
                    time.sleep(0.5)
                    result = self.run_command(code, wait_for_status=False)
            result["search_version"] = self.search_version().strip()
            result["warning"] = (
                f"Asked for version '{code}' but BibleWorks shows '{result['search_version']}'. "
                "Check the code is a version installed in BibleWorks."
            )
            return result

    def _restore_later(self, saved) -> None:
        """Put the user's clipboard back after a copy; a failure is logged, never raised."""
        try:
            _restore_clipboard(saved)
        except Exception as exc:
            log.warning("could not restore clipboard: %s", exc)

    # -- rich-text panes (Analysis, Browse) ------------------------------
    def _text_panes(self) -> list[int]:
        """Visible rich-text (``TerClass``) controls: the Browse window and the Analysis pane."""
        return self._visible_children(r"^TerClass$")

    def _analysis_pane(self) -> int | None:
        """The Analysis pane: the rightmost rich-text control in the right part of the window."""
        left, _, right, _ = self._main_rect()
        panes = [h for h in self._text_panes() if _rect(h)[0] > left + (right - left) * 0.55]
        return max(panes, key=lambda h: _rect(h)[0]) if panes else None

    def _browse_pane(self) -> int | None:
        """The Browse window: the largest rich-text control in the middle of the window."""
        left, _, right, _ = self._main_rect()
        width = right - left
        panes = [h for h in self._text_panes() if left + width * 0.1 < _rect(h)[0] < left + width * 0.55]
        return max(panes, key=_area) if panes else None

    def _copy_pane(self, pane: int) -> dict:
        """Select all in a pane, copy it, and return the clipboard formats."""
        self.focus()
        saved = _save_clipboard()
        try:
            seq = _clip_seq()
            HwndWrapper(pane).set_keyboard_focus()
            time.sleep(0.15)
            send_keys("^a^c")
            try:
                data = self._wait_clipboard(seq, 3)
            except BWError:
                # Keyboard focus didn't take; click an empty strip at the pane's top edge.
                l, t, r, b = _rect(pane)
                pywinauto.mouse.click(coords=(r - 30, t + 3))
                time.sleep(0.15)
                seq = _clip_seq()
                send_keys("^a^c")
                data = self._wait_clipboard(seq, 3)
            send_keys("{ESC}")  # drop the selection and go back to the command line
            return data
        finally:
            if saved is not None:
                self._restore_later(saved)

    @staticmethod
    def _convert(data: dict) -> dict:
        """Turn a pane copy into Unicode text.

        Prefers the RTF (it names each run's font, so Greek and Hebrew are known), then the
        HTML, then a guess from the plain text; ``greek_detection`` says which was used.
        """
        if data.get("rtf"):
            text, found = rtf_text.rtf_to_text(data["rtf"])
            if text:
                return {"text": text, "greek_detection": "font" if found else "none found"}
        if data.get("html"):
            text, found = bwgreek.html_to_text(data["html"].split("<!--StartFragment-->")[-1])
            if found:
                return {"text": text, "greek_detection": "font"}
        return {"text": bwgreek.convert_mixed_text(data.get("text", "")), "greek_detection": "guess"}

    def read_analysis(self) -> dict:
        """Copy the Analysis pane and return its text in Unicode, with the pane's heading (e.g. 'BNM Morphology + Gingrich')."""
        with LOCK:
            self.connect()
            pane = self._analysis_pane()
            if not pane:
                raise BWError("Could not find the Analysis pane. Is the right-hand column hidden?")
            heading = ""
            for h in self._visible_children(r"^Static$"):
                if _rect(h)[0] > _rect(pane)[0] - 20 and _rect(h)[1] < _rect(pane)[1]:
                    heading = win32gui.GetWindowText(h).strip()
            result = self._convert(self._copy_pane(pane))
            if heading:
                result["heading"] = heading
            return result

    # -- diagnostics ---------------------------------------------------------
    def inspect(self, max_items: int = 300) -> str:
        """A report of BibleWorks' windows and controls (class, text, position), for troubleshooting."""
        with LOCK:
            main = self.connect()
            left, top, right, bottom = self._main_rect()
            lines = [
                f"Main window: '{main.window_text()}' class={win32gui.GetClassName(main.handle)} "
                f"rect=({left},{top},{right},{bottom}) pid={self.pid}",
                f"Status bar: {self.status_text()!r}",
                f"Focused control: {self._describe(self._focused_hwnd())}",
                "Visible controls (class | text | rect relative to window):",
            ]
            for h in _children(main.handle)[:max_items * 3]:
                if not win32gui.IsWindowVisible(h):
                    continue
                lines.append("  " + self._describe(h, (left, top)))
                if len(lines) > max_items:
                    lines.append("  … (cut)")
                    break
            others = [h for h in self._popups()]
            if others:
                lines.append("Other BibleWorks windows:")
                for h in others:
                    lines.append("  " + self._describe(h))
                    lines += ["      " + self._describe(c) for c in _children(h)[:40]]
            return "\n".join(lines)

    @staticmethod
    def _describe(hwnd: int | None, origin=(0, 0)) -> str:
        """One line describing a window: handle, class, text and rectangle relative to ``origin``."""
        if not hwnd:
            return "(none)"
        l, t, r, b = _rect(hwnd)
        text = win32gui.GetWindowText(hwnd).replace("\n", " ")[:50]
        return f"{hwnd:#x} {win32gui.GetClassName(hwnd)} | {text!r} | ({l - origin[0]},{t - origin[1]},{r - origin[0]},{b - origin[1]})"


BW = BibleWorks()

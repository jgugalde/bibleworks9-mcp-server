"""Robustness and clipboard checks (tests 7 and 8). BibleWorks 9 must be open.

    .venv\\Scripts\\python test_robust.py      or double-click run_robust.bat

Clipboard (test 8): puts plain text, formatted text, a small image and nothing at all on the
clipboard in turn, runs a search or passage each time, and checks the clipboard is unchanged.
Awkward states (test 7): BibleWorks minimized, a BibleWorks message left open, the mouse
moving over the Browse window during a search, and BibleWorks not found.

It moves the mouse and minimizes BibleWorks: leave the keyboard and mouse alone while it runs.
Your own clipboard is saved first and put back at the end.
Everything printed is also saved to robust_output.txt (git-ignored).
"""

import os
import struct
import sys
import threading
import time
import traceback

import win32api
import win32clipboard
import win32con
import win32gui
from pywinauto.keyboard import send_keys

import bw_driver
from bw_driver import BW, BWError
import server

HERE = os.path.dirname(os.path.abspath(__file__))
_log = open(os.path.join(HERE, "robust_output.txt"), "w", encoding="utf-8")
HTML_FORMAT = win32clipboard.RegisterClipboardFormat("HTML Format")


def say(text=""):
    """Print a line and save it to robust_output.txt."""
    print(text)
    _log.write(text + "\n")
    _log.flush()


def step(name, fn):
    """Run one check, print its result or error, and return True if it passed."""
    say(f"\n=== {name}")
    try:
        say(str(fn())[:1500])
        return True
    except BWError as exc:
        say(f"FAILED: {exc}")
    except Exception as exc:
        say(f"ERROR: {type(exc).__name__}: {exc}")
        _log.write(traceback.format_exc())
    return False


def expect(value, wanted):
    """Fail the check unless ``value`` equals ``wanted``."""
    if value != wanted:
        raise BWError(f"expected {wanted!r}, got {value!r}")
    return f"{value!r} as expected"


# -- clipboard helpers --------------------------------------------------------
def clip_set(items):
    """Replace the clipboard with {format: data}."""
    bw_driver._open_clipboard()
    try:
        win32clipboard.EmptyClipboard()
        for fmt, data in items.items():
            win32clipboard.SetClipboardData(fmt, data)
    finally:
        win32clipboard.CloseClipboard()


def clip_get(fmt):
    """The clipboard's data in format ``fmt``, or None when it has none."""
    bw_driver._open_clipboard()
    try:
        if not win32clipboard.IsClipboardFormatAvailable(fmt):
            return None
        return win32clipboard.GetClipboardData(fmt)
    finally:
        win32clipboard.CloseClipboard()


def clip_count():
    """How many formats are on the clipboard."""
    bw_driver._open_clipboard()
    try:
        try:
            return win32clipboard.CountClipboardFormats()
        except win32clipboard.error:
            return 0  # pywin32 raises when the count is 0
    finally:
        win32clipboard.CloseClipboard()


def tiny_image():
    """A 2x2 24-bit bitmap in CF_DIB form (header + padded rows)."""
    header = struct.pack("<IiiHHIIiiII", 40, 2, 2, 1, 24, 0, 16, 2835, 2835, 0, 0)
    pixels = bytes([0, 0, 255, 0, 255, 0, 0, 0, 255, 0, 0, 255, 255, 255, 0, 0])
    return header + pixels


def verses(result):
    """Verse count of a bw_search result, or a failure that shows the server's error."""
    if not result.get("ok"):
        raise BWError(f"the search failed: {result.get('error')}")
    return result["counts"].get("verses")


def after_tool(items, tool, settle=1.0):
    """Put items on the clipboard, run a tool, then report which formats survived."""
    clip_set(items)
    result = tool()
    if not result.get("ok"):
        raise BWError(f"the tool itself failed: {result.get('error')}")
    time.sleep(settle)
    return {fmt: clip_get(fmt) == data for fmt, data in items.items()}


# -- the checks ---------------------------------------------------------------
def leftover_message():
    """Leave BibleWorks' 'Could not find the verse reference' message open, then search."""
    BW.focus()
    send_keys("{ESC}")
    time.sleep(0.2)
    send_keys("{END}+{HOME}{DEL}")
    send_keys("xyz", pause=0.02)
    time.sleep(0.4)
    BW._close_word_list()
    send_keys("{ENTER}")
    time.sleep(1.5)
    opened = [h for h in BW._popups() if BW._is_dialog(h)]
    if not opened:
        raise BWError("could not set up the test: BibleWorks showed no message")
    result = server.bw_search(".faith", version="kjv")
    still_open = [h for h in opened if win32gui.IsWindow(h) and win32gui.IsWindowVisible(h)]
    return expect((verses(result), len(still_open)), (231, 0))


def minimized():
    """Minimize BibleWorks, then search: the search must still work."""
    win32gui.ShowWindow(BW.connect().handle, win32con.SW_MINIMIZE)
    time.sleep(1.0)
    result = server.bw_search(".faith", version="kjv")
    return expect(verses(result), 231)


def mouse_moving(runs=3):
    """Run a Greek morphology search ``runs`` times while the mouse moves over the Browse window."""
    pane = BW._browse_pane()
    left, top, right, bottom = bw_driver._rect(pane)
    stop = threading.Event()

    def wiggle():
        """Move the mouse around the Browse window until told to stop."""
        i = 0
        while not stop.is_set():
            x = left + 40 + (i * 37) % max(1, right - left - 80)
            y = top + 60 + (i * 23) % max(1, bottom - top - 120)
            win32api.SetCursorPos((x, y))
            i += 1
            time.sleep(0.15)

    thread = threading.Thread(target=wiggle, daemon=True)
    thread.start()
    try:
        counts = [verses(server.bw_search(".πιστεύω@via*", version="bnm")) for _ in range(runs)]
    finally:
        stop.set()
        thread.join()
    return expect(counts, [52] * runs)


def not_running():
    """Pretend BibleWorks is not running: bw_status must say so clearly."""
    saved = (bw_driver.EXE_NAME, BW.pid, BW.main)
    bw_driver.EXE_NAME = "no-such-program.exe"
    BW.pid = BW.main = None
    try:
        result = server.bw_status()
    finally:
        bw_driver.EXE_NAME, BW.pid, BW.main = saved
    return expect((result["ok"], "not running" in result.get("error", "")), (False, True))


def main():
    """Run all checks, then put the user's clipboard back."""
    users_clipboard = bw_driver._save_clipboard()
    say(f"Saved your clipboard ({len(users_clipboard or [])} formats); it is put back at the end.")
    marker = "BibleWorks clipboard test: ünïcödé ἀγάπη חֶסֶד"
    html = b"Version:0.9\r\nStartHTML:0\r\nEndHTML:0\r\nStartFragment:0\r\nEndFragment:0\r\n<b>bold</b>\x00"
    try:
        results = [
            step("Clipboard: plain Unicode text kept after a search",
                 lambda: expect(after_tool({win32con.CF_UNICODETEXT: marker},
                                           lambda: server.bw_search(".grace", version="kjv")),
                                {win32con.CF_UNICODETEXT: True})),
            step("Clipboard: formatted text (HTML + text) kept after a search with verse text",
                 lambda: expect(after_tool({win32con.CF_UNICODETEXT: marker, HTML_FORMAT: html},
                                           lambda: server.bw_search("'love one another", version="nkj", include_text=True)),
                                {win32con.CF_UNICODETEXT: True, HTML_FORMAT: True})),
            step("Clipboard: an image kept after a passage",
                 lambda: expect(after_tool({win32con.CF_DIB: tiny_image()},
                                           lambda: server.bw_goto("Rom 8:28-30", version="kjv")),
                                {win32con.CF_DIB: True})),
            step("Clipboard: an empty clipboard stays empty after a search",
                 lambda: (clip_set({}), server.bw_search(".grace", version="kjv"), time.sleep(1.0),
                          expect(clip_count(), 0))[-1]),
            step("BibleWorks minimized: search still works", minimized),
            step("A BibleWorks message left open: it is closed and the search runs", leftover_message),
            step("Mouse moving over the Browse window during a Greek morphology search (3 runs)", mouse_moving),
            step("BibleWorks not found: reported clearly", not_running),
        ]
        say(f"\n{sum(results)} of {len(results)} checks passed.")
    finally:
        bw_driver._restore_clipboard(users_clipboard)
        say("Your clipboard was put back. Saved robust_output.txt.")


if __name__ == "__main__":
    sys.exit(main())

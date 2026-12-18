"""Watch the clipboard while BibleWorks copies a verse list, to see why copies come out short.

    .venv\\Scripts\\python diag_copy.py

Runs the NKJ search 'love one another (12 verses), starts Copy Verse List + Text, and for
8 seconds records every clipboard change and which program has the clipboard open, without
opening it itself. Then reads the result once. Output is printed and saved to
diag_output.txt. Your clipboard is not restored afterwards.
"""

import ctypes
import os
import time
import winreg

import psutil
import win32clipboard
import win32gui
import win32process
from pywinauto.keyboard import send_keys

from bw_driver import BW, _read_clipboard

HERE = os.path.dirname(os.path.abspath(__file__))
out = open(os.path.join(HERE, "diag_output.txt"), "w", encoding="utf-8")
user32 = ctypes.windll.user32
user32.GetOpenClipboardWindow.restype = ctypes.c_void_p


def say(text=""):
    """Print a line and save it to the output file."""
    print(text)
    out.write(text + "\n")
    out.flush()


def who(hwnd):
    """Program name and window class of ``hwnd``, e.g. 'bw900.exe (#32770)'."""
    if not hwnd:
        return "-"
    try:
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        name = psutil.Process(pid).name()
    except Exception:
        name = "?"
    return f"{name} ({win32gui.GetClassName(hwnd)})"


def clipboard_history_setting():
    """Windows' clipboard-history setting (Win+V) from the registry, or 'not set'."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Clipboard") as key:
            return winreg.QueryValueEx(key, "EnableClipboardHistory")[0]
    except OSError:
        return "not set"


def other_clipboard_programs():
    """Running clipboard managers and text expanders that could interfere with copies."""
    names = {"ditto.exe", "clipclip.exe", "clipboardfusion.exe", "clipx.exe", "1clipboard.exe",
             "copyq.exe", "clipjump.exe", "arsclip.exe", "clipmate.exe", "phrase express.exe",
             "phraseexpress.exe", "textexpander.exe", "beeftext.exe", "launchy.exe", "powertoys.exe",
             "powertoys.advancedpaste.exe"}
    return sorted({p.info["name"] for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() in names})


say(f"Windows clipboard history (Win+V) enabled: {clipboard_history_setting()}")
say(f"Clipboard-related programs running: {other_clipboard_programs() or 'none found'}")

BW.set_version("nkj")
say("Search: " + BW.run_command("'love one another")["status_bar"])

# Open the Copy menu and choose Copy Verse List + Text > Copy to Clipboard, as the server does.
BW.focus()
menus_before = len(BW._menu_windows())
button = BW._find_copy_button()
if isinstance(button, tuple):
    import pywinauto.mouse
    pywinauto.mouse.click(coords=button)
else:
    from pywinauto.controls.hwndwrapper import HwndWrapper
    HwndWrapper(button).click_input()
menu = BW._wait_menu(menus_before)
send_keys("{DOWN %d}" % BW._steps_to(BW._menu_labels(menu), "copy verse list + text", 1))
send_keys("{RIGHT}")
time.sleep(0.25)

seq0 = win32clipboard.GetClipboardSequenceNumber()
t0 = time.time()
send_keys("{ENTER}")
last_seq, last_owner = seq0, None
say("\nTime   change  clipboard held by")
while time.time() - t0 < 8:
    seq = win32clipboard.GetClipboardSequenceNumber()
    owner = who(user32.GetOpenClipboardWindow())
    if seq != last_seq or owner != last_owner:
        say(f"{time.time() - t0:5.2f}s  {seq - seq0:+4d}    {owner}")
        last_seq, last_owner = seq, owner
    time.sleep(0.01)

data = _read_clipboard()
lines = [l for l in data["text"].splitlines() if l.startswith("NKJ ")]
say(f"\nClipboard writes during the copy: {last_seq - seq0}")
say(f"Verse lines in the plain text: {len(lines)} of 12")
say(f"Rich text present: {bool(data['rtf'])}, length {len(data['rtf'])}")
say("\n--- text ---\n" + data["text"][:3000])
say("Saved diag_output.txt")

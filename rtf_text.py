"""Extract text from RTF, keeping track of which font each character is in.

BibleWorks' Browse and Analysis panes copy as RTF. Greek in those panes uses the
BibleWorks Greek font (BWGRKL), so knowing the font of each run lets us convert
exactly the Greek parts to Unicode and leave English alone.
"""

from __future__ import annotations

import re

import bwgreek

# Groups whose content is not document text.
_SKIP_DESTINATIONS = {
    "colortbl", "stylesheet", "info", "pict", "object", "header", "footer", "headerl", "headerr",
    "footerl", "footerr", "listtable", "listoverridetable", "rsidtbl", "generator", "themedata",
    "colorschememapping", "latentstyles", "datastore", "xmlnstbl", "mmathpr", "fldinst",
    "filetbl", "revtbl", "pgdsctbl", "xe", "tc", "bkmkstart", "bkmkend", "nonshppict",
}

# RTF \fcharset number -> Windows code page for \'hh bytes in that font.
_CHARSET_CODEPAGE = {
    0: "cp1252", 1: "cp1252", 2: "cp1252", 161: "cp1253", 162: "cp1254", 177: "cp1255",
    178: "cp1256", 186: "cp1257", 204: "cp1251", 238: "cp1250", 222: "cp874",
}

_TOKEN = re.compile(
    r"\\([a-zA-Z]+)(-?\d+)? ?"      # control word with optional number and delimiter space
    r"|\\'([0-9a-fA-F]{2})"          # hex-escaped byte
    r"|\\(.)"                         # control symbol
    r"|([{}])"                        # group start / end
    r"|([\r\n]+)"                     # raw line breaks (ignored)
    r"|([^\\{}\r\n]+)",               # plain text
    re.S,
)


def rtf_runs(rtf: str) -> list[tuple[str, str]]:
    """Return [(text, font name)] runs of the document body."""
    fonts: dict[int, str] = {}
    codepages: dict[int, str] = {}
    runs: list[tuple[str, str]] = []
    # state: font number, skipping?, unicode skip count, in font table?
    stack: list[dict] = []
    state = {"font": None, "skip": False, "uc": 1, "fonttbl": False}
    font_def: int | None = None
    font_name: list[str] = []
    pending_skip = 0
    group_start = False

    def emit(text: str) -> None:
        """Add a run of text: to the font name while reading the font table, otherwise to the
        output; first drops the fallback characters that follow a ``\\uN`` escape.
        """
        nonlocal pending_skip
        if pending_skip:
            cut = min(pending_skip, len(text))
            text = text[cut:]
            pending_skip -= cut
        if not text or state["skip"]:
            return
        if state["fonttbl"]:
            font_name.append(text)
            return
        name = fonts.get(state["font"], "") if state["font"] is not None else ""
        runs.append((text, name))

    for m in _TOKEN.finditer(rtf):
        word, num, hexbyte, symbol, brace, newline, text = m.groups()
        if brace == "{":
            stack.append(dict(state))
            group_start = True
            continue
        if brace == "}":
            if state["fonttbl"] and font_def is not None:
                name = "".join(font_name).strip().rstrip(";").strip()
                if name:
                    fonts[font_def] = name
                font_def, font_name = None, []
            state = stack.pop() if stack else state
            group_start = False
            continue
        if newline:
            continue
        if word:
            low = word.lower()
            if group_start and (low in _SKIP_DESTINATIONS):
                state["skip"] = True
            group_start = False
            if low == "fonttbl":
                state["fonttbl"] = True
            elif low == "f" and num is not None:
                if state["fonttbl"]:
                    font_def, font_name = int(num), []
                else:
                    state["font"] = int(num)
            elif low == "fcharset" and num is not None and state["fonttbl"] and font_def is not None:
                codepages[font_def] = _CHARSET_CODEPAGE.get(int(num), "cp1252")
            elif low == "uc" and num is not None:
                state["uc"] = int(num)
            elif low == "u" and num is not None:
                code = int(num)
                emit(chr(code + 65536 if code < 0 else code))
                pending_skip = state["uc"]
            elif low in ("par", "line", "sect", "page", "row"):
                emit("\n")
            elif low == "tab":
                emit("\t")
            elif low == "cell":
                emit("\t")
            elif low in ("emdash",):
                emit("—")
            elif low in ("endash",):
                emit("–")
            elif low in ("lquote", "rquote"):
                emit("‘" if low == "lquote" else "’")
            elif low in ("ldblquote", "rdblquote"):
                emit("“" if low == "ldblquote" else "”")
            continue
        if symbol is not None:
            if symbol == "*":
                if group_start:
                    state["skip"] = True
                continue
            group_start = False
            if symbol in "\\{}":
                emit(symbol)
            elif symbol == "~":
                emit("\u00a0")
            elif symbol == "_":
                emit("-")
            continue
        group_start = False
        if hexbyte:
            codepage = codepages.get(state["font"], "cp1252") if state["font"] is not None else "cp1252"
            emit(bytes([int(hexbyte, 16)]).decode(codepage, "replace"))
            continue
        if text:
            if state["fonttbl"] and font_def is None:
                continue
            emit(text)
    return runs


def rtf_to_text(rtf: str) -> tuple[str, bool]:
    """Plain text with BibleWorks Greek-font runs converted to Unicode.

    Returns (text, found_greek_font).
    """
    out: list[str] = []
    found = False
    buf: list[str] = []
    buf_greek = False

    def flush() -> None:
        """Write the buffered run, converting it from BibleWorks' Greek font when that is its font."""
        if buf:
            chunk = "".join(buf)
            out.append(bwgreek.bw_to_unicode(chunk) if buf_greek else chunk)
            buf.clear()

    for text, font in rtf_runs(rtf):
        greek = bool(re.search(r"bwgrk|greek", font, re.I))
        found |= greek
        if greek != buf_greek:
            flush()
            buf_greek = greek
        buf.append(text)
    flush()
    result = "".join(out)
    result = re.sub(r"[ \t]+\n", "\n", result)
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result.strip(), found

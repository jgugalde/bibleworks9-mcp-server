"""Convert BibleWorks legacy Greek font text (BWGRKL encoding) to Unicode.

BibleWorks 9 shows Greek in its own fonts. Text copied from panes such as the
Analysis window keeps the font's ASCII codes, for example ``o[j`` for ὅς.
Verse exports (Copy Verse List + Text) are already Unicode and need no change.

Accent and breathing keys follow the letter they belong to. On capitals they
come before the letter (``VEn`` = Ἐν).
"""

from __future__ import annotations

import re
import unicodedata
from html.parser import HTMLParser

_LAT = "abgdezhqiklmnxoprsjtufcyw"
_GRK = "αβγδεζηθικλμνξοπρσςτυφχψω"
LOWER = dict(zip(_LAT, _GRK))
UPPER = {c.upper(): g.upper() for c, g in zip(_LAT, _GRK) if c != "j"}
LETTERS = {**LOWER, **UPPER}
_GREEK_LETTERS = set(LETTERS.values())

SMOOTH, ROUGH = "\u0313", "\u0314"
ACUTE, GRAVE, CIRC = "\u0301", "\u0300", "\u0342"
IOTA_SUB, DIAERESIS = "\u0345", "\u0308"
ELISION = "\u1fbd"  # ᾽ as used in BibleWorks' own Unicode exports

MARKS = {
    "v": SMOOTH,
    "`": ROUGH,
    ",": ACUTE,
    ".": GRAVE,
    "/": CIRC,
    ";": SMOOTH + ACUTE,
    "'": SMOOTH + GRAVE,
    "=": SMOOTH + CIRC,
    "[": ROUGH + ACUTE,
    "]": ROUGH + GRAVE,
    "-": ROUGH + CIRC,
    "|": IOTA_SUB,
    "+": DIAERESIS,
}
# Punctuation inside a run that is known to be Greek.
PUNCT = {"(": ",", "Å": ".", ":": "·", "?": ";"}


_VOWELS = set("αεηιουωΑΕΗΙΟΥΩ")


def bw_to_unicode(text: str, punct: bool = True) -> str:
    """Convert a string written in the BWGRKL font encoding to Unicode Greek.

    Breathings and accents attach only to a vowel (breathings also to rho) that has
    no accent yet; anywhere else the key is read as ordinary punctuation, so a comma
    after ``o[j`` stays a comma.
    """
    out: list[str] = []
    pending = ""  # marks written before a capital letter
    last_base = ""  # Greek letter the next mark would attach to ("" = none)
    accented = False
    n = len(text)

    def literal(ch: str) -> str:
        """A character outside a Greek word: Greek punctuation (``PUNCT``) when ``punct`` is on, else as is."""
        return PUNCT.get(ch, ch) if punct else ch

    for i, ch in enumerate(text):
        nxt = text[i + 1] if i + 1 < n else ""
        if ch in LETTERS:
            out.append(LETTERS[ch])
            last_base, accented = LETTERS[ch], False
            if pending:
                out.append(pending)
                pending, accented = "", True
            continue
        if ch == "V":
            if nxt in UPPER and not last_base:
                pending += SMOOTH
            else:
                out.append(ELISION)
                last_base = ""
            continue
        if ch in MARKS:
            mark = MARKS[ch]
            if last_base:
                if ch == "|":
                    ok = last_base in "αηωΑΗΩ"
                elif ch == "+":
                    ok = last_base in "ιυΙΥ"
                else:
                    ok = not accented and (last_base in _VOWELS or (ch in "v`" and last_base in "ρΡ"))
                if ok:
                    out.append(mark)
                    if ch not in "|+":
                        accented = True
                    continue
            elif nxt in UPPER:
                pending += mark
                continue
            out.append(literal(ch))
            last_base = ""
            continue
        out.append(literal(ch))
        last_base = ""
    return unicodedata.normalize("NFC", "".join(out))


# ---------------------------------------------------------------- reverse ---
_REV_LETTERS = {g: c for c, g in LETTERS.items()}
_REV_MARKS = {
    (SMOOTH,): "v", (ROUGH,): "`", (ACUTE,): ",", (GRAVE,): ".", (CIRC,): "/",
    (SMOOTH, ACUTE): ";", (SMOOTH, GRAVE): "'", (SMOOTH, CIRC): "=",
    (ROUGH, ACUTE): "[", (ROUGH, GRAVE): "]", (ROUGH, CIRC): "-",
    (DIAERESIS,): "+",
}


def unicode_to_bw_variants(word: str) -> list[str]:
    """Spell a Unicode Greek word in BWGRKL codes.

    Returns a few variants, because BibleWorks is not consistent about whether
    the iota subscript comes before or after the accent.
    """
    decomposed = unicodedata.normalize("NFD", word)
    groups: list[tuple[str, list[str]]] = []
    for ch in decomposed:
        if unicodedata.combining(ch) and groups:
            groups[-1][1].append(ch)
        else:
            groups.append((ch, []))
    a, b = [], []
    for base, marks in groups:
        latin = _REV_LETTERS.get(base)
        if latin is None:
            a.append(base)
            b.append(base)
            continue
        iota = IOTA_SUB in marks
        rest = tuple(m for m in marks if m != IOTA_SUB)
        diac = _REV_MARKS.get(rest, "")
        if base.isupper() and diac:
            prefix = "V" if diac == "v" else diac
            a.append(prefix + latin + ("|" if iota else ""))
            b.append(prefix + latin + ("|" if iota else ""))
        else:
            a.append(latin + diac + ("|" if iota else ""))
            b.append(latin + ("|" if iota else "") + diac)
    variants = ["".join(a), "".join(b)]
    return list(dict.fromkeys(variants))


# ----------------------------------------------------- mixed plain text ---
_TOKEN = re.compile(r"[A-Za-z`'\[\]|=/;,.\-+]*[A-Za-z][A-Za-z`'\[\]|=/;,.\-+]*")
_ENGLISH_ABBR = {"e.g.", "i.e.", "cf.", "etc.", "viz.", "lit.", "ibid.", "vs.", "ca.", "a.d.", "b.c."}


def _looks_bw_greek(tok: str) -> bool:
    """Guess whether a word is BWGRKL-encoded Greek. Marks must sit on lowercase vowels."""
    if tok.lower() in _ENGLISH_ABBR or not re.search(r"[a-z]", tok):
        return False
    if re.search(r"[aehiouw][\[\]|=`;\-/]", tok):  # e.g. o[j, w-n, h=n, w|, ei;per
        return True
    if re.search(r"[aehiouw][,.][a-z]", tok):  # accent inside a word: lo,goj, me.n
        return True
    if re.search(r"[aehiouw]v[a-z]", tok) and re.search(r"([aehiouw][,./]|j$|[a-z]V$)", tok):
        return True  # avnti, eivj, evfV
    if re.match(r"^V[AEHIOUW][a-z]", tok):  # VEn
        return True
    return False


def convert_mixed_text(text: str) -> str:
    """Best-effort conversion of plain text that mixes English and BWGRKL Greek.

    Plain text has no font information, so this guesses word by word. Prefer
    ``html_to_text`` when HTML with font names is available.
    """
    return _TOKEN.sub(lambda m: bw_to_unicode(m.group(0), punct=False) if _looks_bw_greek(m.group(0)) else m.group(0), text)


# ------------------------------------------------------------------ HTML ---
_BLOCK = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "hr"}


class _FontAwareParser(HTMLParser):
    """HTML parser that converts only the text set in BibleWorks' Greek font, following the font tags."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, str]] = []  # (tag, script) script: "" | "greek" | "hebrew"
        self.parts: list[str] = []
        self.saw_font_markers = False

    @staticmethod
    def _script_from_attrs(attrs: list[tuple[str, str | None]]) -> str:
        """'greek', 'hebrew' or 'latin' from a tag's font attributes, or '' when it names no font."""
        blob = " ".join(f"{k}={v}" for k, v in attrs if v).lower()
        if re.search(r"bwgrk|greek|grk", blob):
            return "greek"
        if re.search(r"bwheb|hebrew|heb\b", blob):
            return "hebrew"
        if re.search(r"face=|font-family", blob):
            return "latin"
        return ""

    def _current(self) -> str:
        """Script of the innermost open tag that names one ('' outside any font tag)."""
        for _, script in reversed(self.stack):
            if script:
                return script
        return ""

    def handle_starttag(self, tag, attrs):
        """Note the tag's font, and start a new line for block tags."""
        if tag in _BLOCK:
            self.parts.append("\n")
        if tag in ("br", "hr", "img", "meta", "link", "input"):
            return
        script = self._script_from_attrs(attrs)
        if script in ("greek", "hebrew"):
            self.saw_font_markers = True
        self.stack.append((tag, "" if script == "latin" and not self._current() else script))

    def handle_endtag(self, tag):
        """Close the tag (and any unclosed tags inside it), and end the line for block tags."""
        if tag in _BLOCK:
            self.parts.append("\n")
        for idx in range(len(self.stack) - 1, -1, -1):
            if self.stack[idx][0] == tag:
                del self.stack[idx:]
                break

    def handle_data(self, data):
        """Keep text, converting it to Unicode when it is in the Greek font."""
        if self._current() == "greek":
            self.parts.append(bw_to_unicode(data))
        else:
            self.parts.append(data)


def html_to_text(html: str) -> tuple[str, bool]:
    """Turn HTML from a BibleWorks pane into text, converting Greek-font runs.

    Returns (text, used_font_markers). When the HTML names no Greek font, the
    caller should fall back to ``convert_mixed_text`` on plain text.
    """
    parser = _FontAwareParser()
    parser.feed(html)
    parser.close()
    text = "".join(parser.parts)
    text = re.sub(r"[ \t\r\f\v]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip(), parser.saw_font_markers

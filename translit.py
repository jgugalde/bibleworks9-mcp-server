"""Turn Greek and Hebrew written in Unicode into BibleWorks command-line transliteration.

BibleWorks' command line takes Greek and Hebrew as Latin keys (checked in BibleWorks 9):
  Greek  a b g d e z h q i k l m n x o p r s/j t u f c y w   (θ=q χ=c ψ=y ω=w η=h ς=j)
  Hebrew a b g d h w z x j y k l m n s [ p c q r f v t        (ח=x ט=j ע=[ צ=c שׂ=f שׁ=v)
Searches ignore accents, breathings and vowel points, so those are dropped. Hebrew is
written in reading order and BibleWorks adds final letter forms itself.
Everything that is not Greek or Hebrew script (search syntax, wildcards, morphology
codes after @, Latin text) is left exactly as it is.
"""

from __future__ import annotations

import re
import unicodedata

_GREEK = dict(zip("αβγδεζηθικλμνξοπρσςτυφχψω", "abgdezhqiklmnxoprsjtufcyw"))
_GREEK.update({"ϲ": "s", "ϐ": "b", "ϑ": "q", "ϕ": "f", "ϖ": "p", "ϱ": "r", "ϰ": "k"})

_HEBREW = {
    "א": "a", "ב": "b", "ג": "g", "ד": "d", "ה": "h", "ו": "w", "ז": "z", "ח": "x", "ט": "j",
    "י": "y", "כ": "k", "ך": "k", "ל": "l", "מ": "m", "ם": "m", "נ": "n", "ן": "n", "ס": "s",
    "ע": "[", "פ": "p", "ף": "p", "צ": "c", "ץ": "c", "ק": "q", "ר": "r", "ת": "t",
}
SHIN_DOT, SIN_DOT = "\u05c1", "\u05c2"

_GREEK_RUN = re.compile(r"[\u0370-\u03ff\u1f00-\u1fff][\u0370-\u03ff\u1f00-\u1fff\u0300-\u036f]*")
_HEBREW_RUN = re.compile(r"[\u05d0-\u05ea\ufb1d-\ufb4f][\u0591-\u05c7\u05d0-\u05ea\ufb1d-\ufb4f]*")


def _greek(word: str) -> str:
    """One Greek word in BibleWorks transliteration, without accents or breathings."""
    out = []
    for ch in unicodedata.normalize("NFD", word.lower()):
        if unicodedata.combining(ch):
            continue
        out.append(_GREEK.get(ch, "" if ch in "\u1fbd\u1fbf\u1ffe\u0384\u0385" else ch))
    return "".join(out)


def _hebrew(word: str) -> str:
    """One Hebrew word in BibleWorks transliteration, without vowel points (sin and shin told apart)."""
    word = unicodedata.normalize("NFD", word)
    out = []
    for i, ch in enumerate(word):
        if ch == "ש":
            # Sin when the next marks include a sin dot; otherwise shin (the common case).
            j = i + 1
            marks = ""
            while j < len(word) and unicodedata.combining(word[j]):
                marks += word[j]
                j += 1
            out.append("f" if SIN_DOT in marks else "v")
        elif ch in _HEBREW:
            out.append(_HEBREW[ch])
        elif ch == "\u05be":  # maqaf joins words; treat as a space
            out.append(" ")
        # other Hebrew marks (vowels, cantillation, dagesh) are dropped
    return "".join(out)


def needs_conversion(query: str) -> bool:
    """True if the query contains Greek or Hebrew letters."""
    return bool(_GREEK_RUN.search(query) or _HEBREW_RUN.search(query))


def to_bibleworks(query: str) -> str:
    """Replace Greek and Hebrew script in a command line with BibleWorks transliteration."""
    query = unicodedata.normalize("NFC", query)
    query = _GREEK_RUN.sub(lambda m: _greek(m.group(0)), query)
    query = _HEBREW_RUN.sub(lambda m: _hebrew(m.group(0)), query)
    return query

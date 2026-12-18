"""Spanish book names for bw_goto.

BibleWorks' command line only takes English book names and abbreviations, whatever the
search version (Joh 3:16 works in R60, Juan 3:16 does not). These are the names used by the
Reina-Valera and most Spanish Bibles, matched without accents or case.
"""

from __future__ import annotations

import re
import unicodedata

# Spanish name (accents removed, lower case) -> BibleWorks abbreviation.
SPANISH_BOOKS = {
    "genesis": "Gen", "exodo": "Exo", "levitico": "Lev", "numeros": "Num",
    "deuteronomio": "Deu", "josue": "Jos", "jueces": "Jdg", "rut": "Rut",
    "samuel": "Sam", "reyes": "Ki", "cronicas": "Chr", "esdras": "Ezr",
    "nehemias": "Neh", "ester": "Est", "job": "Job", "salmos": "Psa", "salmo": "Psa",
    "proverbios": "Pro", "eclesiastes": "Ecc", "cantares": "Sol",
    "cantar de los cantares": "Sol", "isaias": "Isa", "jeremias": "Jer",
    "lamentaciones": "Lam", "ezequiel": "Eze", "daniel": "Dan", "oseas": "Hos",
    "joel": "Joe", "amos": "Amo", "abdias": "Oba", "jonas": "Jon", "miqueas": "Mic",
    "nahum": "Nah", "habacuc": "Hab", "sofonias": "Zep", "hageo": "Hag",
    "zacarias": "Zec", "malaquias": "Mal",
    "mateo": "Mat", "marcos": "Mar", "lucas": "Luk", "juan": "Joh", "hechos": "Act",
    "romanos": "Rom", "corintios": "Cor", "galatas": "Gal", "efesios": "Eph",
    "filipenses": "Phi", "colosenses": "Col", "tesalonicenses": "Th", "timoteo": "Ti",
    "tito": "Tit", "filemon": "Phm", "hebreos": "Heb", "santiago": "Jam",
    "pedro": "Pe", "judas": "Jud", "apocalipsis": "Rev",
}

# Numbered books: "1 Corintios" -> "1Co", "2 Reyes" -> "2Ki", "1 Juan" -> "1Jo".
_NUMBERED = {"Sam": "Sa", "Ki": "Ki", "Chr": "Ch", "Cor": "Co", "Th": "Th", "Ti": "Ti",
             "Pe": "Pe", "Joh": "Jo"}

_REF = re.compile(r"^\s*(?:(?P<num>[1-3])\s*)?(?P<name>[^\d:]+?)\s*(?P<rest>\d.*)?$")


def _plain(text: str) -> str:
    """Lower case without accents or a trailing period: 'Génesis.' -> 'genesis'."""
    text = unicodedata.normalize("NFD", text)
    return "".join(c for c in text if unicodedata.category(c) != "Mn").lower().strip(" .")


def english_reference(reference: str) -> tuple[str, str | None]:
    """Return the reference with a Spanish book name replaced, and a note when it was."""
    m = _REF.match(reference)
    if not m:
        return reference, None
    abbr = SPANISH_BOOKS.get(_plain(m["name"]))
    if not abbr:
        return reference, None
    num = m["num"]
    if num:
        if abbr not in _NUMBERED:
            return reference, None
        abbr = num + _NUMBERED[abbr]
    elif abbr in _NUMBERED and abbr != "Joh":
        return reference, None  # "Corintios" without 1 or 2 is not a book
    english = f"{abbr} {m['rest']}".strip() if m["rest"] else abbr
    return english, f"Spanish book name read as {english}"

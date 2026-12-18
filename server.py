"""MCP server that lets Claude use BibleWorks 9 on this computer.

Run by the Claude desktop app over stdio. BibleWorks 9 must be open.
Nothing may be printed to stdout except MCP messages, so logs go to stderr.
"""

from __future__ import annotations

import logging
import re
import sys

from mcp.server.fastmcp import FastMCP

logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

import books  # noqa: E402
import bw_driver  # noqa: E402
import bwgreek  # noqa: E402
import translit  # noqa: E402
import versions  # noqa: E402
from bw_driver import BW, BWError, truncate  # noqa: E402

mcp = FastMCP(
    "bibleworks",
    instructions=(
        "Tools for BibleWorks 9, running on the user's Windows computer. They drive the real "
        "program, so calls run one at a time and take a second or more. Searches use the "
        "BibleWorks command-line syntax described in bw_search. Greek and Hebrew are typed in "
        "BibleWorks transliteration, not Unicode; Spanish is typed normally, with accents. "
        "Results come back as Unicode text."
    ),
)

SYNTAX_HELP = """
BibleWorks command-line syntax (the `query` text):
  .word1 word2       verses containing all the words (AND)
  /word1 word2       verses containing any of the words (OR)
  'a phrase          verses containing the exact phrase
  *  ?               wildcards: any letters / one letter, e.g. .dik*
  Morphology searches use BibleWorks' @ parsing codes in a tagged version (BNM, WTM), the same
  codes shown after each word in the Browse window (e.g. @nnfsc). One published example:
  ;o *@n* *3 !o *@a* =gcn  (articular noun followed within 1-4 words by an anarthrous
  adjective agreeing in gender, case and number). See the BibleWorks help for the full syntax.
Greek and Hebrew may be written in Unicode (.λόγος  .אֱלֹהִים  'ἐν ἀρχῇ); the server turns them
  into BibleWorks transliteration, dropping accents and vowel points (searches ignore them).
  Or type the transliteration directly:
  Greek  a b g d e z h q i k l m n x o p r s t u f c y w, final ς = j  (θ=q χ=c ψ=y ω=w η=h)
         e.g. .agaph*  .logoj
  Hebrew a b g d h w z x j y k l m n s [ p c q r f v t, in reading order; final forms are
         automatic (ח=x ט=j ע=[ צ=c שׂ=f שׁ=v), e.g. .yhwh (5195 verses in WTT)  .alhym
  Use a Greek version (bnt, bnm, byz, lxt ...) for Greek and a Hebrew one (wtt, wtm ...) for
  Hebrew; morphology editions (bnm, wtm, ...) also accept @ parsing codes.
Version codes: any version installed in BibleWorks, e.g. kjv nkj esv nas nau niv nrs nlt net
  (English), bnm bgt bnt (Greek), wtm (Hebrew). bw_list_versions lists all ~170 installed here.
Spanish versions installed here: r60 (Reina-Valera 1960), r95 (Reina-Valera 1995), rva
  (Reina-Valera Actualizada 1989), srv (Reina-Valera 1909), rvg (Reina Valera Gómez), lba
  (La Biblia de las Américas), nbh (Nueva Biblia de los Hispanos), nvi (Nueva Versión
  Internacional), cab (Castilian), bnp (La Biblia de Nuestro Pueblo), per (Biblia del Peregrino).
  Spanish searches must spell accents and ñ exactly: .corazón  .Señor  'el reino de Dios
  (".corazon" is not found). When unsure of an accent use a wildcard: .coraz?n  .coraz*
"""

_SPANISH = {"r60", "r95", "rva", "srv", "rvg", "lba", "nbh", "nvi", "cab", "bnp", "per"}
_HEBREW_VERSIONS = set(versions.HEBREW_ARAMAIC_SYRIAC)

# BibleWorks copies result lists at about 50 references a second, so large lists are not
# copied unless asked for.
DEFAULT_MAX_RESULTS = 2000


def _too_many(verses, max_results: int) -> str | None:
    """Explanation for a results list that is too long to copy, or None when it is within ``max_results``."""
    if verses and verses > max_results:
        return (
            f"{verses} verses is more than max_results={max_results}, so the list was not copied "
            f"(BibleWorks copies about 50 references a second: this one would take about "
            f"{max(1, round(verses / 50 / 60))} min). Narrow the search (more words, a phrase, a "
            "form instead of a lemma) or raise max_results."
        )
    return None
_HEB = "\u0590-\u05FF\uFB1D-\uFB4F"
_HEB_RE = re.compile(f"[{_HEB}]")
_MORPH_PAIR = re.compile(r"(@[A-Za-z0-9\-]+(?:\+[A-Za-z0-9]+)?)\s*(\([^)]*\))?\s*([" + _HEB + r"]+)")


def _tidy_hebrew_morph(text: str) -> str:
    """Put a Hebrew morphology verse (WTM) back in reading order.

    BibleWorks copies these right-to-left verses with each parsing code before its word
    and the reference after the first code ("@Pd+... (Psalm 23:6 WTM)אַךְ @ncmsa+...טוֹב").
    This returns "אַךְ@Pd+... טוֹב@ncmsa+... (Psalm 23:6 WTM)", like Greek morphology.
    Anything that does not match that shape exactly is returned unchanged.
    """
    s = text.strip()
    if not s.startswith("@") or not _HEB_RE.search(s):
        return text
    pairs = _MORPH_PAIR.findall(s)
    if not pairs or len(pairs) != s.count("@"):
        return text
    ref = next((r for _, r, _ in pairs if r), "")
    return (" ".join(f"{w}{c}" for c, _, w in pairs) + (" " + ref if ref else "")).strip()



def _fail(exc: Exception) -> dict:
    """Error result for a tool: BibleWorks errors as written, anything else with its type (and logged)."""
    if isinstance(exc, BWError):
        return {"ok": False, "error": str(exc)}
    logging.exception("unexpected error")
    return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def _counts(status: str) -> dict:
    # A search with no hits shows "No Matches in Specified Range" instead of "0 verses".
    """Verse, form and hit counts from the status bar ('12 verses, 3 forms, 13 hits'; 'No Matches' gives zeros)."""
    if re.search(r"\bno match", status, re.I):
        return {"verses": 0, "forms": 0, "hits": 0}
    out = {}
    for key in ("verses", "forms", "hits"):
        m = re.search(rf"(\d[\d,]*)\s+{key[:-1]}s?\b", status)
        if m:
            out[key] = int(m.group(1).replace(",", ""))
    return out


@mcp.tool()
def bw_status() -> dict:
    """Check that BibleWorks 9 is open and report its status bar and the Browse window's
    current reference and version."""
    try:
        return {"ok": True, **BW.status()}
    except Exception as exc:
        return _fail(exc)


def bw_search(
    query: str,
    version: str = "",
    include_text: bool = False,
    max_chars: int = 30000,
    max_results: int = DEFAULT_MAX_RESULTS,
) -> dict:
    try:
        notes = []
        warnings = []
        if version:
            switched = BW.set_version(version)
            notes += switched["notes"]
            if switched.get("warning"):
                warnings.append(switched["warning"])
        typed = translit.to_bibleworks(query)
        result = BW.run_command(typed, wait_for_status=True)
        if result["status_changed"] is False and not result.get("bibleworks_message"):
            # Nothing happened: run it once more before reporting old results.
            result = BW.run_command(typed, wait_for_status=True)
        notes += result["notes"]
        if typed != query:
            notes.append(f"Typed as BibleWorks transliteration: {typed}")
        if result.get("bibleworks_message"):
            error = {"ok": False, "query": query, "error": "BibleWorks: " + result["bibleworks_message"]}
            if "cannot be found" in result["bibleworks_message"] and (
                version.strip().lower() in _SPANISH or BW.search_version().strip().lower() in _SPANISH
            ):
                error["hint"] = (
                    "Spanish searches need exact accents and ñ (corazón, Señor, también). "
                    "Retry with the accents, or replace the uncertain letter with ? (.coraz?n) "
                    "or end the word with * (.coraz*)."
                )
            elif "@" in typed and (
                _HEB_RE.search(query)
                or version.strip().lower() in _HEBREW_VERSIONS
                or BW.search_version().strip().lower() in _HEBREW_VERSIONS
            ):
                error["hint"] = (
                    "Hebrew searches with a parsing code (@...) can't be entered from outside "
                    "BibleWorks: in a Hebrew version its command line turns @ and the code "
                    "into Hebrew letters. Search the lemma instead (.חֶסֶד in WTM finds every "
                    "form), or build the search in BibleWorks' Graphical Search Engine. "
                    "Greek parsing codes work (.πιστεύω@via* in BNM)."
                )
            return error
        counts = _counts(result["status_bar"])
        out = {
            "ok": True,
            "query": query,
            "status_bar": result["status_bar"],
            "counts": counts,
            "search_version": BW.search_version(),
            "notes": notes,
        }
        if warnings:
            out["version_warning"] = warnings[0]
        if counts.get("verses") == 0:
            out["references"] = ""
            return out
        too_many = _too_many(counts.get("verses"), max_results)
        if too_many:
            out["references"] = ""
            out["note"] = too_many
            return out
        out["references"] = truncate(BW.copy_from_menu("copy verse list (no text)", False).strip(), max_chars)
        if include_text:
            out["text"] = truncate(BW.copy_verses_with_text(counts.get("verses")).strip(), max_chars)
        if result["status_changed"] is False:
            out["warning"] = (
                "The status bar did not change after two tries. If this is a repeat of the last "
                "search the results are right; otherwise they are the previous search's results."
            )
        return out
    except Exception as exc:
        return _fail(exc)


bw_search.__doc__ = """Run a BibleWorks search and return the hit counts and the matching references.

Args:
    query: command-line search text, e.g. ".agaph*", "'love one another", ".corazón".
    version: optional search version code to switch to first (e.g. "bnm", "nkj", "wtm", "r60").
    include_text: also return the full text of every matching verse (Unicode).
    max_chars: cut long text at this length.
    max_results: above this many verses only the counts are returned; copying a list
        takes about a second per 50 references (default 2000).
""" + SYNTAX_HELP
mcp.tool()(bw_search)


@mcp.tool()
def bw_list_versions() -> dict:
    """List the BibleWorks 9 version codes the server knows (a full installation; codes for
    modules this copy lacks are refused by BibleWorks), with their names: about 40
    English Bibles plus English Peshitta and other English texts, 11 Spanish Bibles, 37 Greek
    texts (NA27, LXX, Majority/Byzantine, TR editions, Westcott-Hort, Tischendorf, Tregelles,
    von Soden, morphology editions, Apostolic Fathers, Josephus, Philo), 27 Hebrew/Aramaic/
    Syriac texts (Leningrad WTT, Westminster WTM, Targums, Peshitta, Old Syriac, Qumran,
    Hebrew NTs), 7 Latin texts, and Greek manuscript transcriptions (Sinaiticus, Vaticanus,
    Alexandrinus, Bezae ...). Also lists the groups bw_search_versions accepts."""
    return {"ok": True, "versions": versions.summary()}


def _resolve_versions(spec: str) -> list[str]:
    """Version codes from a group name or a list of codes and groups, without duplicates, in order."""
    spec = spec.strip().lower()
    if spec in versions.GROUPS:
        return list(versions.GROUPS[spec])
    codes = [c for c in spec.replace(",", " ").split() if c]
    out: list[str] = []
    for code in codes:
        out.extend(versions.GROUPS.get(code, [code]))
    return list(dict.fromkeys(out))


@mcp.tool()
def bw_search_versions(
    query: str,
    versions_to_search: str = "english_major",
    include_references: bool = True,
    include_text: bool = False,
    max_versions: int = 15,
    max_chars: int = 40000,
    max_results: int = DEFAULT_MAX_RESULTS,
) -> dict:
    """Run the same search in several versions and compare the hits, e.g. how often
    'everlasting life' appears in KJV, NKJ, ESV, NIV and NLT.

    Args:
        query: command-line search text, as for bw_search (e.g. "'everlasting life", ".grace").
        versions_to_search: a group name or version codes separated by commas or spaces
            ("kjv, esv, niv, r60"). Groups: english_major, english_formal, english_dynamic,
            english_historic, english_catholic, english_jewish, english_all, spanish_all,
            greek_nt (14 NT editions), greek_nt_critical, greek_nt_tr_byzantine,
            greek_morphology, lxx, greek_other, hebrew_ot, hebrew_nt, targums, syriac,
            qumran, latin, manuscripts. Use groups of one language: a Greek search only
            makes sense in Greek versions.
        include_references: return each version's list of matching references.
        include_text: also return each version's verse text (long; use for a few versions).
        max_versions: safety limit; each version takes about 3-5 seconds.
        max_results: a version with more hits than this gets counts only.
    Afterwards BibleWorks is switched back to the search version it started with.
    """
    try:
        codes = _resolve_versions(versions_to_search)
        skipped = codes[max_versions:]
        codes = codes[:max_versions]
        start_version = BW.search_version().strip()
        typed = translit.to_bibleworks(query)
        rows = []
        budget = max_chars
        for code in codes:
            row: dict = {"version": code, "name": versions.ALL.get(code, "")}
            switched = BW.set_version(code)
            if switched.get("warning"):
                row["error"] = switched["warning"]
                rows.append(row)
                continue
            result = BW.run_command(typed, wait_for_status=True, timeout=5.0)
            if result.get("bibleworks_message"):
                row["counts"] = {"verses": 0}
                row["message"] = result["bibleworks_message"]
                rows.append(row)
                continue
            row["status_bar"] = result["status_bar"]
            row["counts"] = _counts(result["status_bar"])
            too_many = _too_many(row["counts"].get("verses"), max_results)
            if too_many and (include_references or include_text):
                row["note"] = too_many
            elif row["counts"].get("verses") and (include_references or include_text) and budget > 0:
                if include_references:
                    refs = BW.copy_from_menu("copy verse list (no text)", False).strip()
                    row["references"] = truncate(refs, budget)
                    budget -= len(refs)
                if include_text and budget > 0:
                    text = BW.copy_verses_with_text(row["counts"].get("verses")).strip()
                    row["text"] = truncate(text, budget)
                    budget -= len(text)
            rows.append(row)
        if start_version:
            BW.set_version(start_version)
        out = {
            "ok": True,
            "query": query,
            "typed_as": typed,
            "summary": {r["version"]: r.get("counts", {}).get("verses") for r in rows},
            "results": rows,
        }
        if skipped:
            out["not_searched"] = skipped
            out["note"] = f"Stopped at max_versions={max_versions}; raise it to search the rest."
        if budget <= 0:
            out["note_text"] = "Output reached max_chars; later versions have counts only."
        return out
    except Exception as exc:
        return _fail(exc)


@mcp.tool()
def bw_results_text(max_chars: int = 30000, max_results: int = DEFAULT_MAX_RESULTS) -> dict:
    """Return the full text (Unicode) of every verse in the current search results list,
    in the search version. Above max_results verses (default 2000) nothing is copied:
    copying takes about a second per 50 verses."""
    try:
        expected = _counts(BW.status_text()).get("verses")
        if expected == 0:
            return {"ok": True, "text": "", "note": "The last search found no verses."}
        too_many = _too_many(expected, max_results)
        if too_many:
            return {"ok": False, "error": too_many}
        return {"ok": True, "text": truncate(BW.copy_verses_with_text(expected).strip(), max_chars)}
    except Exception as exc:
        return _fail(exc)


@mcp.tool()
def bw_set_version(version: str) -> dict:
    """Switch BibleWorks' search version, e.g. "bnm" (Greek NT with morphology), "wtm"
    (Hebrew OT with morphology), "nkj", "esv", "lxt"."""
    try:
        result = BW.set_version(version)
        return {"ok": "warning" not in result, **result, "browse_header": BW.browse_header()}
    except Exception as exc:
        return _fail(exc)


# "Rom 8:28-30", "Rom 8:38-9:2", "1 Cor 13", "Joh 3:16"
_REFERENCE = re.compile(
    r"^\s*(?P<book>(?:[1-3]\s*)?[^\d\s:][^\d:]*?)\s*(?P<c1>\d+)"
    r"(?::(?P<v1>\d+))?"
    r"(?:\s*[-\u2013\u2014]\s*(?:(?P<c2>\d+):)?(?P<v2>\d+))?\s*$"
)


# Books with a single chapter: "Jude 24-25" means verses, as BibleWorks reads it (Jude 1:24).
# Judges (Jdg, Judg) and Philippians (Phil) must not match.
_ONE_CHAPTER = re.compile(r"^(?:ob(?:a|ad|adiah)?|phl?m|phile(?:m|mon)?|[23]\s*j(?:n|o|oh|ohn)|jude?)\.?$", re.I)


def _parse_reference(reference: str):
    """Split a reference into (book, c1, v1, c2, v2); None when it is not a plain reference."""
    m = _REFERENCE.match(reference)
    if not m:
        return None
    book = m["book"].strip()
    c1 = int(m["c1"])
    v1 = int(m["v1"]) if m["v1"] else None
    v2 = int(m["v2"]) if m["v2"] else None
    c2 = int(m["c2"]) if m["c2"] else None
    if v1 is None and c2 is None and _ONE_CHAPTER.match(book):  # "Jude 24-25", "Phm 4"
        return book, 1, c1, None, v2
    if v1 is None and v2 is not None:  # "Rom 8-9": whole chapters
        c2, v2 = v2, None
    return book, c1, v1, c2, v2


def _browse_position():
    """(chapter, verse) shown in the Browse window, read from its header."""
    header = BW.browse_header()
    if len(header) >= 2 and header[-1].isdigit() and header[-2].isdigit():
        return int(header[-2]), int(header[-1])
    return None


def _passage(book: str, c1: int, v1, c2, v2, max_verses: int):
    """Copy a range verse by verse. BibleWorks' Browse copy holds one verse at a time."""
    texts: list[str] = []
    notes: list[str] = []
    chapter, verse = c1, v1 or 1
    last_chapter = c2 or c1
    stop_verse = v2 if (c2 or c1) == last_chapter else None
    if v1 is not None and v2 is None and c2 is None:
        stop_verse = v1  # a single verse
    while len(texts) < max_verses:
        result = BW.run_command(f"{book} {chapter}:{verse}", wait_for_status=False)
        if result.get("bibleworks_message") and not texts:
            # Only worth reporting before anything was found; later it just marks a chapter's end.
            notes.append(f"{book} {chapter}:{verse}: {result['bibleworks_message']}")
        here = _browse_position()
        if result.get("bibleworks_message") or (here is not None and here != (chapter, verse)):
            # Past the end of the chapter (or book): go on to the next chapter if asked for.
            if chapter < last_chapter:
                chapter, verse = chapter + 1, 1
                continue
            break
        texts.append(BW.copy_from_menu("copy browse window verses", True).strip())
        if chapter == last_chapter and stop_verse is not None and verse >= stop_verse:
            break
        verse += 1
    else:
        notes.append(f"Stopped at max_verses={max_verses}; raise it for the rest.")
    return texts, notes


@mcp.tool()
def bw_goto(reference: str, version: str = "", max_verses: int = 60, max_chars: int = 30000) -> dict:
    """Show a passage in the Browse window and return its text (Unicode).

    Accepts a verse ("Joh 3:16"), a range ("Rom 8:28-30"), a range across chapters
    ("Rom 8:38-9:2") or whole chapters ("Ps 23", "Rom 8-9"). In one-chapter books a bare
    number is a verse ("Jude 24-25"). Spanish book names work too ("Juan 3:16",
    "1 Corintios 13:4-7"); BibleWorks itself only knows English names. Ranges are copied one verse at
    a time (about 2-3 seconds per verse), up to max_verses.
    In a morphology version such as BNM each word comes with its lemma and parsing code.

    Args:
        reference: the passage, in any form BibleWorks accepts.
        version: optional version code to switch to first.
        max_verses: safety limit for long passages.
    """
    try:
        version_warning = None
        if version:
            version_warning = BW.set_version(version).get("warning")
        english, book_note = books.english_reference(reference)
        parsed = _parse_reference(english)
        single = parsed is None or (parsed[2] is not None and parsed[3] is None and parsed[4] is None)
        if single:
            # A parsed verse is sent as "Book c:v" (so "Jude 24" goes as "Jude 1:24").
            command = f"{parsed[0]} {parsed[1]}:{parsed[2]}" if parsed else english.strip()
            result = BW.run_command(command, wait_for_status=False)
            if result.get("bibleworks_message"):
                return {"ok": False, "reference": reference, "error": "BibleWorks: " + result["bibleworks_message"]}
            texts, notes = [BW.copy_from_menu("copy browse window verses", True).strip()], result["notes"]
        else:
            texts, notes = _passage(*parsed, max_verses=max_verses)
        if book_note:
            notes = [book_note] + list(notes)
            if not texts:
                return {"ok": False, "reference": reference, "error": "No verses found. " + " ".join(notes)}
        out = {
            "ok": True,
            "reference": reference,
            "verses": len(texts),
            "browse_header": BW.browse_header(),
            "notes": notes,
            "text": truncate("\n".join(_tidy_hebrew_morph(t) for t in texts), max_chars),
        }
        if version_warning:
            out["version_warning"] = version_warning
        return out
    except Exception as exc:
        return _fail(exc)


@mcp.tool()
def bw_command(command: str, wait_for_search: bool = False) -> dict:
    """Send any line to the BibleWorks command line and press Enter.

    Use for things the other tools don't cover, e.g. "p nas bgt" to open a parallel
    versions window. Set wait_for_search when the command is a search."""
    try:
        return {"ok": True, **BW.run_command(command, wait_for_status=wait_for_search)}
    except Exception as exc:
        return _fail(exc)


@mcp.tool()
def bw_analysis(max_chars: int = 20000) -> dict:
    """Read what the Analysis pane shows now: parsing and lexicon entries for the word the
    mouse last rested on in the Browse window, with Greek converted from BibleWorks' font
    to Unicode. The server can't point at a word itself yet, so this reads whatever word
    the user last hovered over."""
    try:
        result = BW.read_analysis()
        result["text"] = truncate(result["text"], max_chars)
        return {"ok": True, **result}
    except Exception as exc:
        return _fail(exc)


@mcp.tool()
def bw_transliterate(text: str) -> dict:
    """Show how Greek or Hebrew in Unicode is typed into BibleWorks' command line
    (e.g. λόγος -> logoj, אֱלֹהִים -> alhym)."""
    return {"ok": True, "bibleworks": translit.to_bibleworks(text)}


@mcp.tool()
def bw_convert_greek(text: str) -> dict:
    """Convert text in BibleWorks' legacy Greek font encoding (e.g. "o[j", "avga,ph") to
    Unicode Greek."""
    return {"ok": True, "text": bwgreek.bw_to_unicode(text)}


@mcp.tool()
def bw_inspect() -> dict:
    """List BibleWorks' windows and controls. For fixing the server when a tool can't
    find part of the BibleWorks window."""
    try:
        return {"ok": True, "report": BW.inspect()}
    except Exception as exc:
        return _fail(exc)


if __name__ == "__main__":
    logging.info("BibleWorks MCP server starting (looking for %s)", bw_driver.EXE_NAME)
    mcp.run()

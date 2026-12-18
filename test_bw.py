"""Try the BibleWorks driver without Claude. BibleWorks 9 must be open.

    .venv\\Scripts\\python test_bw.py            run the checks
    .venv\\Scripts\\python test_bw.py inspect    only list BibleWorks' controls

It runs 40 checks the way a person would: English, Greek, Hebrew and Spanish searches
(typed and in Unicode), reference and verse-text copies, a "not found" message, a passage
with morphology, the Analysis pane, and multi-version comparisons. The last sixteen compare
with known counts (they fail if BibleWorks gives a different number). It switches BibleWorks'
search version as it goes. Leave the keyboard and mouse alone while it runs.
Everything printed is also saved to test_output.txt, and the control list to
inspect_output.txt, in this folder (both are git-ignored: they contain Bible text).
"""

import os
import sys
import traceback

from bw_driver import BW, BWError
import server

HERE = os.path.dirname(os.path.abspath(__file__))
_log = open(os.path.join(HERE, "test_output.txt"), "w", encoding="utf-8")


def say(text=""):
    """Print a line and save it to test_output.txt."""
    print(text)
    _log.write(text + "\n")
    _log.flush()


def step(name, fn):
    """Run one check, print its result or error, and return True if it passed."""
    say(f"\n=== {name}")
    try:
        result = fn()
        text = result if isinstance(result, str) else repr(result)
        say(text[:1500])
        return True
    except BWError as exc:
        say(f"FAILED: {exc}")
    except Exception as exc:
        say(f"ERROR: {type(exc).__name__}: {exc}")
        _log.write(traceback.format_exc())
    return False


def expect(value, wanted):
    """Fail the step unless value equals wanted."""
    if value != wanted:
        raise BWError(f"expected {wanted!r}, got {value!r}")
    return f"{value!r} as expected"


def write_inspect():
    """Save BibleWorks' control list to inspect_output.txt and return it."""
    try:
        report = BW.inspect(max_items=600)
    except Exception as exc:
        report = f"inspect failed: {type(exc).__name__}: {exc}\n{traceback.format_exc()}"
    with open(os.path.join(HERE, "inspect_output.txt"), "w", encoding="utf-8") as fh:
        fh.write(report)
    return report


def main():
    """Run all checks (or only the control list with the ``inspect`` argument) and print the score."""
    if len(sys.argv) > 1 and sys.argv[1] == "inspect":
        say(write_inspect())
        return
    results = [
        step("Status", BW.status),
        step("Switch to NKJ", lambda: BW.set_version("nkj")),
        step("Phrase search 'love one another", lambda: BW.run_command("'love one another")),
        step("Copy reference list", lambda: BW.copy_from_menu("copy verse list (no text)", False)),
        step("Copy verses with text (expect 12 lines)", lambda: (lambda t: f"{len([l for l in t.splitlines() if l.startswith('NKJ ')])} labelled lines\n" + t)(BW.copy_verses_with_text(12))),
        step("Switch to BNM", lambda: BW.set_version("bnm")),
        step("Greek search .agaph*", lambda: BW.run_command(".agaph*")),
        step("Copy Greek reference list", lambda: BW.copy_from_menu("copy verse list (no text)", False)),
        step("Switch to R60 (Spanish)", lambda: BW.set_version("r60")),
        step("Spanish search .corazón", lambda: BW.run_command(".corazón")),
        step("Copy Spanish verses with text", lambda: BW.copy_from_menu("copy verse list + text", True)[:600]),
        step("Spanish search without accent .corazon (expect not found)", lambda: BW.run_command(".corazon")),
        step("Spanish phrase search 'el reino de Dios", lambda: BW.run_command("'el reino de Dios")),
        step("Switch back to BNM", lambda: BW.set_version("bnm")),
        step("Go to John 3:16", lambda: BW.run_command("Joh 3:16", wait_for_status=False)),
        step("Browse window text", lambda: BW.copy_from_menu("copy browse window verses", True)),
        step("Analysis pane", BW.read_analysis),
        step("Hebrew: switch to WTT", lambda: BW.set_version("wtt")),
        step("Hebrew search .yhwh (expect 5195 verses)", lambda: BW.run_command(".yhwh")),
        step("Hebrew in Unicode .אֱלֹהִים (expect 635 verses)", lambda: server.bw_search(".אֱלֹהִים", include_text=False)["status_bar"]),
        step("Greek in Unicode .λόγος in BNM", lambda: server.bw_search(".λόγος", version="bnm")["status_bar"]),
        step("Greek final sigma typed as s: .logos", lambda: BW.run_command(".logos")),
        step("Greek NT editions compared: .λόγος", lambda: server.bw_search_versions(".λόγος", "bnt byz wht", include_references=False)["summary"]),
        step("Same search in KJV, ESV and NIV: 'everlasting life",
             lambda: server.bw_search_versions("'everlasting life", "kjv esv niv", include_references=False)["summary"]),
        # Known answers (BibleWorks 9 texts as installed here).
        step("Greek parsing code .πιστεύω@via* in BNM (expect 52 verses)",
             lambda: expect(server.bw_search(".πιστεύω@via*", version="bnm")["counts"].get("verses"), 52)),
        step("Greek participles .ἀγαπάω@vp* in BNM (expect 34 verses)",
             lambda: expect(server.bw_search(".ἀγαπάω@vp*", version="bnm")["counts"].get("verses"), 34)),
        step("Unknown version code xyz is reported",
             lambda: expect(bool(BW.set_version("xyz").get("warning")), True)),
        step("Passage across chapters Rom 8:38-9:2 in KJV (expect 4 verses)",
             lambda: expect(server.bw_goto("Rom 8:38-9:2", version="kjv")["verses"], 4)),
        step("Whole chapter Ps 23 (expect 6 verses)",
             lambda: expect(server.bw_goto("Ps 23")["verses"], 6)),
        step("Hebrew lemma .חֶסֶד in WTM (expect 245 verses)",
             lambda: expect(server.bw_search(".חֶסֶד", version="wtm")["counts"].get("verses"), 245)),
        step("WTM verse in reading order: Ps 23:6 starts אַךְ, ends with the reference",
             lambda: (lambda t: expect(t.startswith("אַךְ@") and t.endswith("(Psalm 23:6 WTM)"), True))(
                 server.bw_goto("Ps 23:6", version="wtm")["text"])),
        step("Hebrew parsing-code search returns a hint",
             lambda: expect("hint" in server.bw_search(".חֶסֶד@ncmsc*", version="wtm"), True)),
        step("'everlasting life in KJV, NKJ, ESV (expect 11, 13, 1)",
             lambda: expect(server.bw_search_versions("'everlasting life", "kjv nkj esv", include_references=False)["summary"],
                            {"kjv": 11, "nkj": 13, "esv": 1})),
        step("No hits: .Melchizedek Goliath in KJV (expect 0 verses, no hang)",
             lambda: expect(server.bw_search(".Melchizedek Goliath", version="kjv")["counts"].get("verses"), 0)),
        step("NOT search .faith !works in KJV (expect 216 verses)",
             lambda: expect(server.bw_search(".faith !works", version="kjv")["counts"].get("verses"), 216)),
        step("Wildcard .bapti* in KJV (expect 91 verses)",
             lambda: expect(server.bw_search(".bapti*", version="kjv")["counts"].get("verses"), 91)),
        step("Large result .and in KJV: counts only, list not copied",
             lambda: (lambda r: expect((r["counts"].get("verses"), len(r["references"]), "note" in r), (23875, 0, True)))(
                 server.bw_search(".and", version="kjv"))),
        step("One-chapter book: Jude 24-25 (expect 2 verses)",
             lambda: expect(server.bw_goto("Jude 24-25", version="kjv")["verses"], 2)),
        step("Spanish book name: Juan 3:16 in R60 (expect amó)",
             lambda: expect("amó Dios al mundo" in server.bw_goto("Juan 3:16", version="r60")["text"], True)),
        step("Spanish numbered book: 1 Corintios 13:4-7 in R60 (expect 4 verses)",
             lambda: expect(server.bw_goto("1 Corintios 13:4-7")["verses"], 4)),
    ]
    say(f"\n{sum(results)} of {len(results)} checks passed.")
    write_inspect()
    say("Saved test_output.txt and inspect_output.txt.")


if __name__ == "__main__":
    main()

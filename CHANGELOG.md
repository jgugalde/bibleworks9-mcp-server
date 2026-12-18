# Changelog

## 1.4.2 — 2026-12-18

- Every function and class now has a docstring (79 added across the driver, the server,
  the converters and the test scripts).
- Removed `_write_clipboard`, no longer used since 1.4.0 restores the whole clipboard.

## 1.4.1 — 2026-12-18

Documentation for the public release.

- README rewritten for new users: what the server does, requirements, step-by-step
  installation (with or without Git), the BibleWorks settings it needs, adding it to Claude,
  tools and parameters, search syntax, versions and groups, configuration variables,
  limitations, troubleshooting and testing.
- MIT license added.
- User guide: Spanish book names and one-chapter books, the 2,000-verse limit, clipboard
  safety; corrected the note on grammar searches (Greek parsing codes only).
- `bw_list_versions` and `versions.py` now say the list comes from a full BibleWorks 9
  installation; codes for modules you don't own are refused by BibleWorks.

## 1.4.0 — 2026-12-18

Robustness and clipboard (new `test_robust.py`, run with `run_robust.bat`: 8 of 8).

- **Your clipboard is fully restored.** Only plain text was saved and put back, so formatting,
  images or copied files were replaced (and an image left an empty clipboard). Every format
  is now saved and restored, and an empty clipboard stays empty.
- **A BibleWorks message left open could not be closed.** The server brings the main window
  forward first, and a posted button click is ignored by a dialog that is not active, so
  searches failed with "a dialog open that the server could not close". Buttons are now
  pressed with the dialog's own command (WM_COMMAND), with an activate-and-click fallback.
- **Dialogs are never accepted by default.** A window with OK and Cancel is closed with
  Cancel (a settings window's OK would save it); the order is No, Cancel, Close, OK.
- Tested: searching with BibleWorks minimized, the mouse moving over the Browse window
  during a Greek morphology search, and BibleWorks not running (clear message).

## 1.3.0 — 2026-12-18

Fixes from edge-case testing (passages, very large results, searches with no hits).

- **Searches with no hits hung for a minute.** BibleWorks shows "No Matches in Specified
  Range" instead of "0 verses"; the server did not recognise it and waited for a copy that
  never came. It now returns 0 verses at once (`bw_search`, `bw_search_versions`,
  `bw_results_text`).
- **Very large results.** BibleWorks copies result lists at about 50 references a second
  (`.and` in KJV, 23,875 verses, would take 8 minutes), and the server gave up after 60
  seconds while BibleWorks kept copying in the background. Now: above `max_results` (default
  2000) only the counts are returned, with a note; below it the server waits while
  BibleWorks' progress window is open (up to `BW_COPY_MAX_WAIT`, 300 s), and if it does give
  up it presses Cancel so BibleWorks is not left copying.
- **One-chapter books.** `Jude 24-25` was read as chapters 24-25. In Obadiah, Philemon,
  2 John, 3 John and Jude a bare number is now a verse, as BibleWorks reads it.
- **Spanish book names** in `bw_goto` (`Juan 3:16`, `1 Corintios 13:4-7`, `Apocalipsis 22`).
  BibleWorks only accepts English names; new `books.py` translates them, with a note.
- The Browse header no longer includes a stray one-letter value (`ã`).
- A large search briefly shows an in-between status before its counts; the server took that
  as the result (verse count None). It now waits for a finished status ("N verses" or
  "No Matches").
- Test suite: 40 checks; seven new ones for the above plus NOT (`.faith !works`) and
  wildcard (`.bapti*`) searches. Result on the reference machine: 40 of 40.

## 1.2.0 — 2026-12-18

- **Hebrew morphology passages read in order.** BibleWorks copies a WTM verse right to left,
  with each parsing code before its word and the reference after the first code.
  `bw_goto` now returns `אַךְ@Pd+… טוֹב@ncmsa+… (Psalm 23:6 WTM)`, like Greek morphology.
- **Hebrew parsing-code searches explained.** They can't be entered from outside BibleWorks
  (see docs/DEVELOPMENT.md, "Not possible yet"); `bw_search` now says so and suggests the
  lemma search, which works (`.חֶסֶד` in WTM: 245 verses).
- **Test suite: 33 checks.** Nine new checks compare with known counts and fail on a
  different number: Greek parsing codes, an unknown version code, passages across chapters
  and whole chapters, a Hebrew lemma, the WTM verse order, the Hebrew hint, and a
  three-version comparison. `run_tests.bat` runs the suite with a double-click.
  Result on the reference machine: 33 of 33.
- Tested live: multi-version searches (English and `greek_nt_critical`, with the switch back
  to the starting version) and the Analysis pane with a Hebrew word (Holladay).

## 1.1.1 — 2026-12-18

Fixes from a full live test of every tool.

- **Morphology searches did not run** (e.g. `.πιστεύω@via*` in BNM). After typing, the server
  pressed Escape whenever any new BibleWorks window had appeared, meaning to close the
  word-completion list. When the list had already closed (it closes after `@...*`) or the
  new window was the WORDTIP gloss that follows the mouse, Escape cleared the whole command
  line instead, Enter ran nothing, and the previous search's results came back. The server
  now presses Escape only while the word list (`POPUPWORDLISTMENU`) is showing.
- `bw_search` runs the command once more when the status bar does not change, and words
  its warning to say the results may belong to the previous search.
- `bw_set_version` no longer tries a second time after BibleWorks has answered with a
  message (an unknown code such as `xyz`).

## 1.1.0 — 2026-12-18

- `bw_goto` returns whole passages: verse ranges (`Rom 8:28-30`), ranges across chapters
  (`Rom 8:38-9:2`) and whole chapters (`Ps 23`, `Rom 8-9`). BibleWorks' Browse copy holds one
  verse, so passages are copied verse by verse (`max_verses`, default 60). Before this, a
  range returned only its first verse.

## 1.0.0 — 2026-12-18

First working release, tested end to end with BibleWorks 9.0.005f.1 and the Claude desktop
app on Windows (24 of 24 checks in `test_bw.py`).

### Tools
`bw_status`, `bw_search`, `bw_search_versions`, `bw_list_versions`, `bw_results_text`,
`bw_set_version`, `bw_goto`, `bw_command`, `bw_analysis`, `bw_transliterate`,
`bw_convert_greek`, `bw_inspect`.

### Languages and versions
- English (about 40 Bibles plus other English texts), Spanish (11), Greek (37), Hebrew,
  Aramaic and Syriac (27), Latin (7) and Greek manuscript transcriptions (26), with search
  groups such as `english_major`, `greek_nt` and `targums`.
- Greek and Hebrew can be written in Unicode; they are converted to BibleWorks
  transliteration. Spanish accents are kept, with a hint when a word without accents is not
  found.

### Problems found and fixed while testing
- **BibleWorks closed** when the command line (`CCCLEDIT`, a custom control) received a
  standard select-all message. The server now sends it keystrokes only.
- **Greek searches were read as verse references** when the text was put in directly; a
  leading `.` only means "search" when typed. Commands are now typed.
- **Hit counts were not found**: they are in BibleWorks' own `BWStatic` labels, not a
  Windows status bar. Singular counts ("1 verse") were also missed at first.
- **"Cannot be found" messages blocked later steps**: BibleWorks uses its own `BWDialog`
  windows as well as standard ones. Both are now recognised and closed with OK/No.
- **Verse copies stopped at random points**: the server closed BibleWorks' short-lived copy
  window, cancelling the copy. During a copy it now leaves every window alone except the
  "Ready to transfer N verses" prompt, and it never closes a Cancel-only window.
- **Analysis pane Hebrew was garbled**: it is Windows-1255 inside the RTF copy; the RTF reader
  now decodes each font with its own character set. Greek uses the BWGRKL font encoding,
  which is converted to Unicode.
- **Passages came back in the last search's version**: BibleWorks setting changed to "Search
  version only" for Copy Browse Window Verses; the verse-list reference format was restored
  to `<version> <book> <chapter>:<verse>`.
- **Version switches could fail silently**: `set_version` now checks the version label and
  retries once.

### Not yet possible
- Pointing at a word in the Browse window to fill the Analysis pane.

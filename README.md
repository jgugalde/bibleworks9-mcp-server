# BibleWorks 9 MCP server

An [MCP](https://modelcontextprotocol.io) server that lets Claude (in the Claude desktop app
on Windows) search and read **BibleWorks 9** on the same computer: searches in English,
Spanish, Greek, Hebrew, Aramaic, Syriac and Latin, hit counts, reference lists, verse text,
passages with morphology, lexicon entries from the Analysis pane, and comparisons of one
search across many versions.

BibleWorks 9 has no programming interface and is no longer sold or updated. This server
works the program the way a person does: it types into BibleWorks' command line, uses the
search panel's Copy menu, and reads the clipboard and the program's own status labels.
BibleWorks 9 must be open while you use it.

**Status:** working. Tested with BibleWorks 9.0.005f.1, Python 3.14 (64-bit) and the Claude
desktop app on Windows; all 40 checks in `test_bw.py` pass. See the [changelog](CHANGELOG.md).

## What you can ask Claude

**See the [user guide](docs/USER_GUIDE.md) for everyday use: what to ask, tips and fixes.**

With BibleWorks open, in a chat in the Claude desktop app:

- "Search BibleWorks for ἀγάπη in BNM and list the references."
- "How many times does יהוה occur in WTT?"
- "Compare how often λόγος appears across the Greek NT editions."
- "Find 'el reino de Dios' in R60 and show me the verses."
- "Show John 3:16 in BNM with the parsing of each word."
- "How often is 'everlasting life' in the KJV, ESV and NIV?"

## Tools

| Tool | What it does |
|---|---|
| `bw_status` | Checks BibleWorks is open; shows the hit counts, search version and the Browse window's reference |
| `bw_search` | Runs a command-line search; returns verse/form/hit counts, references, and optionally full text |
| `bw_search_versions` | Runs one search across several versions or a group (e.g. `greek_nt`, `english_major`) and compares hits |
| `bw_list_versions` | Lists the ~170 installed versions and their codes, by language, plus the groups |
| `bw_results_text` | Full text of every verse in the current results list (Unicode) |
| `bw_set_version` | Switches the search version and checks that BibleWorks changed it |
| `bw_goto` | Returns a verse, a range (`Rom 8:28-30`, `Rom 8:38-9:2`) or whole chapters (`Ps 23`); morphology versions (BNM, WTM…) give lemma and parsing per word |
| `bw_command` | Sends any other command-line text, e.g. `p nas bgt` for a parallel window |
| `bw_analysis` | Reads the Analysis pane (parsing and lexicon entries for the word last hovered over) |
| `bw_transliterate` | Shows how Greek or Hebrew script is typed in BibleWorks (λόγος → `logoj`) |
| `bw_convert_greek` | Converts BibleWorks font Greek (`o[j`) to Unicode (ὅς) |
| `bw_inspect` | Lists BibleWorks' windows and controls, for troubleshooting |

## Search syntax

The `query` is ordinary BibleWorks command-line text:

| Example | Finds |
|---|---|
| `.word1 word2` | verses with all the words |
| `/word1 word2` | verses with any of the words |
| `'a phrase` | the exact phrase |
| `.dik*`, `.coraz?n` | wildcards: any letters / one letter |
| `.πιστεύω@via*` | in a Greek morphology version (BNM), forms with a parsing code. Hebrew parsing codes can't be entered from outside BibleWorks: search the lemma in WTM instead (`.חֶסֶד`) |

### Greek and Hebrew

Write them in Unicode (`.λόγος`, `.אֱלֹהִים`, `'ἐν ἀρχῇ`) and the server converts them to
BibleWorks transliteration, dropping accents and vowel points, which searches ignore. Or type
the transliteration yourself:

- **Greek:** `a b g d e z h q i k l m n x o p r s t u f c y w`; θ=q χ=c ψ=y ω=w η=h; final ς may be `j` or `s`.
- **Hebrew:** `a b g d h w z x j y k l m n s [ p c q r f v t` in reading order; ח=x ט=j ע=[ צ=c שׂ=f שׁ=v. Final forms are added automatically.

Search Greek in a Greek version (`bnt`, `bnm`, `byz`, `lxt`…) and Hebrew in a Hebrew one
(`wtt`, `wtm`…). Checked on this installation: `.yhwh` in WTT finds 5195 verses;
`.אֱלֹהִים` finds 635.

### Spanish

Switch to a Spanish version (`r60`, `r95`, `rva`, `srv`, `rvg`, `lba`, `nbh`, `nvi`, `cab`,
`bnp`, `per`) and search as in English. Accents and ñ must be exact: `.corazón` finds 808
verses in R60, `.corazon` finds nothing. Use `?` or `*` when unsure (`.coraz?n`).

### Versions and groups

`bw_list_versions` gives every code. Groups for `bw_search_versions`:
`english_major`, `english_formal`, `english_dynamic`, `english_historic`, `english_catholic`,
`english_jewish`, `english_all`, `spanish_all`, `greek_nt`, `greek_nt_critical`,
`greek_nt_tr_byzantine`, `greek_morphology`, `lxx`, `greek_other`, `hebrew_ot`, `hebrew_nt`,
`targums`, `syriac`, `qumran`, `latin`, `manuscripts`. Each version takes 3–5 seconds; the
default limit is 15 versions per call.

## Setup

1. **Python 3.10 or newer.** Tested with Python 3.14 (64-bit).
2. **Put this folder somewhere permanent**, e.g. `C:\Users\<you>\Projects\bibleworks9-mcp-server`.
3. **Run `setup.bat`.** It creates `.venv`, installs `requirements.txt`, and prints the
   config entry for Claude.
4. **Test without Claude.** With BibleWorks 9 open:
   ```
   .venv\Scripts\python test_bw.py
   ```
   or double-click `run_tests.bat`. It runs 40 checks (English, Greek, Hebrew and Spanish
   searches, copies, passages, the Analysis pane, multi-version search; the last sixteen
   against known counts) and saves `test_output.txt` and `inspect_output.txt`.
   `run_robust.bat` runs 8 more checks: your clipboard is kept, and BibleWorks minimized,
   a message left open or the mouse moving don't upset it.
   Leave the keyboard and mouse alone while it runs.
5. **Add it to Claude.** In the Claude desktop app open Settings and the **Local MCP servers**
   section (or Settings → Developer → Edit Config when Developer Mode is on) and add, inside
   `"mcpServers"`:
   ```json
   "bibleworks": {
     "command": "C:\\Users\\<you>\\Projects\\bibleworks9-mcp-server\\.venv\\Scripts\\python.exe",
     "args": ["C:\\Users\\<you>\\Projects\\bibleworks9-mcp-server\\server.py"]
   }
   ```
   If the file has no `"mcpServers"` section, add `"mcpServers": { … },` right after the
   file's first `{`. `print_config.py` prints the entry with this folder's real paths.
   The file is usually `%APPDATA%\Claude\claude_desktop_config.json`; some installs keep it
   under `%LOCALAPPDATA%\Claude-Data\…`. Open it from Claude's settings to be sure. Back it
   up first: it also holds your other Claude settings.
6. **Fully quit Claude** from the system tray and reopen it. **bibleworks** should then be
   listed under Local MCP servers, and its tools are available in any chat.

## BibleWorks settings this relies on

Set once in BibleWorks (search panel → Copy ▾ → Copy Format Options):

- **Copy Browse Window Verses → What versions to include: Search version only.** So a
  passage comes back in the version you switched to, not the version of your last search.
- **Copy Verse List + Text → Reference Format: `<version> <book> <chapter>:<verse>`**
  (the BibleWorks default). The server counts verse lines in this form to check that a copy
  arrived complete.
- Copy destination **Clipboard**, and **Export Unicode Greek / Hebrew** on (the defaults).

## Things to know

- Each request briefly brings BibleWorks to the front and uses the keyboard and mouse.
  Don't type in BibleWorks during a request. Requests run one at a time.
- Your clipboard's text is saved before each copy and restored afterwards. Set the
  environment variable `BW_RESTORE_CLIPBOARD=0` to turn that off.
- BibleWorks asks "Ready to transfer N verses?" before large copies; the server answers Yes.
  Other messages (for example "word cannot be found") are closed with OK/No and reported.
  Windows whose only button is Cancel are progress windows and are left alone.
- `bw_analysis` reads whatever word you last hovered over. The server cannot yet point at a
  word itself, because the Browse window is a rich-text control without word positions.
- Greek and Hebrew from the Analysis pane are converted from BibleWorks' fonts to Unicode.
  Its transliteration font (used in some lexicon entries, e.g. `š¹nâ`) is left as is.
- `pywinauto` prints a warning that 32-bit programs should be automated from 32-bit Python.
  It is harmless here: the server reads BibleWorks with standard Windows messages that work
  across 32/64-bit.

## Troubleshooting

| Problem | What to do |
|---|---|
| "BibleWorks 9 is not running" | Open BibleWorks and close its Getting Started window. |
| A dialog "needs a person" | Close the BibleWorks dialog it names and try again. |
| "The Copy menu did not open" | Make sure no other BibleWorks dialog or menu is open. If the Copy button moved, set `BW_COPY_BUTTON_XY` (pixels from the window's top-left, e.g. `232,134`) in the config's `"env"`. |
| Results in the wrong version | Check the Copy Format Options above. |
| Anything else | Run `.venv\Scripts\python test_bw.py inspect` and look at `inspect_output.txt`. |

## Files

| File | Purpose |
|---|---|
| `server.py` | The MCP server and its tools |
| `bw_driver.py` | Drives BibleWorks: command line, dialogs, Copy menu, clipboard, panes |
| `translit.py` | Unicode Greek/Hebrew → BibleWorks command-line transliteration |
| `bwgreek.py` | BibleWorks Greek font (BWGRKL) → Unicode; HTML helper |
| `rtf_text.py` | Reads RTF copies, converting by font and character set |
| `versions.py` | Installed version codes, names and search groups |
| `test_bw.py` | End-to-end checks against a running BibleWorks |
| `diag_copy.py` | One-off clipboard diagnostic used to find the copy problem |
| `setup.bat`, `print_config.py`, `requirements.txt` | Setup |
| `CHANGELOG.md` | What changed, and the problems found while testing |
| `docs/USER_GUIDE.md` | Everyday use: what to ask Claude, tips, troubleshooting |
| `docs/DEVELOPMENT.md` | How BibleWorks 9 is driven, and what was learned building this |

## Legal

BibleWorks is a trademark of BibleWorks, LLC. This project is not affiliated with it. The
server only reads what your own licensed copy of BibleWorks displays and copies; it does not
extract or decrypt BibleWorks' databases. Bible texts returned by the tools remain under
their publishers' copyrights.

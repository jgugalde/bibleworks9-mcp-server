# BibleWorks 9 MCP Server

**Let Claude search and read BibleWorks 9 on your own Windows computer.**

This is an [MCP](https://modelcontextprotocol.io) server (a "local connector") for the
Claude desktop app. With it, you can ask Claude in plain language to run BibleWorks
searches, count hits, compare Bible versions and Greek editions, read passages with
morphology, and look up lexicon entries — in English, Spanish, Greek, Hebrew, Aramaic,
Syriac and Latin — using the BibleWorks 9 program and modules you already own.

> "Compare how often λόγος appears in the Greek NT editions."
> "Find 'el reino de Dios' in the Reina-Valera 1960 and show me the verses."
> "Show me John 1:1 in BNM with the parsing of each word."

BibleWorks 9 has no programming interface and is no longer sold or updated, so this server
operates the program the way a person would: it types into BibleWorks' command line, uses
the search panel's Copy menu, and reads the clipboard and the status bar. It never touches
BibleWorks' databases.

**Status:** working and tested end to end — BibleWorks 9.0.005f.1, Windows, Python 3.14,
the Claude desktop app. 40 functional checks and 8 robustness checks pass
([changelog](CHANGELOG.md)).

---

## Contents

- [What it can do](#what-it-can-do)
- [Requirements](#requirements)
- [Installation](#installation)
- [Using it](#using-it)
- [Tools](#tools)
- [Search syntax](#search-syntax)
- [Versions and groups](#versions-and-groups)
- [Configuration](#configuration)
- [Limitations](#limitations)
- [Troubleshooting](#troubleshooting)
- [Testing](#testing)
- [Project layout](#project-layout)
- [License and legal](#license-and-legal)

---

## What it can do

- **Search** any version with BibleWorks' own command-line syntax: words, phrases, AND / OR
  / NOT, wildcards, and Greek morphology (`.πιστεύω@via*`).
- **Type Greek and Hebrew in Unicode** (`ἀγάπη`, `חֶסֶד`): the server converts them to
  BibleWorks transliteration for you.
- **Get exact counts** — verses, forms and hits — plus the reference list and, if you want,
  the full verse text in Unicode.
- **Compare one search across many versions** at once: the major English Bibles, the Greek
  NT editions (NA27, Byzantine, TR, Westcott-Hort, Tischendorf…), Targums, Syriac, Latin,
  all Spanish Bibles, or any list of codes.
- **Read passages**: a verse, a range (`Rom 8:28-30`), a range across chapters
  (`Rom 8:38-9:2`) or whole chapters (`Ps 23`). In morphology versions (BNM, WTM…) each word
  comes with its lemma and parsing code.
- **Spanish book names** work for passages (`Juan 3:16`, `1 Corintios 13:4-7`).
- **Read the Analysis pane** (parsing and lexicon entries) for the word you hover over,
  with Greek and Hebrew converted to Unicode.
- **Combine with Claude's other tools** — for example, search BibleWorks, then ask Claude to
  summarize, compare translations or explain the Greek.

It is careful with your computer: your clipboard (text, formatting, images, files) is saved
before each copy and restored afterwards; BibleWorks' messages are closed without accepting
anything; and a search with too many results returns counts instead of a huge copy.

---

## Requirements

| | |
|---|---|
| **Windows** | BibleWorks is a Windows program, and the server uses the Windows API. |
| **BibleWorks 9** | Installed, activated and **open** while you use the server. Tested with 9.0.005f.1. |
| **Python 3.10 or newer** | Tested with 64-bit Python; 32-bit should work too. Get it from [python.org](https://www.python.org/downloads/windows/) and tick **"Add python.exe to PATH"** in the installer. |
| **Claude desktop app** | For Windows, from [claude.ai/download](https://claude.ai/download). Other MCP clients that run local (stdio) servers should work too, but only the Claude desktop app has been tested. |

BibleWorks 10 is untested; it may work if you set `BW_EXE=bw1000.exe` (see
[Configuration](#configuration)).

---

## Installation

About 10 minutes. You only do this once.

### 1. Download the server

**With Git:**

```bat
cd %USERPROFILE%\Projects
git clone https://github.com/jgugalde/bibleworks9-mcp-server.git
```

**Without Git:** on the GitHub page click **Code → Download ZIP**, then extract it to a
permanent folder, for example `C:\Users\<you>\Projects\bibleworks9-mcp-server`. (Not your
Downloads folder: Claude runs the server from wherever you put it.)

### 2. Run the setup

Double-click **`setup.bat`** in that folder. It:

1. creates a private Python environment in `.venv`,
2. installs the four requirements (`mcp`, `pywinauto`, `pywin32`, `psutil`),
3. prints the exact lines to add to Claude's configuration, with your folder's real paths.

Keep that window open for step 5.

### 3. Check two BibleWorks settings

In BibleWorks, open the search panel's **Copy ▾** menu → **Copy Format Options**:

- **Copy Browse Window Verses → What versions to include → Search version only.**
  Without this, a passage comes back in the version of your last search instead of the one
  you asked for.
- **Copy Verse List + Text → Reference Format** should be the default
  `<version> <book> <chapter>:<verse>`. The server counts verses in this form to check that a
  copy arrived complete.

Also leave the defaults **Copy to Clipboard** and **Export Unicode Greek / Hebrew** on.

### 4. Test it (optional, recommended)

With BibleWorks open, double-click **`run_tests.bat`**. It runs 40 checks in a few minutes —
English, Greek, Hebrew and Spanish searches, copies, passages, the Analysis pane,
multi-version comparisons — and ends with `N of 40 checks passed`. Leave the mouse and
keyboard alone while it runs. See [Testing](#testing) for what to expect.

### 5. Add the server to Claude

1. Find Claude's configuration file, `claude_desktop_config.json`. In the Claude desktop
   app open **Settings** and look for **Developer → Edit Config** (in some versions the
   section is called **Local MCP servers**); that opens the folder holding the file. It is
   usually `%APPDATA%\Claude\claude_desktop_config.json`, and on some installations under
   `%LOCALAPPDATA%\Claude-Data\`. Open it in Notepad. **Make a backup copy first** — it
   holds your other Claude settings too.
2. Add the `bibleworks` entry inside `"mcpServers"`, using the paths `setup.bat` printed
   (note the doubled backslashes):

   ```json
   {
     "mcpServers": {
       "bibleworks": {
         "command": "C:\\Users\\<you>\\Projects\\bibleworks9-mcp-server\\.venv\\Scripts\\python.exe",
         "args": ["C:\\Users\\<you>\\Projects\\bibleworks9-mcp-server\\server.py"]
       }
     }
   }
   ```

   - **The file already has other settings:** add `"mcpServers": { ... },` right after the
     file's first `{`, keeping everything else as it is.
   - **It already has an `"mcpServers"` section:** add only the `"bibleworks": { ... }` part
     inside it, with a comma between it and the server before it.

   Lost the printed lines? Run `.venv\Scripts\python print_config.py` in the folder.
3. **Fully quit Claude** — right-click its icon in the system tray → Quit — and open it
   again. Closing the window is not enough.
4. Check **Settings → Developer** (or the **Local MCP servers** list): **bibleworks** should
   be listed as running. Its tools are now available in every chat.

### Updating

Download the new version over the old folder (or `git pull`), run `setup.bat` again if
`requirements.txt` changed, and fully quit and reopen Claude.

---

## Using it

1. Open BibleWorks 9 and close its Getting Started window.
2. In any Claude chat, ask — and mention BibleWorks so Claude uses your copy rather than
   another Bible source:

   - "In BibleWorks, find every verse with *grace* and *faith* in the ESV."
   - "Search BibleWorks for ἀγάπη in BNM and list the references."
   - "How many times does יהוה occur in WTT?"
   - "Compare how often 'everlasting life' appears across the major English Bibles."
   - "Find every aorist indicative of πιστεύω in BNM."
   - "Show me Romans 8:38–9:2 in the ESV." · "Muéstrame Juan 3:16 en la R60."
   - "Read the BibleWorks Analysis pane for the word I'm pointing at."

3. Leave BibleWorks alone while Claude works: for a few seconds per step it brings
   BibleWorks forward and types into it.

**The [user guide](docs/USER_GUIDE.md)** has many more examples, timing tips and fixes for
everyday problems.

---

## Tools

| Tool | What it does | Main parameters |
|---|---|---|
| `bw_status` | Is BibleWorks open; current search version, status bar and Browse reference | — |
| `bw_search` | Run a search; counts, references and optionally full text | `query`, `version`, `include_text`, `max_results` (2000) |
| `bw_search_versions` | One search in many versions or a group; compares counts | `query`, `versions_to_search`, `include_references`, `max_versions` (15) |
| `bw_results_text` | Full text of every verse in the current results list | `max_results` (2000) |
| `bw_goto` | A verse, range, cross-chapter range or whole chapters; Spanish book names accepted | `reference`, `version`, `max_verses` (60) |
| `bw_set_version` | Switch the search version, and confirm BibleWorks did | `version` |
| `bw_list_versions` | Version codes and names by language, plus the search groups | — |
| `bw_analysis` | Parsing and lexicon entries for the word last hovered over | — |
| `bw_command` | Send any other command-line text (e.g. `p nas bgt` opens a parallel window) | `command` |
| `bw_transliterate` | How Unicode Greek/Hebrew is typed in BibleWorks (λόγος → `logoj`) | `text` |
| `bw_convert_greek` | BibleWorks font Greek (`o[j`) → Unicode (ὅς) | `text` |
| `bw_inspect` | List BibleWorks' windows and controls, for troubleshooting | — |

Every tool returns `ok: true/false`; on failure, `error` explains what happened (for example
BibleWorks' own "word cannot be found" message), sometimes with a `hint`.

---

## Search syntax

The query is ordinary BibleWorks command-line text.

| Example | Finds |
|---|---|
| `.grace faith` | verses with all the words (AND) |
| `/mercy compassion` | verses with any of the words (OR) |
| `.faith !works` | verses with *faith* but not *works* (NOT) |
| `'love one another` | the exact phrase |
| `.bapti*`, `.coraz?n` | wildcards: any letters / exactly one letter |
| `.πιστεύω@via*` | Greek morphology (BNM and other morphology versions): forms with a parsing code |

### Greek and Hebrew

Write them in Unicode and the server converts them, dropping accents and vowel points (which
BibleWorks searches ignore): `.λόγος` is typed as `.logoj`, `.אֱלֹהִים` as `.alhym`. Or type
the transliteration yourself:

- **Greek:** `a b g d e z h q i k l m n x o p r s t u f c y w` — θ=`q`, χ=`c`, ψ=`y`, ω=`w`,
  η=`h`; final ς may be `j` or `s`.
- **Hebrew:** `a b g d h w z x j y k l m n s [ p c q r f v t` in reading order — ח=`x`,
  ט=`j`, ע=`[`, צ=`c`, שׂ=`f`, שׁ=`v`; final forms are added automatically.

Search Greek in a Greek version (`bnt`, `bnm`, `byz`, `lxt`…) and Hebrew in a Hebrew one
(`wtt`, `wtm`…). In **WTM** a plain word is a lemma search: `.חֶסֶד` finds every form
(245 verses), while WTT finds that exact spelling (77).

**Hebrew parsing codes can't be used** (`.חֶסֶד@ncmsc*`): in a Hebrew version BibleWorks'
command line turns the code into Hebrew letters as it is typed. Search the lemma instead, or
build the search in BibleWorks' Graphical Search Engine. Greek parsing codes work.

### Spanish

Switch to a Spanish version (`r60`, `r95`, `rva`, `srv`, `rvg`, `lba`, `nbh`, `nvi`, `cab`,
`bnp`, `per`) and search as in English. Accents and ñ must be exact — `.corazón` finds 808
verses in R60, `.corazon` none (the server then suggests the fix). Use `?` or `*` when
unsure. For passages, Spanish book names are translated for you (`Juan`, `Génesis`,
`1 Corintios`, `Apocalipsis`…), since BibleWorks itself only accepts English names.

### Large results

Copying a results list takes BibleWorks about a second per 50 references. Above 2000 verses
(`max_results`) the server returns the counts only, with a note — narrow the search or raise
the limit. `.and` in the KJV, for example, finds 23,875 verses: counts come back at once,
while copying the list would take about 8 minutes.

---

## Versions and groups

`bw_list_versions` lists about 170 codes by language: ~40 English Bibles plus English
Peshitta translations and other English texts, 11 Spanish, 37 Greek (NA27, LXX,
Byzantine/Majority, TR editions, Westcott-Hort, Tischendorf, Tregelles, von Soden,
morphology editions, Apostolic Fathers, Josephus, Philo), 27 Hebrew/Aramaic/Syriac
(Leningrad, Westminster morphology, Targums, Peshitta, Qumran, Hebrew NTs), 7 Latin, and
Greek manuscript transcriptions.

The list is taken from a full BibleWorks 9 installation. If you don't own a module,
BibleWorks refuses its code and the tool says so. You can add codes in `versions.py`.

Groups for `bw_search_versions`:

| Group | Contents |
|---|---|
| `english_major`, `english_formal`, `english_dynamic`, `english_historic`, `english_catholic`, `english_jewish`, `english_all` | English Bibles |
| `spanish_all` | All Spanish Bibles |
| `greek_nt`, `greek_nt_critical`, `greek_nt_tr_byzantine`, `greek_morphology`, `lxx`, `greek_other` | Greek texts |
| `hebrew_ot`, `hebrew_nt`, `targums`, `syriac`, `qumran` | Hebrew, Aramaic and Syriac |
| `latin`, `manuscripts` | Latin; Greek manuscript transcriptions |

Each version takes 3–5 seconds; a call searches at most 15 unless you raise `max_versions`.
Afterwards BibleWorks is switched back to the version it started with.

---

## Configuration

Optional settings, as environment variables in the server's entry in
`claude_desktop_config.json`:

```json
"bibleworks": {
  "command": "...\\.venv\\Scripts\\python.exe",
  "args": ["...\\server.py"],
  "env": { "BW_RESTORE_CLIPBOARD": "1", "BW_COPY_MAX_WAIT": "300" }
}
```

| Variable | Default | Meaning |
|---|---|---|
| `BW_RESTORE_CLIPBOARD` | `1` | Save your clipboard before each copy and restore it afterwards. `0` turns this off. |
| `BW_COPY_MAX_WAIT` | `300` | Longest wait, in seconds, for one copy while BibleWorks shows its progress window. If exceeded, BibleWorks' copy is cancelled. |
| `BW_COPY_BUTTON_XY` | — | Position of the search panel's Copy button (`x,y` in pixels from the window's top-left), only if it can't be found automatically. |
| `BW_EXE` | `bw900.exe` | The BibleWorks program's file name (e.g. `bw1000.exe` to try BibleWorks 10). |

---

## Limitations

- **BibleWorks must be open**, and each request briefly brings it forward and uses the
  keyboard. Requests run one at a time; don't type into BibleWorks while one runs.
- **Passages are copied one verse at a time** (about 2–3 seconds per verse), because
  BibleWorks' Browse copy holds one verse. `max_verses` (60) caps long passages.
- **`bw_analysis` reads the word you last hovered over.** The server can't point at a word
  itself: the Browse window is a rich-text control that exposes no word positions.
- **Hebrew parsing-code searches** are not possible (see [Search syntax](#greek-and-hebrew)).
- **Romanized Hebrew in lexicon entries** (Holladay's transliteration font) is returned as
  is; the Hebrew and Greek themselves are converted to Unicode.
- **Changing BibleWorks' search limits** is not supported; searches use whatever limits are
  set in BibleWorks.
- `pywinauto` may warn that a 32-bit program is driven from 64-bit Python. It is harmless:
  only standard Windows messages, keystrokes and the clipboard are used.

---

## Troubleshooting

| Problem | What to do |
|---|---|
| **bibleworks** isn't listed in Claude, or shows an error | Check the paths in the config (double backslashes, the folder really exists, `.venv` was created by `setup.bat`), check the JSON with a validator, then fully quit Claude from the tray and reopen it. |
| "BibleWorks 9 is not running" | Open BibleWorks and close its Getting Started window. |
| "A dialog open that the server could not close" | Close the BibleWorks window it names and try again. |
| "The Copy menu did not open" | Close any open BibleWorks menu or dialog. If the Copy button moved, set `BW_COPY_BUTTON_XY`. |
| "…cannot be found in the current search version" | Check the spelling for that version (Spanish accents!), the language of the version, or use a wildcard. |
| A passage comes back in the wrong version | Check the Copy Format Options in [installation step 3](#3-check-two-bibleworks-settings). |
| Only counts, no references | More than `max_results` verses: narrow the search or raise the limit. |
| Anything else | Run `.venv\Scripts\python test_bw.py inspect` with BibleWorks open and look at `inspect_output.txt`; then `run_tests.bat`. |

---

## Testing

Both test scripts drive the real BibleWorks, so it must be open, and the mouse and keyboard
should be left alone while they run.

- **`run_tests.bat`** (`test_bw.py`) — 40 checks: English, Greek, Hebrew and Spanish
  searches, reference and text copies, passages, the Analysis pane, multi-version searches,
  no-hit and very large searches, one-chapter books and Spanish book names. Output:
  `test_output.txt`.
- **`run_robust.bat`** (`test_robust.py`) — 8 checks: your clipboard (plain text, formatted
  text, an image, empty) is unchanged after searches and passages; searching while
  BibleWorks is minimized, with a BibleWorks message left open, or with the mouse moving
  over the text; and a clear message when BibleWorks isn't running. Output:
  `robust_output.txt`.

The last sixteen checks of `test_bw.py` compare with exact counts from the reference
installation (e.g. `'love one another` in the NKJV: 12 verses). With different module
versions a count can differ without anything being wrong. The output files are git-ignored
because they contain Bible text.

---

## Project layout

| File | Purpose |
|---|---|
| `server.py` | The MCP server and its tools |
| `bw_driver.py` | Drives BibleWorks: command line, dialogs, Copy menu, clipboard, panes |
| `translit.py` | Unicode Greek/Hebrew → BibleWorks transliteration |
| `bwgreek.py` | BibleWorks Greek font (BWGRKL) → Unicode |
| `rtf_text.py` | Reads RTF copies, converting by font and character set |
| `books.py` | Spanish book names → BibleWorks abbreviations |
| `versions.py` | Version codes, names and search groups |
| `setup.bat`, `print_config.py`, `requirements.txt` | Installation |
| `test_bw.py`, `run_tests.bat` | Functional tests against a running BibleWorks |
| `test_robust.py`, `run_robust.bat` | Clipboard and robustness tests |
| `diag_copy.py` | Clipboard diagnostic used while developing |
| `docs/USER_GUIDE.md` | Everyday use: what to ask, tips, fixes |
| `docs/DEVELOPMENT.md` | How BibleWorks 9 is driven, and what was learned building this |
| `CHANGELOG.md` | Changes, and the problems found and fixed while testing |

Contributions are welcome — please run both test scripts before sending a change, and read
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) first: BibleWorks has a few traps (its command line
crashes on a select-all message, and closing its copy window cancels the copy).

---

## License and legal

The code is released under the [MIT License](LICENSE).

BibleWorks is a trademark of BibleWorks, LLC. This project is independent and not
affiliated with or endorsed by BibleWorks, LLC or Anthropic. It only reads what your own
licensed copy of BibleWorks displays and copies; it does not extract, decrypt or
redistribute BibleWorks' databases. Bible texts, lexicons and morphological databases
returned by the tools remain under their publishers' copyrights — use them within the terms
of your BibleWorks license.

# How the server drives BibleWorks 9

Notes for whoever maintains this. Everything here was found by inspecting and testing
BibleWorks 9.0.005f.1 on Windows with the Claude desktop app.

## The window

`test_bw.py inspect` lists the controls. The ones that matter:

| Part | Window class | Notes |
|---|---|---|
| Main window | `BwFrame` | Title starts with "BibleWorks" |
| Command line | `CCCLEDIT` | Custom control. **Send it keystrokes only.** A standard select-all message (`EM_SETSEL 0,-1`) closed BibleWorks. |
| Status labels | `BWStatic` along the bottom | First label: result of the last search, e.g. `165 verses, 18 forms, 177 hits 0.03 secs` (singular "1 verse, 1 hit" too). Second: the search version. Read with `GetWindowText`, which sends the control nothing. |
| Search results list | `ListBox` | Not read directly; the Copy menu is used instead. |
| Copy button | `Button` "Copy" | Opens a standard popup menu (`#32768`). |
| Browse window, Analysis pane | `TerClass` | A rich-text editor. Ctrl+A, Ctrl+C works in the Analysis pane (copies RTF); in the Browse window it copies nothing. |
| Browse header | `ComboBox` ×5 | Reference, version, book, chapter, verse. The reference combo is owner-drawn and returns junk. |
| Messages | `#32770` and `BWDialog` | BibleWorks uses both kinds. |
| Startup | "BibleWorks Getting Started" | Shown at launch unless turned off. |

## The command line

- Escape moves the cursor to the command line. With the word list open, Escape closes the
  list and keeps the text; with no list open, **Escape clears the line**.
- While typing, BibleWorks shows a word-completion list, a top-level window of class
  `POPUPWORDLISTMENU`. The server types the command, presses Escape only while that window is
  showing, then presses Enter. It must not react to other windows: the `WORDTIP` gloss
  appears whenever the mouse rests on a word, and the list closes by itself after some
  input (`.pisteuw@via*`), so an Escape sent then clears the line.
- The command line's text can't be read back (`GetWindowText` returns '' on `CCCLEDIT`).
- In a Greek or Hebrew version a leading `.` only means "search" when it is typed. Text put
  in with `WM_SETTEXT` is read as Greek, where `.` is an accent, and BibleWorks reports
  "Could not find the verse reference".
- BibleWorks switches the Windows keyboard layout for some versions (Spanish for R60). The
  server sends characters as Unicode packets (`pywinauto` `send_keys`, `vk_packet`), so the
  layout does not matter. Clicking keys by position would type the wrong symbols.
- Transliteration (confirmed by typing): Greek `abgdezhqiklmnxoprsjtufcyw`, final ς as `j`
  or `s`. Hebrew `abgdhwzxjyklmns[pcqrfvt` (ח=x ט=j ע=[ צ=c שׂ=f שׁ=v) in reading order, final
  forms automatic. Searches ignore accents and vowel points. Spanish needs exact accents.

## Knowing a search finished

The first `BWStatic` label changes when a search completes. The server waits for it to
change (up to 10 s). A search that finds nothing shows a message instead ("The following word
or form cannot be found…"), which the server closes and reports. Switching versions does not
change that label, so `set_version` checks the second label (the search version) instead.

## Getting results out

The search panel's Copy menu, driven with the keyboard after a mouse click on "Copy":

1. Repeat Last Copy Command
2. Copy Verse List + Text ▸ Copy to Clipboard
3. Copy Selected Results List Verse ▸
4. Copy Browse Window Verses ▸
5. Popup Copy Window
6. Copy Verse List (no Text)
7. Copy Format Options ▸

Item positions are read from the menu (`MN_GETHMENU`, `GetMenuString`) where possible, with
this order as the fallback.

- BibleWorks writes all clipboard formats in one burst (text, RTF and others).
- Large copies first ask "Ready to transfer N verses. Is this OK?"; the server answers Yes.
- **While copying, BibleWorks briefly opens a window of its own.** An early version closed
  every BibleWorks dialog it saw, which cancelled copies at random points. The server now
  leaves all windows alone during a copy except the transfer prompt, and never closes a window
  whose only button is Cancel.
- **Copying a results list runs at about 50 references a second**, behind a "BibleWorks List
  Copy" window whose only button is Cancel. The server waits while that window is open (up to
  `BW_COPY_MAX_WAIT`), presses Cancel if it gives up, and does not copy lists above
  `max_results` (2000) at all.
- **The user's clipboard is saved in full before a copy and restored after it:** every format
  is copied as raw memory (`GetClipboardDataHandle` + `GetGlobalMemory`) except GDI-handle
  formats, which Windows rebuilds from `CF_DIB`.
- The server reads the clipboard once, after its change counter has been still for 1.2 s,
  without opening it in the meantime. Verse copies are checked against the hit count and
  copied once more if lines are missing; the RTF copy is used if it is more complete.
- *Copy Browse Window Verses* copies only the verse the Browse window is on, even after
  going to a range or a chapter. `bw_goto` therefore steps through a passage verse by verse
  and reads the Browse header (chapter, verse) after each step; when BibleWorks lands
  somewhere other than the verse asked for, or says it can't find it, that chapter has
  ended.
- References: the command line only takes English book names, whatever the version, so
  `books.py` translates Spanish names (`Juan 3:16` → `Joh 3:16`). In one-chapter books
  (Obadiah, Philemon, 2-3 John, Jude) a bare number is a verse, as BibleWorks reads it.
- A finished search shows "N verses, N forms, N hits" or "No Matches in Specified Range" in
  the status bar; a large search first shows an in-between text, so only those two forms
  count as finished.
- Copy settings are per menu item (Copy Format Options). Saving one item's dialog changed
  another item's reference format once; check both after editing.

## Fonts and encodings

- Verse copies are Unicode for Greek and Hebrew.
- The Analysis pane copies as RTF. Greek is in the `BWGRKL` font, ASCII codes with accents
  after the letter (`o[j` = ὅς, `avrch/|` = ἀρχῇ, `VEn` = Ἐν); `bwgreek.py` converts it.
  Hebrew is in a font with `\fcharset177`, so its bytes are Windows-1255 (`òÈùÒÈä` =
  עָשָׂה); `rtf_text.py` decodes each font with its own code page.
- BWGRKL map used: `v` smooth, `` ` `` rough, `,` acute, `.` grave, `/` circumflex,
  `;` smooth+acute, `'` smooth+grave, `=` smooth+circumflex, `[` rough+acute, `]` rough+grave,
  `-` rough+circumflex, `|` iota subscript, `+` diaeresis, `V` elision (or smooth breathing
  before a capital), `j` final sigma, `(` comma, `Å` full stop.

## 32-bit BibleWorks, 64-bit Python

BibleWorks is 32-bit. The server runs on 64-bit Python and avoids calls that pass structures
between processes: it uses `WM_GETTEXT`/`GetWindowText`, the clipboard, keystrokes and mouse
clicks. `ctypes` prototypes are declared so handles are passed correctly.

## Testing

`test_bw.py` runs against the real program (40 checks; the last sixteen fail on a wrong count). Results on the reference machine:

| Check | Expected |
|---|---|
| NKJ `'love one another` | 12 verses, 3 forms, 13 hits; 12 labelled verse lines in the text copy |
| BNM `.agaph*` | 165 verses, 18 forms, 177 hits |
| BNM `.ἀγάπη` (Unicode, lemma search) | 106 verses, 5 forms, 116 hits |
| BNM `.λόγος` / `.logos` | 317 verses, 8 forms, 330 hits |
| BNT, BYZ, WHT `.λόγος` | 65 verses each |
| R60 `.corazón` | 808 verses, 1 form, 873 hits |
| R60 `.corazon` | "cannot be found" message, reported |
| R60 `'el reino de Dios` | 57 verses, 4 forms, 58 hits |
| WTT `.yhwh` | 5195 verses, 6007 hits |
| WTT `.אֱלֹהִים` (Unicode) | 635 verses, 680 hits |
| KJV / ESV / NIV `'everlasting life` | 11 / 1 / 1 verses |
| Joh 3:16 after switching to BNM | Greek with lemma@parsing for each word |
| BNM `.πιστεύω@via*` / `.ἀγαπάω@vp*` | 52 verses (9 forms, 53 hits) / 34 verses (14 forms, 37 hits) |
| KJV `Rom 8:38-9:2` / `Ps 23` | 4 verses / 6 verses |
| WTM `.חֶסֶד` (lemma) | 245 verses, 23 forms, 255 hits (WTT, exact form: 77) |
| WTM `Ps 23:6` | `אַךְ@Pd+…` first, `(Psalm 23:6 WTM)` last |
| WTM `.חֶסֶד@ncmsc*` | not found, with the Hebrew parsing-code hint |
| KJV / NKJ / ESV `'everlasting life` | 11 / 13 / 1 verses |
| BNT, GNT, WHT, TIS, TRG2 / MET `.λόγος` | 65 verses each / 67 |
| KJV `.Melchizedek Goliath` | "No Matches in Specified Range": 0 verses, returned at once |
| KJV `.faith` / `.faith !works` / `.bapti*` | 231 / 216 / 91 verses |
| KJV `.and` | 23,875 verses: counts only, list not copied (`max_results`) |
| KJV `Jude 24-25`; R60 `Juan 3:16`, `1 Corintios 13:4-7` | 2 verses; John 3:16 (amó); 4 verses |

BibleWorks copies result lists at about 50 references a second, behind a "BibleWorks List
Copy" window with only a Cancel button. Closing that window cancels the copy, so the
server leaves it alone while waiting and presses Cancel only when it gives up.

`test_robust.py` (`run_robust.bat`) checks the clipboard (plain and formatted text, an image
and an empty clipboard must survive a search or passage) and awkward states (BibleWorks
minimized, a message left open, the mouse moving over the Browse window, BibleWorks not
running). It writes `robust_output.txt`. Result on the reference machine: 8 of 8.

Dialog buttons are pressed with `WM_COMMAND` and the button's control ID: a posted
`BM_CLICK` is ignored by a dialog that is not the active window.

`diag_copy.py` records clipboard activity during one copy; it found the copy-cancelling bug.
`test_bw.py inspect` writes the control list, the first thing to read when BibleWorks
behaves differently.

## Maintaining the server

- **Claude runs the server from this folder's `.venv`.** After changing any `.py` file, fully
  quit and reopen Claude so it starts the new code. `test_bw.py` can be run at any time
  without restarting Claude, but not while Claude is using BibleWorks.
- **Changing the folder:** create a fresh `.venv` with `setup.bat` (a venv records its own
  path) and update both paths in Claude's config.
- **Version codes** live in `versions.py`; codes and names were read from BibleWorks' version
  menu (Browse window → version list). Add new modules there.
- **Pure-Python parts** (`translit.py`, `bwgreek.py`, `rtf_text.py`) can be tested on any
  machine; everything in `bw_driver.py` needs Windows and a running BibleWorks.
- Record notable changes in `CHANGELOG.md`.

## Not possible yet

- **Hebrew searches with a parsing code** (`.xsd@ncmsc*` in WTM). In a Hebrew version the
  command line maps typed keys to Hebrew: `@` becomes final pe and the code becomes Hebrew
  letters. Pasting keeps the code in Latin but BibleWorks still reports "not found", even
  for the exact text that works when picked from the word list, so the list inserts
  something that can't be reproduced from outside. `bw_search` answers with a hint
  (search the lemma, or use the Graphical Search Engine). Greek parsing codes work.
- **Holladay's romanized Hebrew** in the Analysis pane (`µ¹zût` for ḥāzût) uses a
  transliteration font that is not converted yet; the Hebrew itself is correct.

- Pointing at a word in the Browse window to fill the Analysis pane: `TerClass` exposes no
  word positions. A future version could locate words from a screenshot.
- Reading BibleWorks' databases directly: they are a private format, and licensed modules
  are encrypted. The server only uses what BibleWorks itself shows and copies.

# Using BibleWorks with Claude: user guide

This guide is for everyday use. For installation see the [README](../README.md).

## Before you start

- **Open BibleWorks 9** and close its Getting Started window. Claude works with the copy
  that is already open.
- **Use any chat in the Claude desktop app.** The BibleWorks tools load by themselves.
- **Say "BibleWorks" in your request** ("in BibleWorks…", "use BibleWorks to…") so Claude
  uses your copy rather than its other Bible tools.
- **Leave BibleWorks alone while Claude is working.** For a few seconds per step Claude types
  into BibleWorks and clicks its menus.
- **Your clipboard is safe.** Whatever you have copied (text, formatting, an image, files) is
  saved before each BibleWorks copy and put back afterwards.

## What to ask

### Find a word or phrase

- "In BibleWorks, find every verse with 'grace' and 'faith' in the ESV."
- "Search BibleWorks for the phrase 'kingdom of heaven' in the KJV and show me the verses."
- "How many times does 'love one another' appear in the NKJV?"

### Greek and Hebrew

Write the word in Greek or Hebrew letters, or just describe it. Claude handles the
BibleWorks transliteration.

- "Search BibleWorks for ἀγάπη in BNM and list the references."
- "How often does חֶסֶד occur in WTT?"
- "Find every form of the verb πιστεύω in the Greek NT."
- "Show me John 1:1 in BNM with the parsing of each word."

### Spanish

Use the correct accents. If you are unsure of one, Claude can use a wildcard.

- "Busca 'el reino de Dios' en la Reina-Valera 1960 y muéstrame los versículos."
- "Find corazón in R60 and LBA and compare the counts."

### Compare versions or editions

- "Compare how often 'everlasting life' appears across the major English Bibles."
- "Compare λόγος across the Greek NT editions (NA27, Majority Text, Westcott-Hort, TR)."
- "Search the Targums for this word…" or "Check this in the Latin Vulgate."

### Read a passage

- "In BibleWorks, show me Romans 8:28–30 in the NAU."
- "Show me Romans 8:38–9:2 in the ESV." (ranges can cross chapters)
- "Give me Psalm 23 in the KJV." (whole chapters work too)
- "Give me Genesis 1:1 in WTT, and in the LXX (LXT)."
- "Muéstrame Juan 3:16 en la R60." (Spanish book names work too)
- "Show me Jude 24–25." (in one-chapter books — Obadiah, Philemon, 2–3 John, Jude — a plain
  number is a verse)

BibleWorks copies one verse at a time, so a passage takes about 2–3 seconds per verse: a
short psalm about 15 seconds, a long chapter a minute or two. Claude stops at 60 verses
unless you ask for more.

### Lexicon and parsing for one word

Claude cannot point at a word by itself yet, so you hover and Claude reads:

1. In BibleWorks, rest the mouse on the word in the Browse window.
2. Ask: "Read the BibleWorks Analysis pane for that word."

### Combine with Claude's other tools

- "Find δικαιοσύνη in Romans in BibleWorks, then tell me what the church fathers said
  about Romans 3:21."
- "Search BibleWorks for every mention of Bethel, then show me where it is on a map."

## Tips

- **Version codes.** Ask "Which BibleWorks versions do I have?" for the full list of about
  170. Common ones:

  | Language | Codes |
  |---|---|
  | English | kjv, nkj, esv, nas, nau, niv, nrs, rsv, nlt, net, csb, asv |
  | Greek | bnm (NA27 with parsing), bnt, byz, ste, scr, wht, tis, lxt (Septuagint) |
  | Hebrew | wtt (Leningrad), wtm (with parsing) |
  | Spanish | r60, r95, rva, srv, rvg, lba, nbh, nvi |
  | Latin | vul, nov |

- **Large searches.** Ask for references and hit counts first, then the full text of the
  verses you want. Hundreds of full verses make a very long answer. Above 2,000 verses Claude
  gets the counts only (copying 20,000 references would take BibleWorks several minutes);
  narrow the search or ask Claude to raise the limit.
- **Comparing versions** takes 3–5 seconds per version: about a minute for 12. Claude does
  up to 15 per request unless you ask for more. Ready-made groups include *major English
  Bibles*, *Greek NT editions*, *critical texts*, *TR/Byzantine texts*, *Targums*, *Syriac*,
  *Latin* and *all Spanish Bibles*.
- **Grammar searches.** In BNM (and other Greek morphology versions) you can ask
  grammatical questions, such as "every aorist passive of λύω", and Claude builds the
  BibleWorks search. In Hebrew, parsing codes can't be entered from outside BibleWorks; a
  word searched in WTM finds every form of that lemma, and you can build finer Hebrew
  searches in BibleWorks' Graphical Search Engine.
- **Exact commands.** If you know BibleWorks syntax you can give it directly:
  "Run `.dik*` in BNM."
- **Greek in a Greek version, Hebrew in a Hebrew one.** A Greek word searched in the NKJV
  finds nothing.

## If something goes wrong

| Message or problem | What to do |
|---|---|
| "BibleWorks 9 is not running" | Open BibleWorks, close its startup window, ask again. |
| "A dialog open that the server could not close" | Close the BibleWorks window it names, ask again. |
| "Word cannot be found" | Check the spelling for that version, including Spanish accents; try a wildcard. |
| A passage comes back in the wrong version | Check BibleWorks' Copy Format Options (see the README, installation step 3). |
| Only counts, no list of references | The search found more than 2,000 verses: narrow it, or ask Claude to raise the limit. |
| The BibleWorks tools don't appear in Claude | Check that Settings (Developer, or Local MCP servers) lists bibleworks as running; then fully quit Claude from the system tray and reopen it. See the README's Troubleshooting. |

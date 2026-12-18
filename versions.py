"""Version codes of BibleWorks 9, as read from the version menu of a full installation.

This is a fixed table, not read from your copy at run time: a code for a module you don't
own is simply refused by BibleWorks (bw_set_version reports it). Add codes here if you have
modules that are not listed.
"""

ENGLISH_BIBLES = {
    "asv": "American Standard Version (1901)",
    "bbe": "The Bible in Basic English (1949/64)",
    "ceb": "Common English Bible",
    "cjb": "The Complete Jewish Bible (1998)",
    "csb": "Holman Christian Standard Bible",
    "csbo": "Holman Christian Standard Bible (2005)",
    "dby": "The Darby Bible (1884/1890)",
    "dra": "Douay-Rheims American Edition (1899)",
    "erv": "English Revised Version (1885)",
    "esv": "English Standard Version (2007 update)",
    "gnv": "Geneva Bible (1599)",
    "gwn": "God's Word to the Nations",
    "jps": "Jewish Publication Society OT (1917)",
    "kjv": "King James (1611/1769) with Strong's codes",
    "kjg": "King James with Strong's and Geneva Notes",
    "kja": "King James Version Apocrypha",
    "lxe": "LXX English Translation (Brenton)",
    "lxa": "Brenton LXX with Apocrypha",
    "mit": "MacDonald Idiomatic Translation",
    "nab": "New American Bible (Revised Edition 2011)",
    "nabo": "New American Bible (1991)",
    "nas": "New American Standard Bible with codes (1977)",
    "nau": "New American Standard Bible with codes (1995)",
    "net": "NET Bible",
    "nib": "New International Version (UK)",
    "nirv": "New International Reader's Version",
    "niv": "New International Version (2011, US)",
    "njb": "New Jerusalem Bible",
    "nkj": "New King James Version (1982) with codes",
    "nlt": "New Living Translation",
    "nrs": "New Revised Standard Version (1989)",
    "pnt": "Bishop's New Testament (1595)",
    "rsv": "Revised Standard Version (1952)",
    "rwb": "Revised Webster Update (1995) with codes",
    "tniv": "Today's New International Version",
    "tnk": "JPS Tanakh (1985)",
    "tnt": "Tyndale's New Testament (1534)",
    "web": "The Webster Bible (1833)",
    "ylt": "Young's Literal Translation (1862/1898)",
    "bht": "Transliterated Hebrew OT",
}

ENGLISH_SYRIAC_TRANSLATIONS = {
    "eth": "Peshitta, Etheridge translation (1849)",
    "lew": "Lewis Peshitta NT translation (1896)",
    "mgi": "Magiera Peshitta NT translation with footnotes (2006)",
    "mrd": "Peshitta, James Murdock translation (1852)",
    "nor": "Norton Peshitta NT translation (1851)",
}

ENGLISH_OTHER_TEXTS = {
    "ape": "Apostolic Fathers, English translation",
    "hon": "Hone NT Apocrypha",
    "jam": "James NT Apocrypha",
    "joe": "Josephus Works",
    "jte": "Jerusalem Targum, English",
    "oke": "Targum Onkelos in English (Etheridge)",
    "ope": "OT Pseudepigrapha",
    "otp": "Charles OT Pseudepigrapha",
    "phe": "Philo",
    "pje": "Targum Pseudo-Jonathan in English (Etheridge)",
    "pst": "Psalms Targum, English",
    "qbe": "Dead Sea Scrolls, English biblical text",
    "rod": "Rodkinson Mishnah",
    "wcs": "Westminster Standards",
}

SPANISH = {
    "r60": "Reina-Valera Revised 1960",
    "r95": "Reina-Valera Update (1995)",
    "rva": "Reina-Valera Actualizada (1989)",
    "srv": "Reina-Valera (1909)",
    "rvg": "Reina Valera Gómez",
    "lba": "La Biblia de las Américas (1986)",
    "nbh": "Nueva Biblia de los Hispanos",
    "nvi": "La Nueva Versión Internacional (1979)",
    "cab": "Castilian Bible Version (2003)",
    "bnp": "La Biblia de Nuestro Pueblo (Alonso translation)",
    "per": "La Biblia del Peregrino (Alonso translation)",
}

GREEK = {
    "bnt": "BibleWorks NT (NA27)",
    "bnm": "BibleWorks NT Morphology (NA27, lemma and parsing for each word)",
    "bgt": "BibleWorks Greek LXX/BNT",
    "bgm": "BibleWorks LXX/BNT Morphology",
    "lxt": "LXX Septuaginta (Rahlfs)",
    "blm": "BibleWorks LXX Morphology",
    "byz": "Robinson-Pierpont Majority Text (1995)",
    "bym": "Robinson-Pierpont Morphology",
    "bft": "Robinson-Pierpont Greek NT",
    "bfm": "Friberg-Robinson-Pierpont Greek NT Morphology",
    "gnt": "Friberg NT (UBS3/4)",
    "gnm": "AGNT2 Friberg GNT Morphology",
    "ste": "Stephanus (Robert Estienne) NT (1550)",
    "stm": "Stephanus 1550 Morphology",
    "scr": "Scrivener NT (1894)",
    "scm": "Scrivener 1894 NT Morphology",
    "tbt": "Trinitarian Bible Society Greek NT",
    "tbm": "Trinitarian Bible Society Greek NT Morphology",
    "wht": "Westcott and Hort NT",
    "whm": "Westcott-Hort Morphology",
    "tis": "Tischendorf NT (8th ed.)",
    "tim": "Tischendorf NT Morphology",
    "trg1": "Tregelles Greek NT (uncorrected)",
    "trg2": "Tregelles Greek NT (corrected)",
    "vst": "von Soden NT",
    "met": "Metaglottisis Greek NT (2004)",
    "goc": "Greek Orthodox Church NT",
    "rpt": "Revised Patriarchal Text (Greek NT)",
    "mgk": "Modern Greek Bible",
    "apf": "Apostolic Fathers, Greek",
    "apm": "Apostolic Fathers Morphology",
    "jos": "Josephus, Greek text",
    "jom": "Josephus Greek Morphology",
    "phi": "Works of Philo, Greek",
    "phm": "Works of Philo Morphology",
    "opg": "OT Greek Pseudepigrapha",
    "opm": "OT Greek Pseudepigrapha Morphology",
}

HEBREW_ARAMAIC_SYRIAC = {
    "wtt": "Leningrad Hebrew Old Testament (BHS text)",
    "wtm": "Westminster Hebrew OT Morphology (lemma and parsing for each word)",
    "jdp": "Hebrew Accent Tagging by Dr. J. D. Price",
    "dlz": "Delitzsch Hebrew NT",
    "hnt": "Salkinson-Ginsburg Hebrew NT",
    "qst": "Qumran Sectarian Manuscripts (text)",
    "qsm": "Qumran Sectarian Manuscripts (morphology)",
    "tar": "Targumim, Aramaic OT (text)",
    "tam": "Targumim, Aramaic OT (morphology)",
    "nft": "Targum Neofiti",
    "nfm": "Targum Neofiti Morphology",
    "nmt": "Targum Neofiti marginalia",
    "nmm": "Targum Neofiti marginalia (morphology)",
    "pjt": "Targum Pseudo-Jonathan (text)",
    "pjm": "Targum Pseudo-Jonathan Morphology",
    "cgt": "Targum Cairo Geniza (text)",
    "cgm": "Targum Cairo Geniza Morphology",
    "ftt": "Fragment Targums / Neofiti marginalia / Sheni to Esther (text)",
    "ftm": "Fragment Targums / Neofiti marginalia / Sheni to Esther (morphology)",
    "pes": "Peshitta",
    "peh": "Peshitta (with Hebrew letters)",
    "pem": "Magiera Peshitta Morphology (2006)",
    "pmh": "Magiera Peshitta Morphology, Hebrew font (2006)",
    "pha": "1905 BFBS Peshitto",
    "pyp": "Paul Younan Peshitta",
    "osc": "Old Syriac Gospels (Curetonian)",
    "oss": "Old Syriac Gospels (Sinaiticus)",
}

LATIN = {
    "vul": "Latin Vulgate",
    "vulm": "Vulgate with Morphology",
    "nov": "Nova Vulgata",
    "vuc": "Biblia Vulgata Clementina 1598 with Glossa Ordinaria (Migne, 1880)",
    "vuo": "Online Bible Vulgate mapped to KJV",
    "apl": "Apostolic Fathers (Latin)",
    "jol": "Josephus (Latin section)",
}

MANUSCRIPTS = {
    "m-01a": "Codex Sinaiticus (a)", "m-01a-m": "Codex Sinaiticus Morph (a)",
    "m-01b": "Codex Sinaiticus (b)", "m-01b-m": "Codex Sinaiticus Morph (b)",
    "m-01c": "Codex Sinaiticus (c)", "m-01c-m": "Codex Sinaiticus Morph (c)",
    "m-01d": "Codex Sinaiticus (d)", "m-01d-m": "Codex Sinaiticus Morph (d)",
    "m-02a": "Codex Alexandrinus (a)", "m-02b": "Codex Alexandrinus (b)", "m-02c": "Codex Alexandrinus (c)",
    "m-03a": "Codex Vaticanus (a)", "m-03b": "Codex Vaticanus (b)", "m-03c": "Codex Vaticanus (c)",
    "m-03d": "Codex Vaticanus (d)",
    "m-05a": "Codex Bezae (a)", "m-05b": "Codex Bezae (b)", "m-05c": "Codex Bezae (c)",
    "m-012a": "Codex Boernerianus (a)", "m-012b": "Codex Boernerianus (b)", "m-012c": "Codex Boernerianus (c)",
    "m-032a": "Codex Washingtonianus (a)", "m-032b": "Codex Washingtonianus (b)",
    "m-1141a": "Minuscule 1141 (a)", "m-1141b": "Minuscule 1141 (b)", "m-1141c": "Minuscule 1141 (c)",
}

# Sets for searching several versions at once.
GROUPS = {
    "english_major": ["kjv", "nkj", "esv", "nas", "nau", "niv", "nrs", "rsv", "nlt", "csb", "net", "asv"],
    "english_formal": ["kjv", "nkj", "esv", "nas", "nau", "rsv", "nrs", "asv", "ylt", "dby"],
    "english_dynamic": ["niv", "nlt", "ceb", "gwn", "net", "bbe", "nirv", "tniv"],
    "english_historic": ["tnt", "gnv", "pnt", "kjv", "erv", "asv", "dby", "web", "ylt", "dra"],
    "english_catholic": ["dra", "nab", "nabo", "njb", "rsv", "nrs"],
    "english_jewish": ["jps", "tnk", "cjb"],
    "english_all": list(ENGLISH_BIBLES),
    "spanish_all": list(SPANISH),
    "greek_nt": ["bnt", "byz", "bft", "gnt", "ste", "scr", "tbt", "wht", "tis", "trg2", "vst", "met", "goc", "rpt"],
    "greek_nt_critical": ["bnt", "gnt", "wht", "tis", "trg2", "met"],
    "greek_nt_tr_byzantine": ["ste", "scr", "tbt", "byz", "bft", "goc", "rpt"],
    "greek_morphology": ["bnm", "bgm", "blm", "bym", "bfm", "gnm", "stm", "scm", "tbm", "whm", "tim", "apm", "jom", "phm", "opm"],
    "lxx": ["lxt", "blm"],
    "greek_other": ["apf", "jos", "phi", "opg", "mgk"],
    "hebrew_ot": ["wtt", "wtm"],
    "hebrew_nt": ["dlz", "hnt"],
    "targums": ["tar", "nft", "pjt", "cgt", "ftt", "nmt"],
    "syriac": ["pes", "peh", "pha", "pyp", "osc", "oss"],
    "qumran": ["qst"],
    "latin": ["vul", "nov", "vuc", "vuo"],
    "manuscripts": ["m-01a", "m-02a", "m-03a", "m-05a", "m-032a"],
}

ALL = {
    **ENGLISH_BIBLES, **ENGLISH_SYRIAC_TRANSLATIONS, **ENGLISH_OTHER_TEXTS, **SPANISH,
    **GREEK, **HEBREW_ARAMAIC_SYRIAC, **LATIN, **MANUSCRIPTS,
}

GREEK_CODES = set(GREEK) | {c for c in MANUSCRIPTS}
HEBREW_CODES = set(HEBREW_ARAMAIC_SYRIAC)


def summary() -> str:
    """All version codes and names by language, plus the search groups, as text for ``bw_list_versions``."""
    def block(title, table):
        """One titled section of codes and names."""
        return title + ":\n" + "\n".join(f"  {code}  {name}" for code, name in table.items())

    return "\n\n".join([
        block("English Bibles", ENGLISH_BIBLES),
        block("English translations of the Syriac Peshitta", ENGLISH_SYRIAC_TRANSLATIONS),
        block("Other texts in English", ENGLISH_OTHER_TEXTS),
        block("Spanish", SPANISH),
        block("Greek (morphology editions show lemma and parsing for each word)", GREEK),
        block("Hebrew, Aramaic and Syriac", HEBREW_ARAMAIC_SYRIAC),
        block("Latin", LATIN),
        block("Greek manuscript transcriptions (letters a-d are layers of the text)", MANUSCRIPTS),
        "Groups for bw_search_versions: " + ", ".join(f"{k} ({len(v)})" for k, v in GROUPS.items()),
    ])

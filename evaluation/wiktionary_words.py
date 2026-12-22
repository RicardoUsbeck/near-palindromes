"""Extract German word lists from a German Wiktionary dump.

Usage: python wiktionary_words.py DUMP.xml.bz2 forms.tsv.gz lemmas.tsv.gz bases.tsv.gz
DUMP is dewiktionary-DATE-pages-articles-multistream.xml.bz2 from
https://dumps.wikimedia.org/dewiktionary/. The count column of the first two lists
is a constant (100). bases.tsv.gz has one title<TAB>base form|base form|... per line; a
title that is itself a base form is listed among its own base forms.
"""
import bz2
import gzip
import html
import re
import sys

LEMMA = {"Substantiv", "Verb", "Adjektiv", "Adverb", "Numerale", "Präposition",
         "Konjunktion", "Interjektion", "Pronomen", "Partikel"}
EXCLUDED = {"Abkürzung", "Toponym", "Nachname", "Vorname", "Eigenname",
            "Wortverbindung", "Redewendung", "Symbol", "Buchstabe", "Straßenname"}
TITLE = re.compile(r"<title>(.*?)</title>")
KIND = re.compile(r"\{\{Wortart\|([^|}]*)\|Deutsch\}\}")
LANGUAGE = re.compile(r"\(\{\{Sprache\|([^}]*)\}\}\)")
BASE = re.compile(r"\{\{Grundformverweis[^|}]*\|([^|}]+)")


def pages(path):
    """Yield (title, entries, base forms) for main-namespace pages with a German entry.

    Each entry is the set of word classes in one heading. "Reiter" has a noun entry and a
    surname entry, while "Anna" has one entry that is noun and first name at once."""
    title, main, german, entries, bases = None, False, False, [], set()
    with bz2.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if m := TITLE.search(line):
                title, main, german = html.unescape(m.group(1)), False, False
                entries, bases = [], set()
            elif "<ns>0</ns>" in line:
                main = True
            elif "</page>" in line:
                if main and entries:
                    yield title, entries, bases
            else:
                if m := LANGUAGE.search(line):
                    german = m.group(1) == "Deutsch"
                if kinds := set(KIND.findall(line)):
                    entries.append(kinds)
                if german:
                    bases.update(html.unescape(b).split("#")[0] for b in BASE.findall(line))


def main(dump, forms_path, lemmas_path, bases_path):
    forms, lemmas, rows = set(), set(), []
    for title, entries, bases in pages(dump):
        kinds = set().union(*(e for e in entries if not e & EXCLUDED))
        if title.isalpha() and len(title) >= 4 and not title.isupper() and kinds:
            forms.add(title.lower())
            if kinds & LEMMA:
                lemmas.add(title.lower())
                bases.add(title)
            rows.append(f"{title}\t{'|'.join(sorted(bases))}\n")
    for path, words in ((forms_path, forms), (lemmas_path, lemmas)):
        with gzip.open(path, "wt", encoding="utf-8") as f:
            f.writelines(f"{w}\t100\n" for w in sorted(words))
        print(path, len(words))
    with gzip.open(bases_path, "wt", encoding="utf-8") as f:
        f.writelines(rows)


if __name__ == "__main__":
    main(*sys.argv[1:5])

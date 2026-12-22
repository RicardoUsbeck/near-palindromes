"""Word lists for the evaluation. Every function returns lowercased words.

The main list is `german`: words of the German Wikipedia that the German Wiktionary
records as German. Names, foreign words and abbreviations are left out from the start.
"""
import csv
import gzip
import pathlib
import re

ENDINGS = ("em", "en", "er", "es", "e", "n", "s")
WORDFREQ_DE = pathlib.Path(__file__).parents[1] / "wordlists" / "wordfreq-de.tsv.gz"
# wordfreq's large lists for languages with Latin script
LANGUAGES = ("ca", "cs", "de", "en", "es", "fi", "fr", "it", "nb", "nl", "pl", "pt", "sv")


def load(path, minimum=5):
    """Word counts from lines of word<TAB>count."""
    with gzip.open(path, "rt", encoding="utf-8") as f:
        rows = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        return {r[0]: float(r[1]) for r in rows if float(r[1]) >= minimum}


def german(wikipedia, wiktionary):
    """Wikipedia words with a German entry in the Wiktionary."""
    return [w for w in wikipedia if w in wiktionary]


def without_inflections(words):
    """Drop words that are another word of the list plus an ending."""
    known = set(words)
    return [w for w in words
            if not any(w.endswith(e) and w[:-len(e)] in known for e in ENDINGS)]


def monolingual(language, everywhere=None):
    """wordfreq words that are in no other language more frequent than in this one.

    Words with the same letter four times in a row ("sooooo", "hhhh") are left out."""
    from wordfreq import available_languages, get_frequency_dict
    words = {w: f for w, f in get_frequency_dict(language, "large").items()
             if w.isalpha() and w == w.lower() and len(w) >= 4
             and not re.search(r"(.)\1\1\1", w)}
    for other in available_languages("best"):
        if other != language:
            theirs = get_frequency_dict(other, "best")
            words = {w: f for w, f in words.items() if theirs.get(w, 0) <= f}
    return list(words)

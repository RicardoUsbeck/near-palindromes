"""Randfall: does the added edge coincide with a word-internal boundary?

Usage: python randfall_morphology.py WIKIPEDIA.tsv.gz bases.tsv.gz OUT.csv   (needs HanTa 1.2.1)
bases.tsv.gz comes from wiktionary_words.py. Every strong split P + S or S + P of a word
of the German list gets one of these classes, checked in this order:
  inflection  suffix only: the Wiktionary gives the word and the core a common base form
              (Lagerregal-e, Rotor-s)
  morpheme    HanTa puts a morpheme boundary exactly between core and edge
              (Rentner-in, neben-bei)
  chance      neither: the core only looks like a part of the word (Welle, Kette)
"""
import csv
import gzip
import pathlib
import sys
from collections import Counter, defaultdict

from HanTa import HanoverTagger

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "corpus"))
from definitions import splits  # noqa: E402
from wordlists import german, load  # noqa: E402


def read_bases(path):
    """Lowercased word -> set of base forms, and word -> spelling with capitals."""
    bases, spelling = defaultdict(set), defaultdict(set)
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            title, base = line.rstrip("\n").split("\t")
            if title.isalpha() and not title.isupper():
                bases[title.lower()].update(b for b in base.split("|") if b)
                spelling[title.lower()].add(title)
    return bases, spelling


def boundaries(tagger, title):
    """Positions of the morpheme boundaries HanTa finds inside a word."""
    morphemes = [m for m, _ in tagger.analyze(title, taglevel=3)[1]]
    if "".join(morphemes) != title.lower():
        return set()  # the analysis changed letters (umlaut, stem change)
    cuts, position = set(), 0
    for m in morphemes[:-1]:
        position += len(m)
        cuts.add(position)
    return cuts


def classify(word, side, core, cut, bases, spelling, tagger):
    if side == "suffix" and bases[word] & bases.get(core, set()):
        return "inflection"
    if any(cut in boundaries(tagger, t) for t in spelling[word]):
        return "morpheme"
    return "chance"


def main(wikipedia, bases_path, out_path):
    bases, spelling = read_bases(bases_path)
    tagger = HanoverTagger.HanoverTagger("morphmodel_ger.pgz")
    counts = load(wikipedia)
    table, rows = Counter(), []
    for word in german(counts, spelling):
        for side, l, core, edge in splits(word):
            if len(core) >= 4:
                cut = len(core) if side == "suffix" else l
                kind = classify(word, side, core, cut, bases, spelling, tagger)
                table[side, l, kind] += 1
                table[side, "all", kind] += 1
                rows.append((side, l, kind, word, core, edge, int(core in spelling), int(counts[word])))
    rows.sort(key=lambda r: (r[0], r[1], r[2], -r[-1], r[3]))
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["side", "l", "class", "word", "core", "edge", "core_is_word", "count"])
        out.writerows(rows)
    for side in ("suffix", "prefix"):
        for l in (1, 2, 3, "all"):
            print(side, l, {k: table[side, l, k] for k in ("inflection", "morpheme", "chance")})


if __name__ == "__main__":
    main(*sys.argv[1:4])

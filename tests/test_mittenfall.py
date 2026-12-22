import bz2
import csv
import gzip
import json
import pathlib
import subprocess
import sys

import pytest

CORPUS = pathlib.Path(__file__).parents[1] / "corpus"
sys.path.insert(0, str(CORPUS))

from definitions import (is_near_palindrome, is_strong_near_palindrome,  # noqa: E402
                    is_weak_near_palindrome, profile)
from wikitext import strip_markup  # noqa: E402


@pytest.mark.parametrize("word, expected, central", [
    ("rentner", (7, 0, 3), False),
    ("anna", (4, 0, 2), False),
    ("regal", (5, 2, 0), False),     # r-l and e-a differ
    ("neuen", (5, 0, 2), False),
    ("abca", (4, 1, 1), True),
    ("abcxba", (6, 1, 2), True),
    ("abcdea", (6, 2, 1), True),
    ("xbcby", (5, 1, 0), False),     # mismatch outside
    ("axbbya", (6, 1, 1), False),    # mismatch in the middle of the arm
    ("ab", (2, 1, 0), False),        # no matching arm: trivial
])
def test_profile(word, expected, central):
    assert profile(word) == expected
    assert is_near_palindrome(*expected) is central


def test_strip_markup():
    text = ("'''Anna''' ist {{Vorlage|a={{b}}}} ein [[Vorname|Name]].<ref name=\"x\">Quelle</ref> "
            "[[Datei:Bild.jpg|mini|Text mit [[Link]]]] [[Otto]] [http://x.de Seite] "
            "{| class=a\n| Zelle\n|} &nbsp;Ende<br />neu [[Kategorie:Name]]")
    assert strip_markup(text).split() == [
        "Anna", "ist", "ein", "Name.", "Otto", "Seite", "Ende", "neu"]


def page(text, ns=0, extra=""):
    return (f"<page><title>T</title><ns>{ns}</ns>{extra}<revision>"
            f'<text bytes="1" xml:space="preserve">{text}</text></revision></page>')


def test_pipeline(tmp_path):
    dump = tmp_path / "x.xml.bz2"
    streams = ["<mediawiki>",
               page("Anna ANNA Straße a1b &lt;ref&gt;weg&lt;/ref&gt; Café"),
               page("Diskussion", ns=1) + page("Weiter", extra='<redirect title="A" />'),
               page("Abca abca NATO NATO"), "</mediawiki>"]
    dump.write_bytes(b"".join(bz2.compress(s.encode()) for s in streams))
    out = tmp_path / "w.tsv.gz"
    subprocess.run([sys.executable, CORPUS / "count_words.py", dump, "--out", out,
                    "--batch", "2", "--workers", "2"], check=True)
    rows = [line.split("\t") for line in gzip.open(out, "rt", encoding="utf-8").read().splitlines()]
    assert {r[0]: (int(r[1]), int(r[2])) for r in rows} == {
        "anna": (2, 1), "straße": (1, 0), "abca": (2, 0), "nato": (2, 2)}
    meta = json.loads(pathlib.Path(f"{out}.meta.json").read_text())
    assert (meta["articles"], meta["tokens_raw"], meta["tokens_dropped"]) == (2, 9, 2)

    res = tmp_path / "res"
    subprocess.run([sys.executable, CORPUS / "mittenfall.py", out, "--out", res,
                    "--min-count", "1"], check=True)
    summary = json.loads((res / "mittenfall_summary.json").read_text())
    assert summary["types"] == 3  # nato is an acronym
    assert summary["palindromes"]["types"] == 1
    assert summary["near_palindromes"]["1"]["types"] == 1
    assert summary["strong_near_palindromes"]["types"] == 0
    table = list(csv.DictReader(open(res / "mittenfall_by_length.csv")))
    assert sum(int(r["types_any"]) for r in table) == 3


def test_weak_near_palindrome():
    p = profile("abcdefcxba")  # c-c... core pairs: c-x, d-c, e-f
    assert p == (10, 3, 2) and is_weak_near_palindrome(*p) and is_near_palindrome(*p)
    p = profile("abcddxba")  # c-x differs, innermost d-d matches
    assert p == (8, 1, 2) and is_weak_near_palindrome(*p) and not is_near_palindrome(*p)


def test_strong():
    assert is_strong_near_palindrome(*profile("abcxba"))
    assert is_strong_near_palindrome(*profile("abxyba"))
    assert not is_strong_near_palindrome(*profile("abca"))
    assert not is_strong_near_palindrome(*profile("abxyzuvwba"))  # arm 2 < 10 / 4

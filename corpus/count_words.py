"""Build a word-frequency list from a Wikipedia pages-articles-multistream dump.

    python corpus/count_words.py DUMP.xml.bz2 [more parts] --lang de --out words.tsv.gz

A multistream dump is a concatenation of bz2 streams (about 100 pages each), so
workers decode streams independently. Only namespace 0, without redirects.

Output columns: word, count, count_caps (occurrences written in ALL CAPS).
"""
import argparse
import bz2
import gzip
import json
import mmap
import multiprocessing as mp
import re
import sys
import unicodedata
from collections import Counter
from html import unescape

from wikitext import strip_markup

ALPHABETS = {
    "de": "abcdefghijklmnopqrstuvwxyzäöüß",
    "en": "abcdefghijklmnopqrstuvwxyz",
}
MAGIC = re.compile(rb"BZh[1-9]1AY&SY")
PAGE = re.compile(r"<page>(.*?)</page>", re.S)
TEXT = re.compile(r"<text\b[^>]*?(?<!/)>(.*?)</text>", re.S)
# Runs of letters. Digits and underscores are word characters here, so that
# "a1b" is dropped below instead of being split into "a" and "b".
TOKEN = re.compile(r"\w+")


def tokens(text):
    return TOKEN.findall(unicodedata.normalize("NFC", text))


def count_pages(xml, letters):
    words, caps, stats = Counter(), Counter(), Counter()
    for page in PAGE.finditer(xml):
        body = page.group(1)
        if "<ns>0</ns>" not in body or "<redirect " in body:
            continue
        match = TEXT.search(body)
        if not match:
            continue
        stats["articles"] += 1
        words.update(tokens(strip_markup(unescape(match.group(1)))))
    lowered = Counter()
    for word, count in words.items():
        stats["tokens_raw"] += count
        low = word.lower()
        if not letters.issuperset(low):
            stats["tokens_dropped"] += count
            continue
        stats["tokens"] += count
        lowered[low] += count
        if len(word) > 1 and word.isupper():
            caps[low] += count
    return lowered, caps, stats


def stream_ranges(path, batch):
    """Byte ranges of `batch` consecutive bz2 streams."""
    with open(path, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
        starts = [m.start() for m in MAGIC.finditer(mm)]
        size = len(mm)
    # The magic could occur by chance inside a stream; decode() copes with that,
    # because a range is decoded until its bytes are used up.
    cuts = starts[::batch] + [size]
    return [(path, a, b) for a, b in zip(cuts, cuts[1:])]


def decode(path, start, end):
    with open(path, "rb") as f:
        f.seek(start)
        data = f.read(end - start)
    return bz2.decompress(data).decode("utf-8")


_letters = None


def _init(lang):
    global _letters
    _letters = frozenset(ALPHABETS[lang])


def _work(job):
    try:
        return count_pages(decode(*job), _letters)
    except (OSError, ValueError) as err:
        return Counter(), Counter(), Counter({"failed_ranges": 1, f"error: {err}": 1})


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("dumps", nargs="+")
    ap.add_argument("--lang", choices=ALPHABETS, default="de")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=mp.cpu_count())
    ap.add_argument("--batch", type=int, default=20, help="bz2 streams per job")
    args = ap.parse_args()

    jobs = [job for path in args.dumps for job in stream_ranges(path, args.batch)]
    words, caps, stats = Counter(), Counter(), Counter()
    with mp.Pool(args.workers, _init, (args.lang,)) as pool:
        for i, (w, c, s) in enumerate(pool.imap_unordered(_work, jobs), 1):
            words.update(w)
            caps.update(c)
            stats.update(s)
            if i % 50 == 0 or i == len(jobs):
                print(f"{i}/{len(jobs)} {stats['articles']} articles, "
                      f"{len(words)} types", file=sys.stderr, flush=True)
    stats["types"] = len(words)
    with gzip.open(args.out, "wt", encoding="utf-8") as f:
        for word, count in sorted(words.items(), key=lambda x: (-x[1], x[0])):
            f.write(f"{word}\t{count}\t{caps[word]}\n")
    meta = {"lang": args.lang, "dumps": [d.rsplit("/", 1)[-1] for d in args.dumps], **stats}
    with open(args.out + ".meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print(json.dumps(meta, indent=2, ensure_ascii=False))
    if stats["failed_ranges"]:
        sys.exit("Some byte ranges could not be decoded; the counts are incomplete.")


if __name__ == "__main__":
    main()

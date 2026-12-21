"""Case 2: words that are an exact palindrome plus 1 to 3 letters at one edge.

    python corpus/edge.py words.tsv.gz [more parts] --out results/de      (needs numpy)

A word W of length n that is no palindrome itself splits as
  suffix  W = P + S      prefix  W = S + P      with |S| = l and P a palindrome,
where the core P has c = n - l >= 3 letters. A word can have several such splits;
all are counted. A split is strong if the core has at least 2 mirror pairs (c >= 4),
and attested if the core is itself a word of the list.

Baseline: words are cut in the middle of the core and the parts are re-paired at
random among words of equal length. The expected number of palindromic cores is
computed exactly. Intervals come from a bootstrap over word families (words sharing
the 4 letters at the core's outer edge).

Writes edge_splits.csv, edge_affixes.csv, edge_examples.csv, edge_summary.json.
"""
import argparse
import json
import multiprocessing as mp
import os
from collections import Counter, defaultdict

import numpy as np

from analyze import load, write_csv

MAX_L = 3
MIN_CORE = 3
SIDES = ("suffix", "prefix")


def splits(word):
    """All (side, l, core, affix) of a word; none if it is a palindrome."""
    if word == word[::-1]:
        return []
    found = []
    for l in range(1, MAX_L + 1):
        if len(word) - l < MIN_CORE:
            break
        for side, core, affix in (("suffix", word[:-l], word[-l:]),
                                  ("prefix", word[l:], word[:l])):
            if core == core[::-1]:
                found.append((side, l, core, affix))
    return found


def _keys(columns):
    """One 64-bit key per row of letters."""
    key = np.zeros(len(columns), dtype=np.uint64)
    for column in columns.T:
        key = key * np.uint64(1_000_003) + column
    return key


def expectation_parts(words, side, l):
    """Ids of the core's outer half and of its mirrored inner half, for the rows
    whose half occurs on both sides (others can never match)."""
    n = len(words[0])
    letters = np.array(words, dtype=f"U{n}").view(np.uint32).reshape(-1, n).astype(np.uint64)
    core = letters[:, :n - l] if side == "suffix" else letters[:, l:]
    h = (n - l) // 2
    left, right = _keys(core[:, :h]), _keys(core[:, ::-1][:, :h])
    shared = np.intersect1d(left, right)
    out = []
    for keys in (left, right):
        rows = np.flatnonzero(np.isin(keys, shared))
        out.append((rows, np.searchsorted(shared, keys[rows])))
    return out[0], out[1], len(shared)


def expected(parts, weight):
    (lrows, lids), (rrows, rids), size = parts
    if not size:
        return 0.0
    return float(np.bincount(lids, weight[lrows], size)
                 @ np.bincount(rids, weight[rrows], size) / weight.sum())


def _group(job):
    """One (length, side, l): observed and expected, plain and per bootstrap draw."""
    words, side, l, replicates, seed = job
    parts = expectation_parts(words, side, l)
    hits = np.array([(w[:-l] == w[:-l][::-1]) if side == "suffix" else (w[l:] == w[l:][::-1])
                     for w in words])
    outer = [w[:4] if side == "suffix" else w[-4:] for w in words]
    names, family = np.unique(outer, return_inverse=True)
    obs, exp = [float(hits.sum())], [expected(parts, np.ones(len(words)))]
    for i in range(replicates):
        weight = np.array(family_draw(names, i, seed), dtype=float)[family]
        if not weight.any():
            weight[:] = 1
        obs.append(float(weight @ hits))
        exp.append(expected(parts, weight))
    return (len(words[0]), side, l), np.array(obs), np.array(exp)


def family_draw(names, i, seed):
    """Poisson(1) weights that depend only on the family and the draw, so that a
    family gets the same weight in every word length."""
    raw = np.array(names, dtype="U4").view(np.uint32).reshape(len(names), 4).astype(np.uint64)
    key = _keys(raw) ^ np.uint64((seed * 1_000_003 + i) * 0x9E3779B97F4A7C15 % 2**64)
    for shift, factor in ((30, 0xBF58476D1CE4E5B9), (27, 0x94D049BB133111EB)):  # splitmix64
        key = (key ^ (key >> np.uint64(shift))) * np.uint64(factor)
    uniform = (key ^ (key >> np.uint64(31))) / 2.0**64
    return np.searchsorted(np.cumsum([np.exp(-1) / f for f in (1, 1, 2, 6, 24, 120, 720)]), uniform)


def ratio(groups, select):
    chosen = [(o, e) for key, o, e in groups if select(*key)]
    obs, exp = sum(o for o, _ in chosen), sum(e for _, e in chosen)
    if not chosen or exp[0] == 0:
        return {"observed": 0, "expected": 0, "ratio": None, "ci95": None}
    low, high = np.percentile(obs[1:] / np.maximum(exp[1:], 1e-9), [2.5, 97.5])
    return {"observed": int(obs[0]), "expected": round(float(exp[0]), 1),
            "ratio": round(float(obs[0] / exp[0]), 3), "ci95": [round(low, 3), round(high, 3)]}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("words", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-count", type=int, default=5)
    ap.add_argument("--replicates", type=int, default=200)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--examples", type=int, default=25)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    everything, _ = load(args.words, args.min_count, MIN_CORE)
    counts = dict(everything)
    words = [w for w, _ in everything if len(w) > MIN_CORE and w != w[::-1]]

    table, affixes, examples = defaultdict(Counter), Counter(), defaultdict(list)
    n_words = Counter()
    for word in words:
        found = splits(word)
        if not found:
            continue
        n_words["any"] += 1
        n_words["tokens_any"] += counts[word]
        n_words["core_5_plus"] += any(len(c) >= 5 for _, _, c, _ in found)
        n_words["core_5_plus_attested"] += any(len(c) >= 5 and c in counts for _, _, c, _ in found)
        n_words["any_attested"] += any(c in counts for _, _, c, _ in found)
        n_words["strong"] += any(len(c) >= 4 for _, _, c, _ in found)
        n_words["strong_attested"] += any(len(c) >= 4 and c in counts for _, _, c, _ in found)
        n_words["several_splits"] += len(found) > 1
        for side, l, core, affix in found:
            row = table[side, l, len(core)]
            attested = core in counts
            row["types"] += 1
            row["tokens"] += counts[word]
            row["attested"] += attested
            if len(core) >= 4:
                affixes[side, l, affix, attested] += 1
            for kind in ("all", "attested") if attested else ("all",):
                if len(examples[side, l, len(core), kind]) < args.examples:
                    examples[side, l, len(core), kind].append((word, core, counts[word]))

    by_length = defaultdict(list)
    for word in words:
        by_length[len(word)].append(word)
    jobs = [(group, side, l, args.replicates, args.seed) for n, group in by_length.items()
            for side in SIDES for l in range(1, MAX_L + 1) if n - l >= MIN_CORE]
    with mp.Pool() as pool:
        groups = pool.map(_group, sorted(jobs, key=lambda j: -len(j[0])), chunksize=1)

    exact = {(side, l, n - l): e[0] for (n, side, l), _, e in groups}
    write_csv(os.path.join(args.out, "edge_splits.csv"),
              ["side", "l", "core_length", "types", "tokens", "types_core_attested", "types_expected"],
              [(*key, table[key]["types"], table[key]["tokens"], table[key]["attested"], round(e, 2))
               for key, e in sorted(exact.items()) if table[key]["types"] or e >= 0.01])
    pooled = Counter()
    for (side, l, affix, _), c in affixes.items():
        pooled[side, l, affix] += c
    write_csv(os.path.join(args.out, "edge_affixes.csv"),
              ["side", "l", "affix", "types_strong", "types_strong_core_attested"],
              [(*key, c, affixes[(*key, True)])
               for key, c in sorted(pooled.items(), key=lambda x: (x[0][:2], -x[1], x[0]))])
    write_csv(os.path.join(args.out, "edge_examples.csv"),
              ["side", "l", "core_length", "kind", "rank", "word", "core", "count"],
              [(*key, r, *row) for key, rows in sorted(examples.items())
               for r, row in enumerate(rows, 1)])

    strong = {f"{side}_l{l}": ratio(groups, lambda n, s, m: (s, m) == (side, l) and n - m >= 4)
              for side in SIDES for l in range(1, MAX_L + 1)}
    summary = {
        "settings": {k: v for k, v in vars(args).items() if k not in ("words", "out")},
        "types": len(words), "words_with_split": dict(n_words),
        "splits_all": ratio(groups, lambda n, s, l: True),
        "splits_strong": ratio(groups, lambda n, s, l: n - l >= 4),
        "splits_core_5_plus": ratio(groups, lambda n, s, l: n - l >= 5),
        "splits_strong_by_side_and_l": strong,
        "splits_by_core_length": {c: ratio(groups, lambda n, s, l: n - l == c) for c in range(3, 13)},
    }
    with open(os.path.join(args.out, "edge_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

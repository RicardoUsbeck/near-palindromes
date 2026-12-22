"""Null models for both cases: are there more hits than chance produces?

mittenfall(words)  strong near-palindromes (Definition 4)
randfall(words)    strong fast-symmetric palindromes (Definition 5), suffix and prefix

All models cut words of equal length and re-pair the parts at random. The expected
number of hits is computed exactly, without simulation.
  halves     parts are re-paired freely
  halves_cv  re-pairing only among words with the same vowel/consonant pattern at the
             compared positions, so the alternation of vowels and consonants is kept
  centre     Randfall only: words whose innermost core pair matches; the letters further
             out are re-paired
  centre_cv  centre and halves_cv combined
95 % intervals come from a bootstrap over word families: words sharing the four letters
at the outer edge of the palindromic part.
"""
import unicodedata
from collections import defaultdict

import numpy as np

REPLICATES = 300
VOWELS = set("aeiouyæøœəı")
MIN_LEN_MITTENFALL = 6


def is_vowel(letter):
    return unicodedata.normalize("NFD", letter)[0] in VOWELS


def arm_threshold(n):
    """Shortest arm of a strong near-palindrome: a >= 2 and a >= n / 4."""
    return max(2, -(-n // 4))


def _hash(columns, multipliers):
    with np.errstate(over="ignore"):
        return (columns * multipliers[:columns.shape[1]]).sum(axis=1, dtype=np.uint64)


class Pairing:
    """Expected matches between left parts and mirrored right parts of the words in `rows`."""

    def __init__(self, left, right, rows, family, multipliers, keep_cv, without=()):
        starts = np.array([ord(c) for c in "".join(without)], dtype=np.uint64).reshape(-1, 2)
        dropped = (left[rows][:, None, :2] == starts).all(axis=2).any(axis=1) if without else None
        left, right = left[rows], right[rows]
        self.keep_cv = keep_cv
        if keep_cv:
            letters = np.unique(np.concatenate([np.unique(left), np.unique(right)]))
            vowel = np.array([is_vowel(chr(c)) for c in letters], dtype=bool)
            bits = 1 << np.arange(left.shape[1])
            left_cv = vowel[np.searchsorted(letters, left)] @ bits
            right_cv = vowel[np.searchsorted(letters, right)] @ bits
            same = left_cv == right_cv  # other words can never match
            left, right, rows, stratum = left[same], right[same], rows[same], left_cv[same]
            dropped = dropped[same] if without else None
            _, stratum = np.unique(stratum, return_inverse=True)
        else:
            stratum = np.zeros(len(rows), dtype=int)
        self.rows, family = rows, family[rows]
        l, r = _hash(left, multipliers), _hash(right, multipliers)
        common = np.intersect1d(l, r)
        in_l, in_r = np.isin(l, common), np.isin(r, common)
        matched = l == r
        if without:
            in_l, matched = in_l & ~dropped, matched & ~dropped
        self.size, self.strata = len(common), int(stratum.max()) + 1 if len(rows) else 0
        self.members = np.bincount(stratum, minlength=self.strata)
        self.testable = self.members[stratum] > 1
        self.l_code, self.l_family = np.searchsorted(common, l[in_l]), family[in_l]
        self.r_code, self.r_family = np.searchsorted(common, r[in_r]), family[in_r]
        self.code_stratum = np.zeros(self.size, dtype=int)
        self.code_stratum[self.l_code] = stratum[in_l]
        self.self_stratum, self.self_family = stratum[matched], family[matched]
        key, count = np.unique(stratum * (int(family.max(initial=0)) + 1) + family, return_counts=True)
        base = int(family.max(initial=0)) + 1
        self.total_stratum, self.total_family, self.total_count = key // base, key % base, count

    def expected(self, weight):
        if not self.size:
            return 0.0
        total = np.bincount(self.total_stratum, weight[self.total_family] * self.total_count, self.strata)
        pairs = (np.bincount(self.l_code, weight[self.l_family], self.size)
                 * np.bincount(self.r_code, weight[self.r_family], self.size))
        matches = np.bincount(self.code_stratum, pairs, self.strata)
        if self.keep_cv:  # small strata: a word must not be paired with itself
            matches -= np.bincount(self.self_stratum, weight[self.self_family] ** 2, self.strata)
            total = total * (1 - 1 / self.members)
        ok = total > 0
        return float((matches[ok] / total[ok]).sum())


class Cell:
    """Hits of one word length under one model."""

    def __init__(self, hits, family, plus, minus=None):
        self.plus, self.minus = plus, minus
        testable = np.zeros(len(family), dtype=bool)
        testable[plus.rows[plus.testable]] = True
        self.family = family[hits & testable]

    def counts(self, weight):
        expected = self.plus.expected(weight) - (self.minus.expected(weight) if self.minus else 0)
        return np.array([weight[self.family].sum(), expected])


def summarize(cells, n_families, seed):
    """Observed, expected, ratio and 95 % interval of the ratio, summed over cells."""
    rng = np.random.default_rng(seed)
    observed, expected = sum(c.counts(np.ones(n_families)) for c in cells)
    ratios = []
    for _ in range(REPLICATES):
        weight = np.bincount(rng.integers(n_families, size=n_families), minlength=n_families).astype(float)
        o, e = sum(c.counts(weight) for c in cells)
        ratios.append(o / e if e > 0 else np.nan)
    low, high = np.nanpercentile(ratios, [2.5, 97.5])
    return {"observed": int(observed), "expected": round(expected, 1),
            "ratio": round(observed / expected, 3), "low": round(low, 3), "high": round(high, 3)}


def _by_length(words, least):
    groups = defaultdict(list)
    for w in words:
        if len(w) >= least:
            groups[len(w)].append(w)
    for n, ws in sorted(groups.items()):
        if len(ws) > 1:
            yield n, ws, np.array(ws).view(np.uint32).reshape(len(ws), n).astype(np.uint64)


def _multipliers(rng):
    return rng.integers(1, 2**63, size=64, dtype=np.uint64) * 2 + 1


def mittenfall(words, models=("halves", "halves_cv"), share=4, prefix_len=4, without=(), seed=1):
    """Strong near-palindromes, arm >= max(2, n / share), whose first two letters are not in `without`."""
    rng = np.random.default_rng(seed)
    cells, families = {m: [] for m in models}, {}
    for n, ws, x in _by_length(words, MIN_LEN_MITTENFALL):
        m, t = n // 2, max(2, -(-n // share))
        family = np.array([families.setdefault(w[:prefix_len], len(families)) for w in ws])
        mirrored, rows, mult = x[:, ::-1], np.arange(len(ws)), _multipliers(rng)
        same = x[:, :m] == mirrored[:, :m]
        hits = same[:, :t].all(axis=1) & ~same.all(axis=1)
        hits &= np.array([w[:2] not in without for w in ws])
        for model in models:
            cv = model.endswith("_cv")
            pairings = [Pairing(x[:, :j], mirrored[:, :j], rows, family, mult, cv, without) for j in (t, m)]
            cells[model].append(Cell(hits, family, *pairings))
    return {("both", model): summarize(cs, len(families), seed) for model, cs in cells.items()}


def randfall(words, models=("halves", "centre", "centre_cv"), seed=1):
    """Strong splits (core >= 4 letters) with 1 to 3 letters added at the end or start."""
    rng = np.random.default_rng(seed)
    cells = {(side, m): [] for side in ("suffix", "prefix") for m in models}
    families = {"suffix": {}, "prefix": {}}
    for n, ws, x in _by_length(words, 5):
        palindrome = (x == x[:, ::-1]).all(axis=1)
        for side, ids in families.items():
            family = np.array([ids.setdefault(w[:4] if side == "suffix" else w[-4:], len(ids)) for w in ws])
            for l in (1, 2, 3):
                c, h = n - l, (n - l) // 2
                if c < 4:
                    continue
                core = x[:, :c] if side == "suffix" else x[:, l:]
                mirrored, mult = core[:, ::-1], _multipliers(rng)
                hits = (core[:, :h] == mirrored[:, :h]).all(axis=1) & ~palindrome
                for model in models:
                    if model.startswith("centre"):
                        rows, j = np.flatnonzero(core[:, h - 1] == mirrored[:, h - 1]), h - 1
                    else:
                        rows, j = np.arange(len(ws)), h
                    pairing = Pairing(core[:, :j], mirrored[:, :j], rows, family, mult, model.endswith("_cv"))
                    cells[side, model].append(Cell(hits, family, pairing))
    return {key: summarize(cs, len(families[key[0]]), seed) for key, cs in cells.items()}

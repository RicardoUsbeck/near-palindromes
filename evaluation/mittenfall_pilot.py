"""Pilot: arm lengths in a word list compared with randomly re-paired word halves.

Usage: python mittenfall_pilot.py de [max_words]      (needs numpy; other languages than
de also need wordfreq, German is read from wordlists/wordfreq-de.tsv.gz)
"""
import sys
from collections import Counter

import numpy as np

from wordlists import WORDFREQ_DE, load

LENGTHS = range(6, 17)
REPLICATES = 500


def arm(w):
    m = len(w) // 2
    return next((i for i in range(m) if w[i] != w[-1 - i]), m)


def threshold(n):
    """Shortest arm of a strong near-palindrome: a >= 2 and a >= n/4."""
    return max(2, -(-n // 4))


def codes(words, t):
    """Give equal integers to a prefix and a reversed suffix that match."""
    ids = {}
    prefix = np.array([ids.setdefault(w[:t], len(ids)) for w in words])
    suffix = np.array([ids.setdefault(w[-t:][::-1], len(ids)) for w in words])
    return prefix, suffix, len(ids)


def expected(coded, weight):
    """Expected number of words with arm >= t if halves are paired at random."""
    prefix, suffix, size = coded
    p = np.bincount(prefix, weight, size)
    s = np.bincount(suffix, weight, size)
    return p @ s / weight.sum()


def main(lang, limit):
    if lang == "de":
        ranked = list(load(WORDFREQ_DE, 0))[:limit]
    else:
        from wordfreq import top_n_list
        ranked = top_n_list(lang, limit, wordlist="large")
    words = [w for w in ranked
             if w.isalpha() and w == w.lower() and len(w) in LENGTHS]
    families = {}
    groups = []
    print(f"{lang}: {len(words)} words of length {LENGTHS[0]} to {LENGTHS[-1]}")
    print("n words t | palindromes obs exp | strong obs exp | "
          "near one-pair-arm | weak | innermost pair obs indep")
    share_one = Counter()
    for n in LENGTHS:
        ws = [w for w in words if len(w) == n]
        if not ws:
            continue
        m, t = n // 2, threshold(n)
        a = np.array([arm(w) for w in ws])
        k = np.array([sum(w[i] != w[-1 - i] for i in range(m)) for w in ws])
        pal, strong = a == m, (a >= t) & (a < m)
        near = (a >= 1) & (k >= 1) & (a + k == m)
        weak = (a >= 1) & (k >= 1)
        arm_codes, pal_codes = codes(ws, t), codes(ws, m)
        one = np.ones(len(ws))
        e_pal = expected(pal_codes, one)
        e_strong = expected(arm_codes, one) - e_pal
        left = Counter(w[m - 1] for w in ws)
        right = Counter(w[-m] for w in ws)
        indep = sum(left[x] * right[x] for x in left) / len(ws) ** 2
        inner = np.mean([w[m - 1] == w[-m] for w in ws])
        print(n, len(ws), t, "|", pal.sum(), f"{e_pal:.1f} |", strong.sum(),
              f"{e_strong:.1f} |", near.sum(), (near & (a == 1)).sum(), "|",
              weak.sum(), f"| {inner:.3f} {indep:.3f}")
        share_one["near"] += near.sum()
        share_one["near1"] += (near & (a == 1)).sum()
        share_one["weak"] += weak.sum()
        fam = np.array([families.setdefault(w[:4], len(families)) for w in ws])
        groups.append((pal, strong, arm_codes, pal_codes, fam))

    def ratios(family_weight):
        o_pal = o_strong = e_pal = e_strong = 0.0
        for pal, strong, arm_codes, pal_codes, fam in groups:
            w = family_weight[fam]
            e = expected(pal_codes, w)
            e_pal += e
            e_strong += expected(arm_codes, w) - e
            o_pal += w @ pal
            o_strong += w @ strong
        return o_pal, e_pal, o_pal / e_pal, o_strong, e_strong, o_strong / e_strong

    print("near-palindromes, arm of one pair, weak:", dict(share_one))
    total = ratios(np.ones(len(families)))
    rng = np.random.default_rng(1)
    size = len(families)
    boot = np.array([ratios(np.bincount(rng.integers(size, size=size),
                                        minlength=size).astype(float))
                     for _ in range(REPLICATES)])
    for name, i in (("palindromes", 0), ("strong near-palindromes", 3)):
        lo, hi = np.percentile(boot[:, i + 2], [2.5, 97.5])
        print(f"{name}: obs {total[i]:.0f} exp {total[i+1]:.1f} "
              f"ratio {total[i+2]:.2f} [{lo:.2f}, {hi:.2f}]")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 10**7)

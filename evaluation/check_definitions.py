"""Check the statements of the paper by brute force on short words."""
from collections import Counter
from functools import lru_cache
from itertools import product
from math import comb


def profile(w):
    """Return (n, m, k, a, r) as in Definitions 1 and 2."""
    n, m = len(w), len(w) // 2
    mismatches = [i for i in range(m) if w[i] != w[n - 1 - i]]
    a = mismatches[0] if mismatches else m
    return n, m, len(mismatches), a, m - a


def distance(w, substitutions):
    """Fewest edits (or deletions only) that turn w into a palindrome."""
    @lru_cache(None)
    def f(i, j):
        if i >= j:
            return 0
        if w[i] == w[j]:
            return f(i + 1, j - 1)
        best = min(f(i + 1, j), f(i, j - 1))
        if substitutions:
            best = min(best, f(i + 1, j - 1))
        return 1 + best
    return f(0, len(w) - 1)


def check(alphabet="abc", max_n=9):
    s = len(alphabet)
    for n in range(1, max_n + 1):
        by_k, by_r, dense = Counter(), Counter(), Counter()
        for w in product(alphabet, repeat=n):
            _, m, k, a, r = profile(w)
            lev, dele = distance(w, True), distance(w, False)
            assert sum(x != y for x, y in zip(w, w[::-1])) == 2 * k
            assert k <= r and (k == 0) == (r == 0) == (w == w[::-1])
            assert lev <= k and lev <= dele <= 2 * lev
            by_k[k] += 1
            by_r[r] += 1
            dense[k] += k == r
        half = (n + 1) // 2
        for k in range(m + 1):
            assert by_k[k] == comb(m, k) * (s - 1) ** k * s ** half
            assert dense[k] == (s - 1) ** k * s ** half
            assert sum(by_r[j] for j in range(k + 1)) == s ** (half + k)


EXAMPLES = {  # word: (n, m, k, a, r)
    "rentner": (7, 3, 0, 3, 0), "revolver": (8, 4, 1, 3, 1),
    "rentier": (7, 3, 1, 2, 1), "reiter": (6, 3, 1, 2, 1),
    "nation": (6, 3, 2, 1, 2), "kuckuck": (7, 3, 2, 1, 2),
    "catabatic": (9, 4, 1, 1, 3), "leben": (5, 2, 1, 0, 2),
}

STRONG = {"eigenregie": 4, "revolver": 3, "niederrhein": 3, "gehweg": 2,
          "rentier": 2, "nation": None, "catabatic": None}  # word: arm


def is_strong(w):
    """Definition 4."""
    n, _, k, a, _ = profile(w)
    return k >= 1 and a >= 2 and 4 * a >= n


def edge_orders(w):
    """Definition 5: all (side, l) with a palindromic core of 3 or more letters."""
    if w == w[::-1]:
        return set()
    cores = [("suffix", l, w[:-l]) for l in (1, 2, 3)] + [("prefix", l, w[l:]) for l in (1, 2, 3)]
    return {(side, l) for side, l, p in cores if len(p) >= 3 and p == p[::-1]}


def check_edge(alphabet="abc", max_n=8):
    """Theorem 5."""
    s = len(alphabet)
    swap = {"suffix": "prefix", "prefix": "suffix"}
    for n in range(4, max_n + 1):
        counts = Counter()
        for t in product(alphabet, repeat=n):
            w = "".join(t)
            orders = edge_orders(w)
            assert orders == {(swap[a], l) for a, l in edge_orders(w[::-1])}
            assert all(distance(w, True) <= distance(w, False) <= l for _, l in orders)
            for l in range(1, n):
                counts[l] += w[:n - l] == w[:n - l][::-1]
        for l in range(1, n):
            assert counts[l] == s ** ((n - l + 1) // 2 + l)


if __name__ == "__main__":
    check()
    check_edge()
    assert edge_orders("lagerregale") == {("suffix", 1)}
    assert edge_orders("bretter") == {("prefix", 1)}
    assert not edge_orders("revolver") and not edge_orders("lagerregal")
    assert profile("lagerregale")[2:4] == (5, 0)
    assert distance("lagerregale", False) == 1
    assert "revolver"[::-1] == "revlover" and distance("rentier", False) == 2
    assert profile("reitier")[2] == 0
    for word, arm in STRONG.items():
        assert is_strong(word) == (arm is not None), word
        assert arm is None or profile(word)[3] == arm, word
        _, m, k, a, _ = profile(word)
        assert (a + k == m) == (word != "catabatic"), word
    for word, expected in EXAMPLES.items():
        assert profile(word) == expected, word
    print("Alle Aussagen und Beispiele geprüft.")

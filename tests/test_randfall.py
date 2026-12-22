import itertools
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "corpus"))

from definitions import splits  # noqa: E402
from randfall import expectation_parts, expected, family_draw  # noqa: E402


@pytest.mark.parametrize("word, found", [
    ("lagerregale", [("suffix", 1, "lagerregal", "e")]),
    ("bebung", [("suffix", 3, "beb", "ung")]),
    ("verrentner", [("prefix", 3, "rentner", "ver")]),
    ("vermummen", []),                    # "mummen" is no palindrome
    ("rentner", []),                      # already a palindrome
    ("annas", [("suffix", 1, "anna", "s")]),
    ("abab", [("suffix", 1, "aba", "b"), ("prefix", 1, "bab", "a")]),
    ("ababc", [("suffix", 2, "aba", "bc")]),
])
def test_splits(word, found):
    assert splits(word) == found


@pytest.mark.parametrize("side, l", list(itertools.product(("suffix", "prefix"), (1, 2))))
def test_expected_is_the_mean_over_all_pairs(side, l):
    rng = np.random.default_rng(0)
    words = ["".join(rng.choice(list("abc"), 6)) for _ in range(40)]
    c = 6 - l
    start = 0 if side == "suffix" else l
    cut = start + (c + 1) // 2  # the middle letter goes with the first part
    hits = 0
    for a, b in itertools.product(words, words):
        core = (a[:cut] + b[cut:])[start:start + c]
        hits += core == core[::-1]
    assert expected(expectation_parts(words, side, l), np.ones(40)) == pytest.approx(hits / 40)


def test_family_draw_is_poisson_and_stable():
    names = np.unique(["".join(p) for p in itertools.product("abcdefghij", repeat=4)])
    draw = family_draw(names, 3, 1)
    assert abs(draw.mean() - 1) < 0.05 and abs(draw.var() - 1) < 0.08
    assert (family_draw(names[100:200], 3, 1) == draw[100:200]).all()

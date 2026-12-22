import itertools
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "evaluation"))

from nullmodels import Pairing, is_vowel, mittenfall, randfall  # noqa: E402


@pytest.mark.parametrize("keep_cv, without", [(False, ()), (True, ()), (False, ("ab",)), (True, ("ab",))])
def test_expected_is_the_mean_over_all_pairs(keep_cv, without):
    rng = np.random.default_rng(0)
    words = ["".join(rng.choice(list("abe"), 6)) for _ in range(60)]
    x = np.array(words).view(np.uint32).reshape(-1, 6).astype(np.uint64)
    mult = rng.integers(1, 2**63, size=9, dtype=np.uint64) * 2 + 1
    j, n = 2, len(words)
    pairing = Pairing(x[:, :j], x[:, ::-1][:, :j], np.arange(n), np.arange(n), mult, keep_cv, without)

    def pattern(w):
        return tuple(map(is_vowel, w[:j] + w[-j:]))

    total = 0
    for i, a in enumerate(words):
        partners = [b for k, b in enumerate(words)
                    if not keep_cv or (k != i and pattern(a) == pattern(b))]
        if partners and a[:2] not in without:
            total += sum(a[:j] == b[::-1][:j] for b in partners) / len(partners)
    assert pairing.expected(np.ones(n)) == pytest.approx(total)


def test_vowels():
    assert all(map(is_vowel, "aäéyø")) and not any(map(is_vowel, "bßñ"))


def test_observed_counts():
    words = ["revolver", "register", "museum", "nation", "rentner", "abcdefgh"]
    assert mittenfall(words, ("halves",))["both", "halves"]["observed"] == 3
    results = randfall(["lagerregale", "marktplatze", "bretter", "klammer", "revolver"], ("halves",))
    assert results["suffix", "halves"]["observed"] == 1
    assert results["prefix", "halves"]["observed"] == 1

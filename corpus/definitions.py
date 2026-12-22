"""Definitions of the two cases.

Mittenfall (nahe Palindrome): the edges mirror each other, the middle does not.
Randfall (fast-symmetrische Palindrome): an exact palindrome plus 1 to 3 letters at one edge.

Mittenfall. For w = w_1..w_n there are m = n // 2 mirror pairs (w_i, w_{n+1-i}).
  k    number of pairs whose letters differ (0 = palindrome)
  arm  number of matching pairs from the outside up to the first mismatch
The core radius r = m - arm is the number of pairs inside the arm; k <= r always.
  near-palindrome         k >= 1, arm >= 1, k == r: every core pair differs
  weak near-palindrome    k >= 1, arm >= 1: some core pairs may still match
  strong near-palindrome  k >= 1, arm >= 2 and arm >= n / 4 (the core may be mixed)

Randfall. w is no palindrome and splits as
  suffix  w = P + S      prefix  w = S + P      with |S| = l <= 3 and P a palindrome
whose length c = n - l is at least 3. A split is strong if c >= 4.

Words with errors at other places (k-palindromes in general) are not studied here.
"""

MAX_L = 3     # Randfall: most letters added at the edge
MIN_CORE = 3  # Randfall: shortest palindromic core


# Mittenfall

def profile(word):
    """Return (n, k, arm). For a palindrome, arm == n // 2."""
    n = len(word)
    m = n // 2
    k = 0
    arm = m
    for i in range(m):
        if word[i] != word[n - 1 - i]:
            if k == 0:
                arm = i
            k += 1
    return n, k, arm


def is_near_palindrome(n, k, arm):
    """All k >= 1 mismatches are the k innermost pairs, inside a matching arm."""
    return k >= 1 and arm >= 1 and arm + k == n // 2


def is_weak_near_palindrome(n, k, arm):
    """All mismatches lie in a core of radius n // 2 - arm, inside a matching arm."""
    return k >= 1 and arm >= 1


def is_strong_near_palindrome(n, k, arm):
    """At least one mismatch, and a matching arm of at least 2 pairs and n / 4 letters."""
    return k >= 1 and arm >= 2 and 4 * arm >= n


# Randfall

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

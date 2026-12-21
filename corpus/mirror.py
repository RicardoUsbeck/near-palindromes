"""Definitions: mirror-pair mismatches of a word.

For w = w_1..w_n there are m = n // 2 mirror pairs (w_i, w_{n+1-i}).
  k    number of pairs whose letters differ (0 = palindrome)
  arm  number of matching pairs from the outside up to the first mismatch

The core radius r = m - arm is the number of pairs inside the arm; k <= r always.
  k-palindrome          at most k differing pairs, anywhere (tables here count exactly k)
  near-palindrome       k >= 1, arm >= 1, k == r: every core pair differs
  weak near-palindrome  k >= 1, arm >= 1: some core pairs may still match
  strong near-palindrome  k >= 1, arm >= 2 and arm >= n / 4 (the core may be mixed)
Every word with k >= 1 and arm >= 1 is a weak near-palindrome for some r, so r is only
meaningful next to n (or as the arm share arm / m).
"""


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

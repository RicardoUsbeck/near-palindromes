"""Mittenfall: palindromes and near-palindromes (nahe Palindrome) in a word-frequency list.

    python corpus/mittenfall.py words.tsv.gz [more parts] --out results/de

Writes
  mittenfall_profiles.csv  n, k, arm, types, tokens, types_shuffled   (everything derives from this)
  mittenfall_by_length.csv per length n and k: any position, near-palindromes, share, shuffled baseline
  mittenfall_by_radius.csv per length n and core radius r = n // 2 - arm: weak near-palindromes (k <= r)
  mittenfall_examples.csv  most frequent words per (n, k) for palindromes and near-palindromes
  mittenfall_summary.json

Baseline: every type's letters are shuffled `--shuffles` times (fixed seed), which
keeps length and letters but destroys order. `types_repaired`, the stricter baseline,
keeps real word beginnings and endings but swaps the endings among words of equal
length, as often as `--shuffles` says. `types_any_iid` is the textbook model
instead: letters drawn independently with the types' letter frequencies, so that
k ~ Binomial(n // 2, 1 - q) with q = sum of squared letter frequencies.
"""
import argparse
import csv
import gzip
import json
import math
import multiprocessing as mp
import os
import random
from collections import Counter, defaultdict

from definitions import (is_near_palindrome, is_strong_near_palindrome,
                    is_weak_near_palindrome, profile)


def load(paths, min_count, min_len):
    """Sum the word lists; return kept words by falling frequency, and what was left out."""
    total, total_caps = Counter(), Counter()
    for path in paths:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                word, count, caps = line.rstrip("\n").split("\t")
                total[word] += int(count)
                if caps != "0":
                    total_caps[word] += int(caps)
    kept, out = [], Counter()
    for word, count in total.items():
        if len(word) < min_len:
            out["too_short"] += 1
        elif count < min_count:
            out["too_rare"] += 1
        elif 2 * total_caps[word] > count:
            out["acronym_or_roman_numeral"] += 1
        elif len(set(word)) == 1:
            out["single_repeated_letter"] += 1
        else:
            kept.append((word, count))
    kept.sort(key=lambda x: (-x[1], x[0]))
    return kept, out


def _shuffle_chunk(job):
    words, shuffles, seed = job
    rng = random.Random(seed)
    counts = Counter()
    for word in words:
        letters = list(word)
        for _ in range(shuffles):
            rng.shuffle(letters)
            counts[profile(letters)] += 1
    return counts


def shuffled_profiles(words, shuffles, seed, chunk=50_000):
    """Reproducible for a given seed, whatever the number of processes."""
    jobs = [([w for w, _ in words[i:i + chunk]], shuffles, f"{seed}-{i}")
            for i in range(0, len(words), chunk)]
    counts = Counter()
    with mp.Pool() as pool:
        for part in pool.imap_unordered(_shuffle_chunk, jobs):
            counts.update(part)
    return counts


def _repair_chunk(job):
    words, seed = job
    m = len(words[0]) // 2
    ends = [w[-m:] for w in words]
    random.Random(seed).shuffle(ends)
    return Counter(profile(w[:len(w) - m] + e) for w, e in zip(words, ends))


def repaired_profiles(words, repeats, seed):
    """Swap the ends of words among all words of the same length."""
    by_length = defaultdict(list)
    for word, _ in words:
        by_length[len(word)].append(word)
    jobs = [(group, f"{seed}-{n}-{i}") for n, group in by_length.items() for i in range(repeats)]
    counts = Counter()
    with mp.Pool() as pool:
        for part in pool.imap_unordered(_repair_chunk, jobs):
            counts.update(part)
    return counts


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("words", nargs="+", help="output of count_words.py, one or more parts")
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-count", type=int, default=5)
    ap.add_argument("--min-len", type=int, default=4)
    ap.add_argument("--shuffles", type=int, default=10)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--examples", type=int, default=25)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    words, excluded = load(args.words, args.min_count, args.min_len)
    types, toks = Counter(), Counter()
    examples, strong = defaultdict(list), defaultdict(list)
    for word, count in words:
        p = profile(word)
        types[p] += 1
        toks[p] += count
        n, k, _ = p
        if (k == 0 or is_near_palindrome(*p)) and len(examples[n, k]) < args.examples:
            examples[n, k].append((word, count))
        if is_strong_near_palindrome(*p) and len(strong[n]) < args.examples:
            strong[n].append((word, count))
    base = shuffled_profiles(words, args.shuffles, args.seed)
    paired = repaired_profiles(words, args.shuffles, args.seed)

    write_csv(
        os.path.join(args.out, "mittenfall_profiles.csv"),
        ["n", "k", "arm", "types", "tokens", "types_shuffled", "types_repaired"],
        [(*p, types[p], toks[p], base[p] / args.shuffles, paired[p] / args.shuffles)
         for p in sorted(set(types) | set(base) | set(paired))],
    )

    n_types, n_tokens = Counter(), Counter()
    any_, near = defaultdict(Counter), defaultdict(Counter)
    for name, source, scale in (("types", types, 1), ("tokens", toks, 1),
                                ("shuffled", base, args.shuffles)):
        for (n, k, arm), c in source.items():
            any_[n, k][name] += c / scale
            if is_near_palindrome(n, k, arm):
                near[n, k][name] += c / scale
    for (n, _, _), c in types.items():
        n_types[n] += c
    for (n, _, _), c in toks.items():
        n_tokens[n] += c
    letters = Counter()
    for word, _ in words:
        letters.update(word)
    n_letters = sum(letters.values())
    q = sum((c / n_letters) ** 2 for c in letters.values()) if n_letters else 0

    def iid(n, k):
        m = n // 2
        return n_types[n] * math.comb(m, k) * (1 - q) ** k * q ** (m - k)

    radius = defaultdict(Counter)
    for name, source, scale in (("types", types, 1), ("tokens", toks, 1),
                                ("shuffled", base, args.shuffles)):
        for (n, k, arm), c in source.items():
            if is_weak_near_palindrome(n, k, arm):
                radius[n, n // 2 - arm][name] += c / scale
    write_csv(
        os.path.join(args.out, "mittenfall_by_radius.csv"),
        ["n", "r", "arm_share", "types_n", "types", "tokens", "types_shuffled", "share_types"],
        [(n, r, 1 - r / (n // 2), n_types[n], int(c["types"]), int(c["tokens"]), c["shuffled"],
          c["types"] / n_types[n]) for (n, r), c in sorted(radius.items())],
    )
    write_csv(
        os.path.join(args.out, "mittenfall_by_length.csv"),
        ["n", "k", "types_n", "tokens_n", "types_any", "tokens_any", "types_any_shuffled",
         "types_any_iid",
         "types_near", "tokens_near", "types_near_shuffled",
         "share_types_any", "share_types_near"],
        [(n, k, n_types[n], n_tokens[n], int(a["types"]), int(a["tokens"]), a["shuffled"], iid(n, k),
          int(near[n, k]["types"]), int(near[n, k]["tokens"]), near[n, k]["shuffled"],
          a["types"] / n_types[n], near[n, k]["types"] / n_types[n])
         for (n, k), a in sorted(any_.items())],
    )
    write_csv(
        os.path.join(args.out, "mittenfall_examples.csv"),
        ["n", "k", "kind", "rank", "word", "count"],
        [(n, k, "near_palindrome" if k else "palindrome", r, w, c)
         for (n, k), ws in sorted(examples.items()) for r, (w, c) in enumerate(ws, 1)]
        + [(n, profile(w)[1], "strong_near_palindrome", r, w, c)
           for n, ws in sorted(strong.items()) for r, (w, c) in enumerate(ws, 1)],
    )

    total_types, total_tokens = len(words), sum(c for _, c in words)

    def block(select):
        ty = sum(c for p, c in types.items() if select(p))
        tk = sum(c for p, c in toks.items() if select(p))
        sh = sum(c for p, c in base.items() if select(p)) / args.shuffles
        rp = sum(c for p, c in paired.items() if select(p)) / args.shuffles
        return {"types": ty, "tokens": tk, "types_shuffled": sh, "types_repaired": rp,
                "share_types": ty / total_types if total_types else None,
                "share_tokens": tk / total_tokens if total_tokens else None,
                "ratio_to_shuffled": ty / sh if sh else None,
                "ratio_to_repaired": ty / rp if rp else None}

    summary = {
        "settings": {k: v for k, v in vars(args).items() if k not in ("words", "out")},
        "types": total_types, "tokens": total_tokens, "excluded_types": dict(excluded),
        "letter_match_probability_q": q,
        "palindromes": block(lambda p: p[1] == 0),
        "exactly_k_any_position": {k: block(lambda p: p[1] == k) for k in range(1, 5)},
        "near_palindromes_all": block(lambda p: is_near_palindrome(*p)),
        "weak_near_palindromes": block(lambda p: is_weak_near_palindrome(*p)),
        "strong_near_palindromes": block(lambda p: is_strong_near_palindrome(*p)),
        "near_palindromes_by_arm": {a: block(lambda p: p[2] == a and is_near_palindrome(*p))
                                    for a in range(1, 7)},
        "strong_near_palindromes_by_length": {
            n: block(lambda p: p[0] == n and is_strong_near_palindrome(*p)) for n in sorted(n_types)},
        "near_palindromes": {k: block(lambda p: p[1] == k and is_near_palindrome(*p)) for k in range(1, 5)},
    }
    with open(os.path.join(args.out, "mittenfall_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

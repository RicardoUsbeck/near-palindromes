"""Both cases in the German list, with other thresholds and word lists as robustness checks.

Usage: python german.py WIKIPEDIA.tsv.gz forms.tsv.gz lemmas.tsv.gz OUT.csv      (needs numpy)
forms and lemmas come from wiktionary_words.py.
"""
import csv
import multiprocessing as mp
import sys

from nullmodels import mittenfall, randfall
from wordlists import german, load, without_inflections


def evaluate(job):
    name, words, case, options = job
    results = {"mittenfall": mittenfall, "randfall": randfall}[case](words, **options)
    least = 6 if case == "mittenfall" else 5
    size = sum(len(w) >= least for w in words)
    return [[case, name, size, side, model, *r.values()] for (side, model), r in results.items()]


def main(wikipedia_path, forms_path, lemmas_path, out_path):
    wikipedia, forms = load(wikipedia_path), load(forms_path)
    words = german(wikipedia, forms)

    def frequent(minimum):
        return [w for w in words if wikipedia[w] >= minimum]

    lists = {"german": words, "german, 100 or more": frequent(100),
             "Wiktionary forms": list(forms), "Wiktionary lemmas": list(load(lemmas_path)),
             "Wikipedia unfiltered": list(wikipedia)}
    jobs = [(name, ws, case, {}) for name, ws in lists.items() for case in ("mittenfall", "randfall")]
    models = {"models": ("halves", "halves_cv")}
    jobs += [("german, arm n/5", words, "mittenfall", {"share": 5, **models}),
             ("german, arm n/3", words, "mittenfall", {"share": 3, **models}),
             ("german, families of 3 letters", words, "mittenfall", {"prefix_len": 3, **models}),
             ("german, no inflections", without_inflections(words), "mittenfall", models),
             ("german, no inflections", without_inflections(words), "randfall", {}),
             ("german, 20 or more", frequent(20), "mittenfall", models),
             ("german, 1000 or more", frequent(1000), "mittenfall", models)]
    with mp.Pool() as pool:
        rows = [row for part in pool.imap(evaluate, jobs, chunksize=1) for row in part]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["case", "list", "words", "side", "model", "observed", "expected", "ratio", "low", "high"])
        out.writerows(rows)


if __name__ == "__main__":
    main(*sys.argv[1:5])

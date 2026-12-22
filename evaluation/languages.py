"""Both cases in monolingual word lists of several languages.

Usage: python languages.py LANGUAGE [LANGUAGE ...]      (needs numpy and wordfreq)
Prints one CSV row per language, case, side and model. Languages: wordlists.LANGUAGES.
"""
import csv
import sys

from nullmodels import mittenfall, randfall
from wordlists import monolingual


def main(languages):
    out = csv.writer(sys.stdout)
    for language in languages:
        words = monolingual(language)
        models = ("halves", "halves_cv")
        for case, results in (("mittenfall", mittenfall(words, models)),
                              ("mittenfall without re, de", mittenfall(words, models, without=("re", "de"))),
                              ("randfall", randfall(words, ("halves", "centre_cv")))):
            for (side, model), r in results.items():
                out.writerow([language, len(words), case, side, model, *r.values()])


if __name__ == "__main__":
    main(sys.argv[1:])

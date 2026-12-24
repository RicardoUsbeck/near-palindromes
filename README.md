# near-palindromes

Code and results for a paper on words that narrowly miss being a palindrome. The paper and
the code use the same two cases:

| Case | Name in the paper | Example | Definition in `corpus/definitions.py` |
|:--|:--|:--|:--|
| **Mittenfall** | nahes Palindrom | *Revolver*: the middle does not match | `is_near_palindrome`, `is_weak_near_palindrome`, `is_strong_near_palindrome` |
| **Randfall** | fast-symmetrisches Palindrom | *Lagerregale*: a palindrome plus 1 to 3 letters at one edge | `splits` |

Words with errors at other places are not studied.

## Notebook

`near-palindromes.ipynb` contains the whole code in one place, from the definitions to all
tables, with explanations in German and saved outputs. `docs/index.html` is the same notebook
as a web page for GitHub Pages. It needs only Jupyter, installs the other packages itself, and
expects the Wikipedia word list in `data/` (or counts it from the dump, see its section 4.1).
Its numbers match `results/`, except that the word list has no words of 3 letters: whether a
core of 3 letters is itself a word is therefore left blank.

After a change, run the notebook and rebuild the page:

    jupyter nbconvert --to notebook --execute --inplace near-palindromes.ipynb
    jupyter nbconvert --to html --HTMLExporter.language_code=de --output-dir docs --output index \
        --HTMLExporter.mathjax_url="https://cdnjs.cloudflare.com/ajax/libs/mathjax/2.7.7/MathJax.js?config=TeX-AMS_CHTML-full,Safe" \
        near-palindromes.ipynb

## Files

| Path | Mittenfall | Randfall |
|:--|:--|:--|
| counting | `corpus/mittenfall.py` | `corpus/randfall.py` |
| counts for all Wikipedia words | `results/de/mittenfall_*` | `results/de/randfall_*` |
| null models | `mittenfall()` in `evaluation/nullmodels.py` | `randfall()` in `evaluation/nullmodels.py` |
| only for this case | `evaluation/mittenfall_pilot.py` | `evaluation/randfall_morphology.py` |
| tests | `tests/test_mittenfall.py` | `tests/test_randfall.py` |

For both cases: `evaluation/german.py` (German words), `evaluation/languages.py` (13 languages),
`evaluation/wordlists.py` (selection of words), `evaluation/wiktionary_words.py` (word lists from a
Wiktionary dump), `evaluation/check_definitions.py` (brute-force check of the theorems) and
`results/evaluation/`.

## Run

    corpus/fetch_dump.sh dewiki 20261201 data/dewiki
    python corpus/count_words.py data/dewiki-*.xml.bz2 --lang de --out data/de.tsv.gz
    python corpus/mittenfall.py data/de.tsv.gz --out results/de
    python corpus/randfall.py data/de.tsv.gz --out results/de

    python evaluation/wiktionary_words.py data/dewiktionary-*.xml.bz2 \
        data/forms.tsv.gz data/lemmas.tsv.gz data/bases.tsv.gz
    python evaluation/german.py WORDS.tsv.gz data/forms.tsv.gz data/lemmas.tsv.gz results/evaluation/german.csv
    python evaluation/randfall_morphology.py WORDS.tsv.gz data/bases.tsv.gz \
        results/evaluation/randfall_morphology_de.csv
    python evaluation/languages.py de en fr
    python evaluation/mittenfall_pilot.py de 1000000
    python evaluation/check_definitions.py
    python -m pytest

`WORDS.tsv.gz` is the counted list after the exclusions below (word, tab, count).
The counting scripts need only Python 3, `corpus/randfall.py` and `evaluation/` need numpy,
`languages.py` needs wordfreq 3.1.1, `randfall_morphology.py` needs HanTa 1.2.1, tests need pytest.

Assumptions: a word is an unbroken run of letters (hyphenated compounds are split), lowercased,
with ä, ö, ü and ß as letters of their own. Words with other letters or digits are dropped.
The analysis keeps words of at least 4 letters that occur at least 5 times, and leaves out
words written mostly in capitals (acronyms, Roman numerals). Inflected forms count separately.
Markup removal is heuristic; tables, templates and references are not counted.

## Word list

`wordlists/wordfreq-de.tsv.gz` is the large German list of
[wordfreq](https://github.com/rspeer/wordfreq) 3.1.1 by Robyn Speer (word, tab, frequency), in its
original order. wordfreq's data may be redistributed under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); see the wordfreq README for its
sources. The file was only converted to tab-separated text.

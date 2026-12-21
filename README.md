# near-palindromes

Corpus code for counting palindromes and near-palindromes among the words of Wikipedia.

    python corpus/count_words.py data/dewiki-*.xml.bz2 --lang de --out data/de.tsv.gz
    python corpus/analyze.py data/de.tsv.gz --out results/de
    python -m pytest

Definitions are in `corpus/mirror.py`. Python 3 standard library only; tests need pytest.

Assumptions: a word is an unbroken run of letters (hyphenated compounds are split), lowercased,
with ä, ö, ü and ß as letters of their own. Words with other letters or digits are dropped.
The analysis keeps words of at least 4 letters that occur at least 5 times, and leaves out
words written mostly in capitals (acronyms, Roman numerals). Inflected forms count separately.
Markup removal is heuristic; tables, templates and references are not counted.

`results/de` was made from the German Wikipedia dump of 2026-12-01 (`corpus/fetch_dump.sh dewiki
20261201 data/dewiki`), one word list per dump part, all passed to `analyze.py`.

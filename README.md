# near-palindromes

Code and results for a paper on words that narrowly miss being a palindrome. The paper and
the code use the same two cases:

| Case | Name in the paper | Example |
|:--|:--|:--|
| **Mittenfall** | nahes Palindrom | *Revolver*: the middle does not match |
| **Randfall** | fast-symmetrisches Palindrom | *Lagerregale*: a palindrome plus 1 to 3 letters at one edge |

Words with errors at other places are not studied.

## Notebook

`near-palindromes.ipynb` contains the whole code, from the definitions to all tables, with
explanations in German and saved outputs. It can be read as a web page at
<https://ricardousbeck.github.io/near-palindromes/>.

To run it, open it in Jupyter and run all cells. It installs the other packages itself, downloads
the Wiktionary dump and writes its tables to `ausgabe/`. The list of Wikipedia words is not in this
repository: put `dewiki-20261201-worttypen-ab5.tsv.gz` into `data/`, or set
`COUNT_WIKIPEDIA = True` to count the words again from the Wikipedia dump (several GB).

After a change, run the notebook and rebuild the web page:

    jupyter nbconvert --to notebook --execute --inplace near-palindromes.ipynb
    jupyter nbconvert --to html --HTMLExporter.language_code=de --output-dir docs --output index \
        --HTMLExporter.mathjax_url="https://cdnjs.cloudflare.com/ajax/libs/mathjax/2.7.7/MathJax.js?config=TeX-AMS_CHTML-full,Safe" \
        near-palindromes.ipynb

## Files

| Path | Content |
|:--|:--|
| `near-palindromes.ipynb` | all code, explanations and outputs |
| `docs/index.html` | the notebook as a web page |
| `results/de/mittenfall_*`, `results/de/randfall_*` | counts for all Wikipedia words |
| `results/evaluation/german.csv` | both cases in German words, against the null models |
| `results/evaluation/languages.csv` | both cases in 13 languages |
| `results/evaluation/randfall_morphology_de.csv` | word formation in the Randfall |
| `wordlists/wordfreq-de.tsv.gz` | German word list of the pilot |

The tables in `results/` come from the earlier scripts, which are in the git history. The notebook
gives the same numbers, with one exception: without words of 3 letters in the list, it leaves
blank whether a core of 3 letters is itself a word.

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

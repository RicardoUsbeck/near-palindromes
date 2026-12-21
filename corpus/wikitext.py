"""Heuristic conversion of MediaWiki markup to running text."""
import html
import re

_COMMENT = re.compile(r"<!--.*?-->", re.S)
_REF_EMPTY = re.compile(r"<ref\b[^>]*/>", re.I)
_BLOCK = re.compile(
    r"<(ref|math|chem|ce|score|syntaxhighlight|source|gallery|timeline|code|pre|"
    r"nowiki|graph|mapframe|imagemap|hiero)\b[^>]*>.*?</\1\s*>",
    re.S | re.I,
)
_TEMPLATE = re.compile(r"\{\{[^{}]*\}\}")
_BRACES = re.compile(r"\{\{\{[^{}]*\}\}\}")
_TABLE = re.compile(r"\{\|(?:(?!\{\||\|\}).)*\|\}", re.S)
_LINK = re.compile(r"\[\[([^\[\]]*)\]\]")
_EXTLINK = re.compile(r"\[(?:https?:|ftp:|mailto:|//)[^\s\]]*\s*([^\]]*)\]", re.I)
_URL = re.compile(r"(?:https?://|ftp://|www\.)\S+", re.I)
_TAG = re.compile(r"</?[a-zA-Z][^>]*>")
_MAGIC = re.compile(r"__[A-ZÄÖÜ]+__")
_QUOTES = re.compile(r"'{2,}")


def _link(match):
    body = match.group(1)
    target, sep, label = body.partition("|")
    # [[Datei:..]], [[Kategorie:..]], [[en:..]]: not running text.
    if re.match(r"\s*[^\s:|]+:\S", target) and not target.startswith(":"):
        return " "
    return label.rpartition("|")[2] if sep else target.lstrip(":")


def _repeat(pattern, repl, text, limit=25):
    for _ in range(limit):
        text, count = pattern.subn(repl, text)
        if not count:
            break
    return text


def strip_markup(text):
    """`text` must already be XML-unescaped."""
    text = _COMMENT.sub(" ", text)
    text = _REF_EMPTY.sub(" ", text)
    text = _BLOCK.sub(" ", text)
    text = _repeat(_BRACES, " ", text)
    text = _repeat(_TEMPLATE, " ", text)
    text = _repeat(_TABLE, " ", text)
    text = _repeat(_LINK, _link, text)
    text = _EXTLINK.sub(r" \1 ", text)
    text = _URL.sub(" ", text)
    text = _TAG.sub(" ", text)
    text = _MAGIC.sub(" ", text)
    text = _QUOTES.sub("", text)
    return html.unescape(text).replace("\u00ad", "")

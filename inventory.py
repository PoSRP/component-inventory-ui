"""Shared loading/filtering logic for component-inventory records.

Used by both the search.py CLI and the ui_app.py desktop app.

Data lives in a separate repo (the component-inventory data repo), not
alongside this code - see ROOT below. Override its location with the
COMPONENT_INVENTORY_ROOT environment variable if it's cloned somewhere
other than the default.

Query syntax (the free-text `query` argument to matches()):
  word              plain term, must appear somewhere (case-insensitive)
  "two words"       quoted phrase, must appear as a contiguous substring
  wo*d / wo?d       * and ? glob wildcards within a term
  -word             exclude results containing this term
  field:value       qualifier - field is one of category/cat, tag/tags,
                    mfr/manufacturer, pkg/package; value supports wildcards
                    too (e.g. mfr:yage*). Can be negated: -category:fuses.
All terms are AND'ed together.
"""
import os
import re
import shlex
import tomllib
from pathlib import Path

DEFAULT_ROOT = Path.home() / "workspace" / "component-inventory"
ROOT = Path(os.environ.get("COMPONENT_INVENTORY_ROOT", DEFAULT_ROOT)).expanduser().resolve()

TEXT_FIELDS = ("mpn", "manufacturer", "description", "notes")

QUALIFIER_ALIASES = {
    "category": "category",
    "cat": "category",
    "tag": "tag",
    "tags": "tag",
    "mfr": "manufacturer",
    "manufacturer": "manufacturer",
    "pkg": "package",
    "package": "package",
}


def load_components():
    for path in sorted(ROOT.glob("*/**/component.toml")):
        with path.open("rb") as f:
            data = tomllib.load(f)
        data["_path"] = path.relative_to(ROOT)
        yield data


def get_path(data, dotted_key):
    value = data
    for part in dotted_key.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def _glob_to_regex(term):
    pattern = re.escape(term)
    return pattern.replace(r"\*", ".*").replace(r"\?", ".")


def _term_in(text, term):
    text, term = text.lower(), term.lower()
    if "*" in term or "?" in term:
        return re.search(_glob_to_regex(term), text) is not None
    return term in text


def _field_values(data, field):
    if field == "tag":
        return data.get("tags", [])
    return [str(data.get(field, ""))]


def parse_query(query):
    """Split a free-text query into (negate, field_or_None, value) terms."""
    try:
        tokens = shlex.split(query)
    except ValueError:
        tokens = query.split()  # unbalanced quote (e.g. mid-typing) - degrade gracefully

    terms = []
    for tok in tokens:
        negate = len(tok) > 1 and tok.startswith("-")
        if negate:
            tok = tok[1:]
        key, sep, value = tok.partition(":")
        if sep and value and key.lower() in QUALIFIER_ALIASES:
            terms.append((negate, QUALIFIER_ALIASES[key.lower()], value))
        else:
            terms.append((negate, None, tok))
    return terms


def matches(data, query=None, category=None, tag=None, where=()):
    if category and not data.get("category", "").startswith(category):
        return False
    if tag and tag not in data.get("tags", []):
        return False
    for key, expected in where:
        actual = get_path(data, key)
        if actual is None:
            return False
        if str(actual) != expected and str(actual).lower() != expected.lower():
            return False

    if query:
        haystack = " ".join(str(data.get(f, "")) for f in TEXT_FIELDS)
        haystack += " " + " ".join(data.get("tags", []))

        for negate, field, value in parse_query(query):
            if field is None:
                hit = _term_in(haystack, value)
            else:
                hit = any(_term_in(v, value) for v in _field_values(data, field))
            if hit == negate:
                return False
    return True

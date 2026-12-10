#!/usr/bin/env python3
"""Search component-inventory records (component.toml files).

Query syntax (see inventory.py's docstring for full details):
  word              plain term, must appear somewhere
  "two words"       quoted phrase, must appear as a contiguous substring
  wo*d / wo?d       * and ? glob wildcards within a term
  -word             exclude results containing this term
  field:value       qualifier (category/cat, tag/tags, mfr/manufacturer,
                    pkg/package), e.g. category:resistors, mfr:yage*

Examples:
  search.py resistor
  search.py '"fan connector"'
  search.py 'RC0603FR-07*'
  search.py 'capacitor -murata'
  search.py 'category:resistors mfr:yageo'
  search.py --where specs.resistance_ohms=10000
"""
import argparse

from inventory import load_components, matches


def parse_where(value):
    if "=" not in value:
        raise argparse.ArgumentTypeError("--where must be KEY=VALUE, e.g. specs.resistance_ohms=10000")
    key, _, val = value.partition("=")
    return (key, val)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("query", nargs="?",
                         help="free-text search (see module docstring for quoting/wildcard/exclude/qualifier syntax)")
    parser.add_argument("--category", help="filter by category prefix, e.g. passives/resistors or passives")
    parser.add_argument("--tag", help="filter by exact tag")
    parser.add_argument("--where", action="append", default=[], type=parse_where,
                         help="filter by dotted field, e.g. specs.resistance_ohms=10000 (repeatable)")
    args = parser.parse_args()

    results = [d for d in load_components()
               if matches(d, query=args.query, category=args.category, tag=args.tag, where=args.where)]

    if not results:
        print("No matches.")
        return

    rows = [("MPN", "MANUFACTURER", "CATEGORY", "PKG", "QTY", "LOC", "DESCRIPTION")]
    for d in results:
        rows.append((
            d.get("mpn", ""),
            d.get("manufacturer", ""),
            d.get("category", ""),
            d.get("package", ""),
            str(d.get("quantity", "")),
            d.get("location", ""),
            d.get("description", ""),
        ))

    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    for row in rows:
        print("  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)))


if __name__ == "__main__":
    main()

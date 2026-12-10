# component-inventory-ui

CLI search tool and desktop browse/search UI for the
[component-inventory](../component-inventory) data repo.

## Data location

`inventory.py` reads component records from `~/workspace/component-inventory`
by default. Override with the `COMPONENT_INVENTORY_ROOT` environment
variable if that repo is cloned somewhere else.

## CLI search

```
python3 search.py resistor                        # free-text search
python3 search.py --category passives/resistors   # filter by category prefix
python3 search.py --tag smd                        # filter by exact tag
python3 search.py --where specs.resistance_ohms=10000
```

`--where` and `--category`/`--tag` can be combined; `--where` can be
repeated for multiple conditions. No dependencies beyond Python 3.11+
(uses the stdlib `tomllib`).

The free-text query itself understands:

```
resistor                 plain term, must appear somewhere
"fan connector"           quoted phrase, must be a contiguous substring
RC0603FR-07*              * and ? glob wildcards within a term
capacitor -murata         -exclude: must NOT appear
category:resistors        field qualifier: category/cat, tag/tags,
mfr:yage*                 mfr/manufacturer, pkg/package - values support
-category:fuses           wildcards too, and qualifiers can be negated
```

All terms (plain, qualifier, negated) are AND'ed together. See
`inventory.py`'s module docstring for the authoritative syntax spec - the
same syntax works in the desktop UI's search box.

## Desktop UI

`nix run '.#ui'` (quote it - zsh treats the bare `#` as a glob character)
opens a Tkinter browse/search window: search bar + category/tag filters,
a sortable results table, and a detail pane for the selected component
with an "Open datasheet" button. Read-only for now (browse/search only);
`inventory.py` is the shared layer a future edit UI would build on.

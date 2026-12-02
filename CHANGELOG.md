# Changelog

## Unreleased (after 1.42.4)

A performance and tidy-up pass over the engine. Nothing the app writes into a save changes: on the 56,606 distinct engine
calls the unit tests make, every result is identical to 1.42.4's (checked with a fixed `PYTHONHASHSEED`).

### Faster

- **Adding many guns, finishes or parts.** `guns.py` re-read the whole inventory section from JSON for every row it
  added, so the work grew with the square of the number of rows. `money._parent_index` and `money._add_row` can now
  keep one parsed inventory up to date while rows are added (`_parent_index` takes an optional `v`; `_add_row` updates
  the `v` it is given), and `guns._add_planned` and `guns._extend` use it. Every other caller behaves as before. Adding
  every gun and finish to the synthetic test save went from 1.38 s to 0.25 s with a byte-identical result; the saving
  grows with the size of the inventory.
- **JSON scanner** (`featurelib.value_end` / `_string_end`): the regex engine jumps to the next byte that matters
  instead of Python looking at every byte. It stops at the same place as before, and raises `IndexError` at the end of a
  truncated document as before.
- **`money.joaat`** is cached: it was called about 140,000 times over the test suite for a few thousand names.
- **Collectibles** (`collectibles2`): `_known_sets()` was rebuilt for every key of the table while listing the
  unidentified collectibles. It is now built once (and cached, as read-only frozensets).
- **Vehicle compendium** (`vehicles_compendium._studied_pages`): two hashes are no longer recomputed for every stat row.

The CPU time of the unit-test suite fell from about 12.5 s to about 6.6 s.

### Tidied

- `savedit.TESTED_ON_PS5` listed `buffs_focus` and `overpowers_focus` twice (a set, so no behaviour change).
- Removed an unused `json` import in `platforms.py` and an unused loop variable in `growth.py`.

### Fixed

- No user-visible bugs were found in this pass.

### Tests

- `tests/test_featurelib_scanner.py` compares the new scanner with the old byte-by-byte one on 100,000+ random,
  truncated and escaped inputs.
- `tests/test_inventory_state.py` checks that the kept inventory equals a fresh parse after every row added while
  every gun is added, and that `_parent_index` without it is unchanged. It fails if the in-place update is removed.
- `tests/test_guns_variants.py`: the fixture's weapon list is sorted, so it no longer depends on `PYTHONHASHSEED`.

"""Adding many rows to an inventory (guns, finishes, parts) reuses one parsed inventory, kept in step by
money._parent_index and money._add_row, instead of parsing the whole section again for every row. The kept state must
always be what a fresh parse of the new text reads back, and the bytes written must not depend on which way it is done."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # synth.py, when run on its own

import unittest
from unittest import mock

import synth  # noqa: F401  (puts engine/ on the path)
import guns
import money as M
from test_guns_copy_recipes import make_save


def same_inventory(a, b):
    return all(a[k] == b[k] for k in ('guid', 'parent', 'item', 'slot', 'qty', 'parents', 'items_n', 'used'))


class KeptInStep(unittest.TestCase):
    def run_checked(self, fn):
        """Call fn() with the two helpers checked after every call that is given a kept inventory."""
        real_add, real_parent = M._add_row, M._parent_index
        seen = {'add': 0, 'parent': 0}

        def add(txt, nth, v, *a, **k):
            out = real_add(txt, nth, v, *a, **k)
            seen['add'] += 1
            self.assertTrue(same_inventory(v, M._inventory(out[0], nth)), 'after _add_row %d' % seen['add'])
            return out

        def parent(txt, nth, guid, v=None):
            out = real_parent(txt, nth, guid, v)
            if v is not None:
                seen['parent'] += 1
                self.assertTrue(same_inventory(v, M._inventory(out[0], nth)), 'after _parent_index %d' % seen['parent'])
            return out

        with mock.patch.object(M, '_add_row', add), mock.patch.object(M, '_parent_index', parent):
            result = fn()
        return result, seen

    def test_the_kept_inventory_matches_a_fresh_parse_while_every_gun_is_added(self):
        b = make_save(comp_weapons=[])
        (out, log), seen = self.run_checked(lambda: guns.apply(b, {'complete': True}))
        self.assertGreater(seen['add'], 100)
        self.assertGreater(seen['parent'], 100)
        self.assertTrue(log)

    def test_a_parent_index_without_a_kept_inventory_is_unchanged(self):
        b = make_save(comp_weapons=[])
        from featurelib import Save
        txt = Save(b).text(M.SEC_INV)
        v = M._inventory(txt, 0)
        known = v['parents'][1]
        self.assertEqual(M._parent_index(txt, 0, known), (txt, 1))
        new_guid = max(v['used']) + 1
        t2, idx = M._parent_index(txt, 0, new_guid)
        self.assertEqual(idx, len(v['parents']))
        self.assertEqual(M._inventory(t2, 0)['parents'], v['parents'] + [new_guid])
        # the same through a kept inventory: same text, same index, and the kept parents take the entry
        kept = M._inventory(txt, 0)
        t3, idx3 = M._parent_index(txt, 0, new_guid, kept)
        self.assertEqual((t3, idx3), (t2, idx))
        self.assertTrue(same_inventory(kept, M._inventory(t3, 0)))


if __name__ == '__main__':
    unittest.main()

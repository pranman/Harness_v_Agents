"""Verify the essay's recorded replay against the public practice adapters."""

import re
from pathlib import Path
import unittest

from repair_lab import compat


ROOT = Path(__file__).resolve().parents[1]


class RepairSiteTests(unittest.TestCase):
    def test_parcel_prices_replay_the_practice_calls(self):
        ticket = compat.PRACTICE
        page = (ROOT / "site/index.html").read_text(encoding="utf-8")
        figure = page.split('<figure class="quote-demo"')[1].split("</figure>")[0]
        rows = re.findall(r'<tr(?: hidden)?><th scope="row">(.*?)</tr>', figure)
        public = compat._visible(ticket)
        public.extend(case for fault, case in compat.witnesses(ticket)
                      if fault in ("swap", "boundary"))
        self.assertEqual(len(rows), 8)
        self.assertEqual(len(rows), len(public))
        correct, _ = compat._adapter(ticket, compat.demo(ticket))
        for i, (row, (call, price)) in enumerate(zip(rows, public)):
            with self.subTest(call=str(call)):
                self.assertIn(f"<code>{call}</code>", row)
                self.assertIn(f"<td>{price}p</td>", row)
                self.assertEqual(correct(call), price)
                fault = "boundary" if i == 7 else "swap"
                draft, _ = compat._adapter(ticket, compat.demo(ticket, fault))
                actual = draft(call)
                if i < compat.VISIBLE:
                    self.assertEqual(actual, price)
                    self.assertTrue(row.endswith(f"<td>{price}p</td>"))
                else:
                    self.assertNotEqual(actual, price)
                    shown = "Rejected" if actual == "argument binding error" else f"{actual}p"
                    self.assertIn(f'data-{fault}="{shown}"', row)

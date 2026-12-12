"""Check the practice replay, missed pricing fault and model comparisons."""

from decimal import Decimal, ROUND_HALF_UP
import json
import re
from pathlib import Path
import unittest

from repair_lab import compat
from tools import audit_quote_checks as audit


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

    def test_pricing_example_passes_the_checks_but_undercharges_area_six(self):
        page = (ROOT / "site/research.html").read_text(encoding="utf-8")
        ticket = compat.tickets(audit.SEED, audit.COUNT)[1]
        _, (_, plan, call, expected, actual) = audit.audit_ticket(ticket)
        self.assertEqual(str(call), "quote(10, 6, express=True)")
        self.assertTrue(compat.assess(ticket, plan).passed)
        self.assertIn(f"£{actual / 100:.2f} instead of £{expected / 100:.2f}", page)

    def test_interrupted_run_keeps_the_full_denominator(self):
        page = (ROOT / "site/compare.html").read_text(encoding="utf-8")
        study = page.split('<section id="repair"')[1].split("</section>")[0]
        report = json.loads((ROOT / "results/repair.json").read_text(encoding="utf-8"))
        self.assertFalse(report["complete"])
        requests = report["frozen"]["events"]
        replies = [e for e in requests if e["bill"]["status"] == "returned"]
        self.assertEqual(requests[-1]["bill"]["status"], "timeout")
        self.assertEqual(len(replies), len(requests) - 1)
        self.assertTrue(all(e["requested"] for e in replies))
        self.assertIn(f"All {len(replies)} replies asked for the checks.", study)
        rows = report["rows"]
        self.assertEqual(sum(r["optional"]["stops"].get("stopped", 0) for r in rows), 10)
        self.assertEqual(sum(r["optional"]["stops"].get("failed_call", 0) for r in rows), 1)
        self.assertEqual(sum(r["first"]["accepted"] for r in rows), 23)
        self.assertEqual(sum(r["optional"]["last"]["accepted"] for r in rows), 25)
        self.assertIn("23 to 25", study)
        self.assertIn("25 of 36 assignments", study)
        self.assertEqual(sum(r["optional"]["invalid"] for r in rows), 2)
        self.assertEqual(sum(r["optional"]["probes"] for r in rows), 25)
        self.check_tables(study, "repair", rows)

    def test_fresh_sample_distinguishes_requests_from_runnable_plans(self):
        page = (ROOT / "site/compare.html").read_text(encoding="utf-8")
        study = page.split('<section id="repair"')[1].split("</section>")[0]
        report = json.loads((ROOT / "results/repair-repeat.json").read_text(encoding="utf-8"))
        self.assertTrue(report["complete"])
        replies = report["frozen"]["events"]
        requested = [e for e in replies if e["requested"]]
        valid = [e for e in replies if e["plan"] is not None]
        self.assertEqual((len(replies), len(requested), len(valid)), (40, 39, 34))
        self.assertTrue(all(e["requested"] for e in valid))
        self.assertIn(f"{len(requested)} of {len(replies)} replies", study)
        self.assertIn(f'{report["frozen"]["elapsed_ms"] / 1000:.2f} seconds', study)
        self.assertIn(f'${report["campaign_bound_nanos"] / 1e9:.2f}', study)
        rows = report["rows"]
        self.assertEqual(sum(r["first"]["accepted"] for r in rows), 32)
        self.assertEqual(sum(r["optional"]["last"]["accepted"] for r in rows), 34)
        self.assertEqual(sum(r["optional"]["stops"].get("repeat", 0) for r in rows), 2)
        self.assertEqual(sum(r["optional"]["probes"] for r in rows), len(valid))
        self.assertIn("32 to 34 working changes", study)
        self.assertIn("34 working changes out of 36", study)
        self.check_tables(study, "repair-repeat", rows)

    def check_tables(self, study, name, rows):
        def cells(table, model):
            section = study.split(f'data-{table}="{name}"')[1].split("</table>")[0]
            line = section.split(f'<th scope="row">{model}</th>')[1].split("</tr>")[0]
            return re.findall(r"<td>(.*?)</td>", line)

        details = study.split(f'data-usage="{name}"')[1].split("</details>")[0]
        self.assertIn(f'/results/{name}.json"', details)
        for kind in ("input", "output"):
            total = sum(row["optional"][kind + "_tokens"] for row in rows)
            self.assertIn(f"{total:,} {kind} tokens", details)
        metered = sum(row["optional"]["metered_nanos"] for row in rows)
        self.assertIn(f"${Decimal(metered) / 10**9:f}", details)
        for row in rows:
            with self.subTest(run=name, model=row["model"]):
                first, opt, auto = row["first"], row["optional"], row["automatic"]
                self.assertEqual(row["n"], 12)
                # The single request table applies only while both paths coincide.
                self.assertEqual(opt, auto)
                self.assertEqual(opt["last"], opt["gated"])
                self.assertEqual(opt["blocked_regressions"], 0)
                self.assertEqual(opt["rejected_gains"], 0)
                self.assertEqual(opt["last"]["losses"], 0)
                self.assertEqual(opt["informative"], 0)
                self.assertEqual(cells("run", row["model"]), [
                    f'{score["accepted"]} / 12' for score in (first, opt["last"], auto["last"])])
                scaled = "Unknown"
                if opt["cost_nanos"] and auto["cost_nanos"] is not None:
                    usd = Decimal(10) * auto["cost_nanos"] / opt["cost_nanos"]
                    scaled = f'${usd.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)}'
                self.assertEqual(cells("usage", row["model"]), [
                    str(opt["calls"]), f'{opt["elapsed_ms"] / 1000:.2f}', scaled])

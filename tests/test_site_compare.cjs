// Confirm the direction, denominator and missing-cost treatment without a DOM.
const assert = require("node:assert/strict");
const path = require("node:path");
const {difference, dollars, gapLabel, verdict} = require("../site/compare.js");
const {rows} = require(path.join(__dirname, "../results/matrix.json"));

for (const row of rows) {
  const gap = difference(row, "accuracy");
  assert.equal(gap, row.paired.harness_only - row.paired.agent_only);
  const [a, h] = [row.agent.cost_nanos, row.harness.cost_nanos];
  const saving = difference(row, "cost");
  if (a === null || h === null) {
    assert.equal(saving, null);
    assert.equal(gapLabel(saving, "cost"), "?");
    assert.match(verdict(row), /missing/);
  } else {
    assert.equal(Math.sign(saving), Math.sign(a - h));
    assert.ok(Math.abs(Math.abs(saving) - 100 * (1 - Math.min(a, h) / Math.max(a, h))) < 1e-10);
    if (gap * saving < 0) assert.match(verdict(row), /but/);
  }
}
const costly = {exact: 23, cost_nanos: 2000000};
const cheaper = {exact: 22, cost_nanos: 500000};
assert.equal(dollars(null), "Unknown");
assert.equal(dollars(500000), "$0.000500");
assert.equal(difference({agent: costly, harness: costly}, "cost"), 0);
assert.equal(verdict({agent: costly, harness: cheaper}), "The agent got 1 more right, but the harness cost 75% less.");
assert.equal(verdict({agent: cheaper, harness: costly}), "The harness got 1 more right, but the agent cost 75% less.");
assert.equal(gapLabel(-0.1, "cost"), "<1%");
console.log("Chart signs, paired totals, unknowns and spending differences verified.");

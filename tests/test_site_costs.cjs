// Optional local arithmetic checks. Run with Node.js, no package installation.
const assert = require("node:assert/strict");
const { crossing, project, examples } = require("../site/costs.js");

const [a, b, c, d] = Object.values(examples).map(p => project(p, 10, 60));
assert.deepEqual([a, b, c, d].map(line => line.total(24)), [528, 414, 360, 416]);
assert.equal(crossing(c, a).first, 15);
assert.equal(crossing(c, b).first, 18);
assert.deepEqual(crossing(c, d), { first: 1, last: 80 });
assert.equal(crossing(d, c).first, 80);
assert.equal(c.total(80), d.total(80));
assert.deepEqual(crossing(c, c), { equal: true });
assert.deepEqual(crossing(project({ ...examples.C, review: 60 }, 10, 60), a), {});
assert.equal(project(examples.C, 1, 60).total(24), 576);

// Validate the analytical answer against the actual per-ticket ordering.
for (const monthly of [1, 3, 7, 10, 59]) {
  for (const hourly of [0, 0.01, 13.57, 60, 400]) {
    const lines = Object.values(examples).map(p => project(p, monthly, hourly));
    for (const subject of lines) for (const other of lines) {
      const result = crossing(subject, other);
      for (let ticket = 1; ticket <= 120; ticket++) {
        const predicted = result.equal || (ticket >= result.first && ticket <= result.last);
        assert.equal(predicted, subject.total(ticket) <= other.total(ticket));
      }
    }
  }
}

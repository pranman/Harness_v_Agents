// Teaching assumptions in GBP, except for review minutes. No run data enters this forecast.
const examples = {
  A: { setup: 0,   execution: 4,   review: 16, repair: 2,   maintenance: 0 },
  B: { setup: 90,  execution: 3,   review: 9,  repair: 1,   maintenance: 5 },
  C: { setup: 240, execution: 0.2, review: 3,  repair: 0.8, maintenance: 10 },
  D: { setup: 320, execution: 0.2, review: 2,  repair: 0.8, maintenance: 10 }
};

function project(costs, monthly, hourly) {
  // Keep one common denominator so a fractional maintenance or labour cost
  // cannot turn a tie into a one-ticket difference through rounding.
  const scale = 60 * monthly;
  const pence = pounds => Math.round(pounds * 100);
  const base = pence(costs.setup) * scale;
  const slope = (pence(costs.execution) + pence(costs.repair)) * scale
    + pence(hourly) * costs.review * monthly + pence(costs.maintenance) * 60;
  return {
    base, slope,
    total: n => (base + n * slope) / (100 * scale),
    perTicket: slope / (100 * scale)
  };
}

function crossing(subject, other) {
  const gap = subject.base - other.base;
  const saving = other.slope - subject.slope;
  if (gap === 0 && saving === 0) return { equal: true };
  if (gap > saving && saving <= 0) return {};
  const first = saving > 0 ? Math.max(1, Math.ceil(gap / saving)) : 1;
  const last = saving < 0 ? Math.floor(gap / saving) : Infinity;
  return { first, last };
}

if (typeof module !== "undefined") module.exports = { project, crossing, examples };
if (typeof document !== "undefined") {
  const get = id => document.getElementById(id);
  const keys = Object.keys(examples);
  const names = ["Agent", "Harness", "Tool", "Script"];
  const money = new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP" });
  const format = n => money.format(n).replace(/\.00$/, "");
  const inputs = Object.keys(examples.A);
  const form = get("cost-controls");
  const plot = get("plot");
  let prices;
  let subject;
  let lines;

  function describe(result, n) {
    if (result.equal) return "Same cost at every ticket.";
    if (!result.first) return subject + " never catches up at these rates.";
    if (result.first > n) return "No break-even within this workload. " + subject + " would catch up on ticket " + result.first + ".";
    if (result.last < Infinity) return subject + " is ahead or tied from ticket 1 through " + result.last + ", then costs more.";
    if (result.first === 1) return subject + " is ahead or tied from the first ticket onwards.";
    return subject + " catches up on ticket " + result.first + " and stays ahead.";
  }

  function fillRow(parent, cells) {
    const row = parent.insertRow();
    cells.forEach((value, index) => {
      const cell = document.createElement(index === 0 ? "th" : "td");
      if (!index) cell.scope = "row";
      cell.textContent = value;
      row.append(cell);
    });
  }

  function draw() {
    if (!lines || !plot.clientWidth) return;
    const width = plot.clientWidth;
    const height = width < 420 ? 246 : 300;
    const volume = get("volume").valueAsNumber;
    const max = Math.max(1, ...keys.map(k => lines[k].total(volume)));
    const ticks = 4;
    const unit = Math.pow(10, Math.floor(Math.log10(max / ticks)));
    const step = Math.ceil(max / (ticks * unit)) * unit;
    const left = max > 999999 ? 94 : max > 999 ? 72 : 50;
    const x = n => left + (width - left - 13) * n / volume;
    const y = value => 14 + (height - 68) * (1 - value / (step * ticks));
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 " + width + " " + height);
    function shape(tag, attrs, label) {
      const node = document.createElementNS(svg.namespaceURI, tag);
      for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
      if (label != null) node.textContent = label;
      svg.append(node);
    }
    for (let i = 0; i <= ticks; i++) {
      const value = step * i;
      shape("path", { d: "M" + left + " " + y(value) + "H" + x(volume), stroke: "#c8c8ba" });
      shape("text", { x: left - 10, y: y(value) + 4, "text-anchor": "end" }, format(value));
    }
    const intervals = Math.min(width < 420 ? 3 : 6, volume);
    for (let i = 0; i <= intervals; i++) {
      const n = Math.round(i * volume / intervals);
      shape("text", { x: x(n), y: height - 30, "text-anchor": "middle" }, n);
    }
    shape("text", { x: (left + x(volume)) / 2, y: height - 7, "text-anchor": "middle" }, "Tickets");
    for (const k of [...keys.filter(key => key !== subject), subject]) {
      const line = lines[k];
      const start = y(line.total(0));
      const end = y(line.total(volume));
      const style = "series series-" + k;
      shape("line", { x1: left, x2: x(volume), y1: start, y2: end, class: style, "stroke-width": k === subject ? 4 : 2.5 });
      shape("circle", { cx: x(volume), cy: end, r: k === subject ? 5 : 3.5, class: style });
    }
    const other = subject === "A" ? "C" : "A";
    const { first } = crossing(lines[subject], lines[other]);
    if (first > 1 && first <= volume) {
      const cx = x(first);
      const cy = y(lines[subject].total(first));
      shape("path", { d: "M" + cx + " " + cy + "V" + y(0), stroke: "#1b2826", "stroke-dasharray": "3 4" });
      shape("circle", { cx, cy, r: 5, fill: "#aa3516", stroke: "white", "stroke-width": 2 });
    }
    plot.replaceChildren(svg);
  }

  function render() {
    const n = get("volume").valueAsNumber;
    const monthly = get("monthly").valueAsNumber;
    const rate = get("hourly").valueAsNumber;
    const estimate = get("estimate");
    get("volume-value").value = n;
    get("monthly-value").value = monthly;
    get("review-value").value = get("review").value + " min";
    get("editing").textContent = subject;
    get("subject").disabled = !form.checkValidity();
    const invalid = get("subject").disabled;
    get("workings").hidden = invalid;
    if (invalid) {
      lines = null;
      plot.replaceChildren();
      get("legend").replaceChildren();
      estimate.textContent = "Check the highlighted costs before switching approach. Enter non-negative pounds and pence within the field limits.";
      return;
    }
    for (const input of inputs) prices[subject][input] = get(input).valueAsNumber;
    lines = Object.fromEntries(keys.map(k => [k, project(prices[k], monthly, rate)]));
    draw();
    for (const id of ["legend", "assumptions", "totals", "crossings"]) get(id).replaceChildren();
    get("rates").textContent = monthly + " tickets/month · " + format(rate) + "/hour · British pounds";
    keys.forEach((k, i) => {
      const item = document.createElement("li");
      item.className = "series-" + k;
      const total = document.createElement("strong");
      total.textContent = format(lines[k].total(n));
      item.append(k + " · " + names[i], total);
      get("legend").append(item);
      const p = prices[k];
      fillRow(get("assumptions"), [k + " · " + names[i], format(p.setup), format(p.execution),
        p.review + " min", format(p.repair), format(p.maintenance), format(lines[k].perTicket)]);
      if (k === subject) return;
      const pair = document.createElement("li");
      const heading = document.createElement("strong");
      heading.textContent = subject + " vs " + k + "  ";
      pair.append(heading, describe(crossing(lines[subject], lines[k]), n));
      get("crossings").append(pair);
    });
    for (let t = 0; t <= n; t++) {
      fillRow(get("totals"), [t, ...keys.map(k => format(lines[k].total(t)))]);
    }
    const other = subject === "A" ? "C" : "A";
    const delta = lines[subject].total(n) - lines[other].total(n);
    const difference = Math.abs(delta) < 0.005 ? "ties " + other + " to the penny"
      : "costs " + format(Math.abs(delta)) + (delta > 0 ? " more than " : " less than ") + other;
    const headline = document.createElement("strong");
    headline.textContent = "At ticket " + n + ", " + subject + " " + difference + ".";
    estimate.replaceChildren(headline, " " + describe(crossing(lines[subject], lines[other]), n));
  }

  function selectApproach() {
    subject = get("subject").value;
    for (const input of inputs) get(input).value = prices[subject][input];
    render();
  }

  function reset() {
    form.reset();
    prices = Object.fromEntries(keys.map(k => [k, { ...examples[k] }]));
    selectApproach();
  }

  form.addEventListener("input", event => {
    if (event.target.id === "subject") selectApproach();
    else render();
  });
  form.addEventListener("submit", event => event.preventDefault());
  get("reset-costs").addEventListener("click", reset);
  get("forecast").hidden = false;
  reset();
  new ResizeObserver(draw).observe(plot);

  // A separate example. The live pilot also let the general agent reuse code.
  const send = get("send-ticket");
  let tickets = 3;
  send.hidden = false;
  send.addEventListener("click", () => {
    tickets++;
    get("ticket-count").textContent = tickets + " tickets";
    get("calls").textContent = tickets + " model calls";
    get("path-summary").textContent = tickets + " tickets. The agent made " + tickets +
      " model calls in this illustration. The saved tool made none.";
  });
}

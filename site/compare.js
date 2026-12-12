/* All amounts come from the public aggregate, in billionths of a US dollar. */
function difference(score, mode) {
  const {agent, harness} = score;
  if (mode === "accuracy") return harness.exact - agent.exact;
  const a = agent.cost_nanos;
  const h = harness.cost_nanos;
  if (a === null || a <= 0 || h === null || h < 0) return null;
  return a === h ? 0 : 100 * (a - h) / Math.max(a, h);
}

function dollars(nanos) {
  if (nanos === null) return "Unknown";
  return "$" + (nanos / 1e9).toFixed(6);
}

function gapLabel(value, mode) {
  if (value === null) return "?";
  if (!value) return "0";
  const size = Math.abs(value);
  if (mode === "accuracy") return String(size);
  return (size < 1 ? "<1" : Math.round(size)) + "%";
}

function reading(score, mode) {
  const gap = difference(score, mode);
  if (gap === null) return "Unknown cost";
  if (!gap) return mode === "accuracy" ? "Equal accuracy" : "Equal cost";
  const name = gap > 0 ? "The harness" : "The agent";
  const amount = gapLabel(gap, mode);
  if (mode === "cost") return name + " cost " + amount.replace("<", "under ") + " less";
  return name + " got " + amount + " more right";
}

function verdict(score) {
  const acc = difference(score, "accuracy");
  const spend = difference(score, "cost");
  const why = reading(score, "accuracy");
  const cost = reading(score, "cost");
  if (spend === null) return why + ". Part of the usage record is missing.";
  if (!spend || !acc) return why + ". " + cost + ".";
  const suffix = cost.slice(cost.indexOf("cost"));
  if (acc * spend > 0) return why + " and " + suffix + ".";
  return why + ", but " + cost.toLowerCase() + ".";
}

// Keep the arithmetic testable in Node without a browser or a data file.
if (typeof module !== "undefined") module.exports = {difference, dollars, gapLabel, reading, verdict};

if (typeof document !== "undefined") {
  const el = id => document.getElementById(id);
  // The opening link also names the default comparison in the plain HTML.
  const [slug, firstTask] = el("example").hash.slice(1).split("-");
  const keys = [firstTask, ...Object.keys(measurements).filter(k => k !== firstTask).sort()];
  const models = Object.keys(measurements[firstTask].scores);
  const firstModel = models.find(m => m.toLowerCase() === slug);
  const hash = (task, model) => model.toLowerCase() + "-" + task;
  // Keep the same visual scale across filters so the marks do not shift.
  const scales = {};
  for (const mode of ["accuracy", "cost"]) {
    scales[mode] = Math.max(1, ...keys.flatMap(k =>
      models.map(m => Math.abs(difference(measurements[k].scores[m], mode)))));
  }

  function loadPlot() {
    const narrow = matchMedia("(max-width: 1000px)");
    const topic = el("topic");
    const model = el("model");
    const plot = el("plot");
    const rows = el("rows");
    const inspector = document.createElement("section");
    inspector.id = "inspection";
    inspector.setAttribute("aria-label", "Selected comparison");
    let mode = "accuracy";
    let selected = null;
    let chapter = firstTask;
    let name = firstModel;
    el("numbers").open = location.hash === "#numbers";
    // Deep links point to the same numbers in the plain tables without JS.
    document.querySelectorAll("#numbers tbody").forEach(body => body.removeAttribute("id"));
    const visible = () => keys.filter(k => !topic.value || measurements[k].topic === topic.value);

    function updatePanel() {
      const task = measurements[chapter];
      const s = task.scores[name];
      const {agent:a, harness:h, pair:p} = s;
      const n = task.n;
      const row = (title, left, right) =>
        '<tr><th scope="row">' + title + '</th><td>' + left + '</td><td>' + right + '</td></tr>';
      const pct = v => (v > 0 ? "+" : "") + Number(v.toFixed(1));
      const interval = p.ci_pp
        ? "Harness minus agent, in percentage points. The paired 95% interval runs from " +
          pct(p.ci_pp[0]) + " to " + pct(p.ci_pp[1]) + "."
        : "Two related questions from one repository. Too few to estimate an interval.";
      const fixed = task.fixed === null ? "" :
        "<p>Fixed code alone got " + task.fixed + " of " + n + " right without a model call.</p>";
      const issue = !a.unknown_calls && !h.unknown_calls ? "" :
        "<p>Calls with missing usage data — agent " + a.unknown_calls + ", harness " + h.unknown_calls + ".</p>";
      // The collector's stop interrupted these specific agent assignments.
      let pause = "";
      if (name === "Terra" && ["09", "11"].includes(chapter)) {
        pause = "<p>The run stopped mid-task on the agent’s one missed case. That accounts for the whole gap.</p>";
      } else if (name === "Luna" && chapter === "11") {
        pause = "<p>One agent decision was cut short when the experiment paused.</p>";
      }
      const review = !task.reviews ? "" :
        row("Valid referrals", a.correct_reviews + " / " + task.reviews, h.correct_reviews + " / " + task.reviews);
      inspector.innerHTML =
        '<div class="selected"><strong>' + name + ' · ' + (n === 2 ? '2 linked questions' : n + ' cases') +
        '</strong><button type="button" id="close" aria-label="Close comparison">×</button></div>' +
        '<h2>' + task.name + '</h2><p>' + task.question + '</p>' +
        '<table><thead><tr><th>Measure</th><th class="agent">Agent</th><th class="harness">Harness</th></tr></thead><tbody>' +
        row("Correct", a.exact + " / " + n, h.exact + " / " + n) + review +
        row("Model calls", a.calls, h.calls) + row("Scaled cost", s.relative.agent, s.relative.harness) +
        '</tbody></table>' +
        (issue ? '' : '<p class="scale-note">Same workload, with the agent’s model cost set to $10.</p>') +
        '<p class="result" role="status">' + verdict(s) + '</p>' + pause + issue + fixed +
        '<details><summary>Scores and original costs</summary>' +
        '<p>Estimated model cost for these ' + n + ' cases. Agent ' + dollars(a.cost_nanos) +
        ', harness ' + dollars(h.cost_nanos) + '.</p>' +
        '<p>Both got ' + p.both + ' right. The agent alone got ' + p.agent_only +
        ' right and the harness alone got ' + p.harness_only + ' right. Both missed ' + p.neither + '.</p>' +
        '<p>' + interval + '</p><p>The agent saw the recommended view in ' + a.recommended +
        ' of ' + n + ' cases. Failed decisions count as misses. The agent had ' + a.failed +
        ' and the harness had ' + h.failed + '.</p></details>' +
        '<a href="workbench.html#chapter-' + chapter + '">Try the task →</a>' +
        (chapter === "06" ? '<p><a href="#repair">Compare the repairs ↓</a></p>' : '');
      el("repair-return").href = "#" + hash(chapter, name);
      inspector.querySelector("#close").addEventListener("click", () => {
        inspector.hidden = true;
        selected.setAttribute("aria-expanded", "false");
        selected.focus();
        if (location.hash) history.replaceState(null, "", "#");
      });
    }

    function locate(reveal) {
      if (narrow.matches) {
        selected.closest(".line").after(inspector);
        if (reveal) selected.scrollIntoView({block: "start"});
      } else {
        el("margin").append(inspector);
      }
    }

    function choose(key, modelName, reveal) {
      if (selected) selected.setAttribute("aria-expanded", "false");
      chapter = key;
      name = modelName;
      selected = el(hash(chapter, name));
      selected.setAttribute("aria-expanded", "true");
      inspector.hidden = false;
      updatePanel();
      locate(reveal);
    }

    function point(key, modelName) {
      const task = measurements[key];
      const score = task.scores[modelName];
      const d = difference(score, mode);
      const label = mode === "cost" && d !== null && !model.value ? score.relative.harness : gapLabel(d, mode);
      const extent = scales[mode];
      const side = d === null ? "missing" : d > 0 ? "harness" : d < 0 ? "agent" : "equal";
      const cell = document.createElement("button");
      cell.type = "button";
      cell.className = "point " + side;
      cell.id = hash(key, modelName);
      cell.setAttribute("aria-expanded", "false");
      cell.setAttribute("aria-controls", "inspection");
      cell.setAttribute("aria-label", task.name + ", " + modelName + ". " + reading(score, mode) +
        ". Agent " + score.agent.exact + " of " + task.n + ", scaled cost " + score.relative.agent +
        ". Harness " + score.harness.exact + " of " + task.n + ", scaled cost " + score.relative.harness);
      cell.style.setProperty("--ratio", Math.abs(d) / extent);
      const raw = key => mode === "accuracy" ? score[key].exact : score.relative[key];
      cell.innerHTML = '<span class="raw agent">' + raw("agent") +
        '</span><span class="mark"><i></i><b></b></span><span class="raw harness">' + raw("harness") + '</span>';
      cell.querySelector("b").textContent = label;
      cell.addEventListener("keydown", e => {
        const options = {ArrowUp: -1, ArrowDown: 1};
        const list = visible();
        const step = options[e.key];
        let destination;
        if (step) destination = el(hash(list[list.indexOf(key) + step], modelName));
        if (e.key === "ArrowLeft") destination = cell.previousElementSibling;
        if (e.key === "ArrowRight") destination = cell.nextElementSibling;
        if (destination?.matches("button")) {
          e.preventDefault();
          destination.focus();
        }
      });
      cell.addEventListener("click", () => {
        choose(key, modelName, true);
        if (location.hash !== "#" + cell.id) history.pushState(null, "", "#" + cell.id);
      });
      return cell;
    }

    function render() {
      const list = visible();
      const single = model.value;
      const names = single ? [single] : models;
      if (!list.includes(chapter)) chapter = list[0];
      if (single) name = single;
      const cost = mode === "cost";
      el("measure").textContent = cost
        ? "Harness cost per $10 on the agent. Longer lines mean bigger savings. A question mark means missing usage."
        : "Extra correct decisions in 24 cases, or two for Click. Select a point for details.";
      el("unit").textContent = cost ? "cost less" : "got more right";
      plot.classList.toggle("single", Boolean(single));
      plot.classList.toggle("cost", cost);
      rows.innerHTML = '<div class="line labels"><span>Task</span>' +
        (single ? '<span><i>Agent</i>' + single + '<i>Harness</i></span>' :
         names.map(m => "<span>" + m + "</span>").join("")) + "</div>";
      for (const key of list) {
        if (key === "15") rows.insertAdjacentHTML("beforeend",
          '<p class="historical">Click · Two related questions only</p>');
        const line = document.createElement("div");
        line.className = "line";
        const title = document.createElement("span");
        title.textContent = measurements[key].name;
        line.append(title, ...names.map(m => point(key, m)));
        rows.append(line);
      }
      choose(chapter, name, false);
    }

    function restore() {
      if (location.hash === "#repair" || location.hash.startsWith("#click-") ||
          location.hash.startsWith("#self-")) return;
      if (location.hash === "#numbers") {
        el("numbers").open = true;
        return;
      }
      const match = location.hash.slice(1).split("-");
      const target = models.find(m => m.toLowerCase() === match[0]);
      if (target && match.length === 2 && keys.includes(match[1])) {
        chapter = match[1];
        name = target;
        if (!visible().includes(chapter)) topic.value = "";
        if (model.value) model.value = name;
        render();
        selected.scrollIntoView({block: narrow.matches ? "start" : "center"});
      } else {
        topic.value = model.value = "";
        chapter = firstTask;
        name = firstModel;
        render();
      }
    }

    document.querySelectorAll("[data-mode]").forEach(button => button.addEventListener("click", () => {
      mode = button.dataset.mode;
      document.querySelectorAll("[data-mode]").forEach(b =>
        b.setAttribute("aria-pressed", b === button));
      render();
    }));
    for (const select of [topic, model]) select.addEventListener("change", () => {
      render();
      if (location.hash) history.replaceState(null, "", "#" + selected.id);
    });
    narrow.addEventListener("change", () => {
      if (!narrow.matches) {
        inspector.hidden = false;
        selected.setAttribute("aria-expanded", "true");
      }
      locate(false);
    });
    window.addEventListener("hashchange", restore);
    el("explorer").hidden = false;
    render();
    if (location.hash) restore();
  }

  function loadClickRepairs() {
    const model = el("click-model");
    const onlyPublic = el("click-public");
    const cases = el("click-cases");
    function filter() {
      for (const row of cases.querySelectorAll("[data-click-model]")) {
        row.hidden = Boolean(model.value && row.dataset.clickModel !== model.value);
      }
      cases.classList.toggle("public-only", onlyPublic.checked);
      const scope = onlyPublic.checked ? "public checks only" : "all checks, including the calls I kept back";
      el("click-scope").textContent = "Showing " + scope + " for " + (model.value || "all three models") + ".";
    }
    model.addEventListener("change", filter);
    onlyPublic.addEventListener("change", filter);
    el("click-filter").hidden = false;
    filter();
  }

  function loadSelfTests() {
    const cases = el("self-cases");
    const bug = el("self-bug");
    const model = el("self-model");
    function showPair() {
      for (const task of cases.querySelectorAll("[data-self-task]")) {
        task.hidden = task.dataset.selfTask !== bug.value;
        task.open = !task.hidden;
        for (const row of task.querySelectorAll("[data-self-model]")) {
          row.hidden = row.dataset.selfModel !== model.value;
        }
      }
    }
    for (const choice of [bug, model]) choice.addEventListener("change", showPair);
    showPair();
    cases.classList.add("filtered");
    el("self-filter").hidden = false;
  }

  if (el("explorer")) loadPlot();
  if (el("click-filter")) loadClickRepairs();
  if (el("self-filter")) loadSelfTests();
}

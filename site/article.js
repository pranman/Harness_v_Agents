(() => {
  const figure = document.getElementById("placement");
  const buttons = document.querySelectorAll("[data-place]");
  const next = document.getElementById("next-job");
  const waiting = next.textContent;
  document.getElementById("switch").hidden = false;
  for (const button of buttons) {
    button.addEventListener("click", () => {
      const place = button.dataset.place;
      figure.dataset.machine = place;
      for (const b of buttons) b.setAttribute("aria-pressed", b === button);
      next.textContent = place === "a" ? waiting :
        "The next job needs 8 cores and 4 GB. A still has all 8 cores and 4 GB free, so it can start straight away.";
    });
  }

  const picker = document.getElementById("pick");
  const chart = document.getElementById("choice");
  const link = document.getElementById("all-tasks");

  function outcome(method, score, n) {
    const spend = score.cost_nanos === null ? "Unknown" : "$" + (score.cost_nanos / 1e9).toFixed(6);
    return '<div class="outcome" role="group" aria-label="' + method + '">' +
      '<span class="ticks" aria-hidden="true" style="--fill:' + (100 * score.exact / n) + '%"></span>' +
      '<span class="tally"><b>' + score.exact + '</b> / ' + n + '<small>' + spend + '</small></span></div>';
  }

  function compare() {
    const task = measurements[picker.value];
    const sample = task.n === 2 ? "Two related questions about Click." : "24 synthetic cases per method.";
    const note = task.reviews ? " A correct referral counts as a correct decision." : "";
    const unknown = Object.values(task.scores).some(s => s.agent.unknown_calls + s.harness.unknown_calls);
    chart.style.setProperty("--cases", task.n);
    chart.innerHTML = '<p>' + task.question + '</p>' +
      '<div class="split"><h3>Agent</h3><span></span><h3>Harness</h3></div>' +
      Object.entries(task.scores).map(([model, score]) =>
        '<div class="split">' + outcome("Agent", score.agent, task.n) +
        '<strong>' + model + '</strong>' + outcome("Harness", score.harness, task.n) + '</div>'
      ).join("") +
      '<p class="note">' + sample + ' One coloured mark per correct decision. Dollar figures estimate the total cost of model calls.' +
      note + (unknown ? ' Missing usage makes one or more costs unknown.' : '') + '</p>';
    link.href = "compare.html#luna-" + picker.value;
  }

  for (const key of Object.keys(measurements).sort()) picker.add(new Option(measurements[key].name, key));
  picker.value = "03";
  picker.addEventListener("change", compare);
  window.addEventListener("pageshow", compare);
  document.getElementById("pick-controls").hidden = false;
  compare();
})();

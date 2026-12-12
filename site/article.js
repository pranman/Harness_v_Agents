(() => {
  const send = document.getElementById("send-ticket");
  const diagram = send.closest(".paths");
  const count = document.getElementById("ticket-count");
  let tickets = parseInt(count.textContent, 10);
  send.hidden = false;
  send.addEventListener("click", () => {
    tickets++;
    count.textContent = tickets + " tickets";
    document.getElementById("calls").textContent = tickets + " model calls";
    document.getElementById("path-summary").textContent = tickets + " tickets. The agent made " +
      tickets + " model calls. Running the saved program took no model calls.";
    diagram.classList.remove("sending");
    void diagram.offsetWidth; // Restart the ticket animation on repeated clicks.
    diagram.classList.add("sending");
  });

  const picker = document.getElementById("pick");
  const chart = document.getElementById("choice");
  const link = document.getElementById("all-tasks");

  function outcome(method, score, spend, n) {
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
        '<div class="split">' + outcome("Agent", score.agent, score.relative.agent, task.n) +
        '<strong>' + model + '</strong>' + outcome("Harness", score.harness, score.relative.harness, task.n) + '</div>'
      ).join("") +
      '<p class="note">' + sample + ' Each coloured mark is one correct decision.' + note +
      ' For each model, I’ve scaled the cost of the same work to $10 on the agent.' +
      (unknown ? ' Missing usage prevents a price comparison for Luna.' : '') + '</p>';
    link.href = "compare.html#luna-" + picker.value;
  }

  for (const key of Object.keys(measurements).sort()) picker.add(new Option(measurements[key].name, key));
  picker.value = "03";
  picker.addEventListener("change", compare);
  window.addEventListener("pageshow", compare);
  document.getElementById("pick-controls").hidden = false;
  compare();
})();

// A short replay of the public practice ticket. The offline checks compare
// these recorded outcomes with the same adapters used by the Python example.
(() => {
  const extra = document.getElementById("other-calls");
  const button = document.getElementById("run-quote");
  const tally = document.getElementById("quote-tally");
  const steps = [
    ["Check the counter and mobile app", "All five prices agree with the original function."],
    ["Put the weight first", "The counter charges 35p too little. The app supplies the zone twice, once as 2 and again as zone=3."],
    ["Check a 10 kg parcel", "Both callers now get 305p. The original five checks still pass. None asks for tracking."],
    ["Try charging £2 only above 10 kg", "At exactly 10 kg in zone 2 the price is £5.50 plus £2 for tracking. I’ve saved this version."],
    ["Restore the saved version", "The other seven calls still pass. At exactly 10 kg I’d now be undercharging by £1."],
    ["Start again", "The saved version charges £2 from 10 kg upwards. All eight calls here pass again."],
  ];
  let step = 0;

  function replay() {
    const swapped = step < 2;
    document.getElementById("argument-order").textContent = swapped ? "zone, weight=1" : "weight, zone=1";
    extra.hidden = step === 0;
    const rows = Array.from(extra.tBodies[0].rows);
    let passed = 5;
    let total = 5;
    for (const row of rows) {
      const [, expected, got] = row.cells;
      row.hidden = got.dataset.boundary !== undefined && step < 3;
      if (extra.hidden || row.hidden) continue;
      const recorded = swapped ? got.dataset.swap : step === 4 ? got.dataset.boundary : null;
      got.textContent = recorded ?? expected.textContent;
      const match = got.textContent === expected.textContent;
      got.classList.toggle("miss", !match);
      if (match) passed++;
      total++;
    }
    tally.textContent = passed + " of " + total + " passed";
    tally.classList.toggle("miss", passed !== total);
    button.textContent = steps[step][0];
    document.getElementById("quote-result").textContent = steps[step][1];
  }

  button.addEventListener("click", () => {
    step = (step + 1) % steps.length;
    replay();
  });
  replay();
  button.hidden = false;
})();

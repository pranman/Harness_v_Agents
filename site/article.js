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

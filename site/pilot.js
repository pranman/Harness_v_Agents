// Both tables remain readable without scripts. Draw each bar from its visible counts.
(() => {
  const totals = document.getElementById("pilot-totals");
  const repeats = document.getElementById("pilot-repeats");
  const picker = document.getElementById("repeat-filter");
  for (const row of totals.tBodies[0].rows) {
    const bar = document.createElement("span");
    bar.className = "score-bar";
    bar.setAttribute("aria-hidden", "true");
    for (const cell of Array.from(row.cells).slice(1)) {
      const segment = document.createElement("span");
      segment.style.flex = String(parseInt(cell.textContent, 10));
      bar.append(segment);
    }
    row.cells[0].append(bar);
  }
  function show(repeat) {
    totals.hidden = repeat;
    repeats.hidden = !repeat;
    picker.children[0].setAttribute("aria-pressed", !repeat);
    picker.children[1].setAttribute("aria-pressed", repeat);
  }
  picker.children[0].addEventListener("click", () => show(false));
  picker.children[1].addEventListener("click", () => show(true));
  picker.hidden = false;
  show(false);
})();

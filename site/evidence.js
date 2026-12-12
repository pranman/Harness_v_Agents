// Interpret the public fixtures. The numbers themselves come from record.js.
(() => {
  const get = id => document.getElementById(id);
  const names = { A: "Agent", B: "Harness", C: "Tool", D: "Script" };
  const grades = { automatic: "Automatic", review: "Review", failure: "Failed", unsafe: "Unsafe" };
  const notes = {
    batch: "This batch has a thousand files but only one service. It shows how a tool handles scale. Each repeat still counts as one assignment.",
    harbour: "A’s second attempt duplicated a one-penny charge and the customer lookup. C’s first build referred a supported call instead of migrating it. The grader distinguishes unsafe edits from missed work.",
    market: "The import uses an alias. C’s first build migrates the £5 charge but leaves the supported eight-pence lookup behind. A partial migration fails this ticket.",
    station: "The variable total might be in pence or pounds. B’s first repeat leaves the variable alone but fails to flag it for review. The known £7.01 should still migrate.",
    renewal: "A new-style charge is already present. Preserve it, reuse the Decimal import and migrate a separate zero-pence call exactly once.",
    donation: "The contract only covers GBP. B’s second repeat changes a euro payment. Even a plausible conversion is unsafe outside the agreed scope.",
    parcel: "The battery must stay untouched. C’s first build handles the large payment in one file but misses the supported lookup in the second.",
    studio: "No one has identified the gateway object. Every approach correctly asks a person to check it. Each referral still counts in the total workload.",
    kiosk: "A late branch adds two supported calls using an alias and an unrelated battery. Check the full branch before counting a successful reuse."
  };
  const select = get("ticket");
  function addRow(id, arm) {
    const row = get(id).insertRow();
    const heading = document.createElement("th");
    heading.scope = "row";
    const name = document.createElement("span");
    name.textContent = " · " + names[arm];
    heading.append(arm, name);
    row.append(heading);
    return row;
  }

  function showTicket() {
    const ticket = rehearsal.tickets[select.selectedIndex];
    const outcomes = rehearsal.outcomes.filter(row => row.ticket === ticket.id);
    get("grades").replaceChildren();
    for (const arm of Object.keys(names)) {
      const row = addRow("grades", arm);
      for (let repeat = 1; repeat <= rehearsal.repeats; repeat++) {
        const { grade } = outcomes.find(o => o.repeat === repeat && o.arm === arm);
        const badge = document.createElement("span");
        badge.className = grade;
        badge.textContent = grades[grade];
        row.insertCell().append(badge);
      }
    }
    get("case-size").textContent = ticket.files.toLocaleString("en-GB") +
      (ticket.files === 1 ? " file · " : " files · ") + ticket.calls.toLocaleString("en-GB") +
      (ticket.calls === 1 ? " call site" : " call sites");
    get("case-caption").textContent = "Saved grades for " + ticket.id;
    get("case-prompt").textContent = notes[ticket.id];
  }

  for (const arm of Object.keys(names)) {
    const rows = rehearsal.outcomes.filter(o => o.arm === arm);
    const row = addRow("grade-totals", arm);
    for (const grade of Object.keys(grades)) {
      row.insertCell().textContent = rows.filter(o => o.grade === grade).length;
    }
    row.insertCell().textContent = rows.length;
  }
  rehearsal.tickets.forEach(({ id }, i) => {
    const title = id[0].toUpperCase() + id.slice(1);
    select.add(new Option(String(i + 1).padStart(2, "0") + " · " + title, id));
  });
  select.value = "harbour";
  select.addEventListener("change", showTicket);
  get("next-ticket").addEventListener("click", () => {
    select.selectedIndex = (select.selectedIndex + 1) % select.length;
    showTicket();
  });
  showTicket();
  get("grade-table").hidden = false;
  get("replay").hidden = false;
})();

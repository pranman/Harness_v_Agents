// Interpret the public fixtures. The numbers themselves come from record.js.
(() => {
  const get = id => document.getElementById(id);
  const names = { A: "Agent", B: "Harness", C: "Tool", D: "Script" };
  const grades = { automatic: "Automatic", review: "Review", failure: "Failed", unsafe: "Unsafe" };
  const notes = {
    batch: "I counted the 1,000 files as one assignment in each run. They all belong to the same service.",
    harbour: "On the second run A looked up the customer twice and charged a penny each time. On the first run C asked for a review of a payment it could have converted. I counted the extra charge as unsafe and the missed change as a failure.",
    market: "This service imports the library under another name. On the first run C converted the £5 payment and missed the eight-pence call that looks up the customer.",
    station: "I couldn’t tell whether total was in pence or pounds. On the first run B left it alone but missed the request for review. The other payment was for £7.01.",
    renewal: "One call already used the new API. All four approaches left it alone, reused the Decimal import and converted the zero-pence payment once.",
    donation: "I’d limited the change to payments in pounds. On the second run B changed a euro payment, so I counted it as unsafe.",
    parcel: "On the first run C converted the large payment in one file and missed the payment with a customer lookup in the other. The battery also has a charge method, which I wanted left alone.",
    studio: "I couldn’t tell which library gateway belonged to. All four approaches flagged it for review both times.",
    kiosk: "A late branch used an alias for the payments library. All four approaches converted both payments and left the battery alone."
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

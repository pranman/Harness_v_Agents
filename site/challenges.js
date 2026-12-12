(() => {
  const get = id => document.getElementById(id);
  const menu = get("menu");
  const nav = get("navigation");
  menu.hidden = false;
  nav.classList.add("collapsible");
  function openMenu(open) {
    menu.setAttribute("aria-expanded", open);
    nav.classList.toggle("expanded", open);
  }
  menu.addEventListener("click", () => openMenu(!nav.classList.contains("expanded")));
  nav.addEventListener("click", () => openMenu(false));
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && nav.classList.contains("expanded")) {
      openMenu(false);
      menu.focus();
    }
  });

  const topics = document.querySelector(".topics");
  const filters = topics.querySelectorAll("button");
  const chapters = Array.from(document.querySelectorAll(".chapter"));
  function filter(selected) {
    let matches = 0;
    for (const button of filters) button.setAttribute("aria-pressed", button === selected);
    for (const chapter of chapters) {
      chapter.hidden = selected !== filters[0] && chapter.dataset.topic !== selected.textContent;
      if (!chapter.hidden) matches++;
    }
    get("match-count").textContent = matches + " chapters";
  }
  topics.hidden = false;
  for (const button of filters) button.addEventListener("click", () => filter(button));
  filter(filters[0]);
  function followLink() {
    const chapter = chapters.find(section => "#" + section.id === location.hash);
    if (!chapter) return;
    filter(filters[0]);
    chapter.open = true;
    chapter.scrollIntoView({ block: "start" });
  }
  window.addEventListener("hashchange", followLink);
  followLink();

  const advice = {
    stable: "Try a small script first. Freeze its rules, test the fresh case and count every referral. Keep it only if it meets the quality bar and saves enough time.",
    once: "Make the focused fix and keep a regression test. Revisit the investment if a second independent ticket arrives.",
    variable: "Give the agent a repeatable way to collect evidence and run the check. Ask a person to resolve new exceptions before expanding the rules.",
    sensitive: "Automate the checks in a disposable copy. Keep a human approval step before any real change, and specify what should stop the trial."
  };
  function advise() {
    get("suggestion").textContent = advice[get("recurs").value];
    get("plan-status").textContent = "";
  }
  get("decision").hidden = false;
  get("recurs").addEventListener("change", advise);
  advise();
  const fields = [get("work"), get("guard"), get("holdout")];
  let edited = false;
  for (const field of fields) field.addEventListener("input", () => {
    edited = true;
    get("plan-status").textContent = "";
  });
  for (const chapter of chapters) {
    const use = chapter.querySelector("button");
    use.hidden = false;
    use.addEventListener("click", () => {
      if (edited && !window.confirm("Replace your current draft with this example?")) return;
      get("work").value = chapter.querySelector("summary strong").textContent;
      get("guard").value = chapter.querySelector(".check").textContent.replace(/^Check /, "");
      get("holdout").value = chapter.querySelector(".fresh").textContent.replace(/^Next ticket /, "");
      edited = false;
      get("work").focus({preventScroll: true});
      get("plan").scrollIntoView({block: "start"});
      get("plan-status").textContent = "Example loaded. Adapt it to your own ticket.";
    });
  }

  get("save-plan").addEventListener("click", () => {
    const empty = fields.find(field => !field.value.trim());
    if (empty) {
      empty.focus();
      get("plan-status").textContent = "Complete the empty field to save your plan.";
      return;
    }
    const sections = fields.map(field => field.labels[0].textContent + "\n" + field.value.trim());
    sections.unshift("Harness v Agents · Test plan");
    sections.push(get("recurs").selectedOptions[0].textContent + "\n" + get("suggestion").textContent);
    sections.push("What to record\nSetup, execution, review, repairs and upkeep. Count automatic completions, referrals, failures and unsafe edits separately. Stop on an unsafe edit.");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([sections.join("\n\n") + "\n"], { type: "text/plain;charset=utf-8" }));
    link.download = "ticket-test-plan.txt";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    get("plan-status").textContent = "Your plan is ready as a plain text file.";
  });
})();

(() => {
  const get = id => document.getElementById(id);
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
    get("match-count").textContent = matches + (matches === 1 ? " chapter" : " chapters");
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
    stable: "I’d try a small script on the case I kept aside, without changing its rules. How often would I still need to step in, and how much time would I save if it got the job right?",
    once: "For a one-off I’d fix the problem and keep the regression test. If another ticket came in, I’d look at how much of the first fix I could use again.",
    variable: "I’d try automating the part that stays the same, like collecting the logs or running a test. I’d review a new exception before adding a rule for it.",
    sensitive: "I’d run the checks on a disposable copy and agree when to stop the trial. I’d leave approval of any real change to a person."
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
      get("plan-status").textContent = "Example copied to this draft.";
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
    sections.push("What to record\nTime and cost of setup, execution, review, repairs and upkeep. Separate counts for automatic completions, referrals, failures and unsafe edits. The trial stops on an unsafe edit.");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([sections.join("\n\n") + "\n"], { type: "text/plain;charset=utf-8" }));
    link.download = "ticket-test-plan.txt";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    get("plan-status").textContent = "Your plan is ready as a plain text file.";
  });
})();

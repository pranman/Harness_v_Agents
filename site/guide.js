// The writing and examples are readable even if scripting is disabled.
(() => {
  const get = id => document.getElementById(id);
  const panels = Array.from(document.querySelectorAll("#lesson article"));
  const steps = get("step-nav");
  const back = get("previous");
  const next = get("next");
  let index = 0;

  function display(step, focus) {
    index = step;
    panels.forEach((panel, i) => {
      panel.hidden = i !== step;
      steps.children[i].setAttribute("aria-pressed", i === step);
    });
    back.disabled = step === 0;
    next.textContent = ["See the patch →", "Run checks →", "See referrals →", "Try late branch →", "Start again ↺"][step];
    get("position").textContent = (step + 1) + " / " + panels.length;
    if (focus) {
      panels[step].querySelector("h2").focus({preventScroll: true});
      steps.scrollIntoView({block: "start"});
    }
  }

  panels.forEach((panel, step) => {
    const button = document.createElement("button");
    const num = document.createElement("span");
    num.textContent = String(step + 1).padStart(2, "0");
    button.append(num, panel.dataset.step);
    button.setAttribute("aria-label", panel.dataset.step);
    button.addEventListener("click", () => display(step, false));
    steps.append(button);
  });
  steps.hidden = false;
  back.closest(".transport").hidden = false;
  back.addEventListener("click", () => display(index - 1, true));
  next.addEventListener("click", () => display((index + 1) % panels.length, true));
  display(0, false);

  const choices = document.querySelector(".choices");
  choices.hidden = false;
  for (const choice of choices.children) {
    choice.addEventListener("click", () => {
      for (const button of choices.children) button.setAttribute("aria-pressed", button === choice);
      document.querySelector(".reply").textContent = choice.dataset.answer === "block"
        ? "There are two calls to create_charge for the same customer. Removing the second would leave one payment of £12.99."
        : "The checkout runs, but the customer pays £12.99 twice. The receipt log shows both charges.";
    });
  }
})();

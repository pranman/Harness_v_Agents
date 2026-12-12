// These are views of the public eight-line example, never the held-out logs.
(() => {
  const controls = document.getElementById("views");
  const caption = document.getElementById("log-status");
  const lines = document.querySelectorAll(".log li");
  const views = [
    { keep: null, caption: caption.textContent },
    { keep: [1, 4, 5, 6, 8], caption: "A · All errors in build 42. The model also received the successful attempt IDs cache@2 and schema@2." },
    { keep: [3, 4, 6, 8], caption: "B · Only the records used by publish@1, including the successful cache retry." }
  ];
  Array.from(controls.children).forEach((button, i) => {
    button.addEventListener("click", () => {
      const {keep, caption: text} = views[i];
      for (const line of lines) line.hidden = keep !== null && !keep.includes(line.value);
      for (const option of controls.children) option.setAttribute("aria-pressed", button === option);
      caption.textContent = text;
    });
  });
  controls.hidden = false;
})();

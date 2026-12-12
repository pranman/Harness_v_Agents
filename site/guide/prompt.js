for (const text of document.querySelectorAll(".language-prompt, .language-reply")) {
  const block = text.closest("pre");
  const actions = document.createElement("div");
  actions.className = "prompt-actions";
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = text.matches(".language-prompt") ? "Copy prompt" : "Copy reply";
  const status = document.createElement("span");
  status.setAttribute("role", "status");
  actions.append(button, status);
  block.before(actions);

  button.addEventListener("click", async () => {
    status.textContent = "";
    try {
      await navigator.clipboard.writeText(text.textContent.trim());
      status.textContent = "Copied";
    } catch {
      // Local HTTP previews may have no clipboard API. Keep the selection
      // available for the browser's own Copy command if automatic copying fails.
      block.focus({ preventScroll: true });
      const selection = window.getSelection();
      selection.selectAllChildren(text);
      status.textContent = "Text selected. Use Copy or press Ctrl+C or ⌘C.";
      try {
        if (!document.execCommand("copy")) return;
      } catch {
        return;
      }
      selection.removeAllRanges();
      button.focus({ preventScroll: true });
      status.textContent = "Copied";
    }
  });
}

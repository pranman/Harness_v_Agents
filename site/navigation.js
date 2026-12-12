(() => {
  // Redirect only the old guide's own published anchors. The links work
  // without scripting, and replace keeps the browser Back button usable.
  function followBookmark() {
    const target = document.getElementById(location.hash.slice(1));
    if (target?.matches("a.moved")) location.replace(target.href);
    if (target?.matches("details")) target.open = true;
  }
  window.addEventListener("hashchange", followBookmark);
  followBookmark();

  const menu = document.getElementById("menu");
  const nav = document.getElementById("navigation");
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
})();

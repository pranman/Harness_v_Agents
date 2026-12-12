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
    get("match-count").textContent = matches + (matches === 1 ? " prompt" : " prompts");
  }
  topics.hidden = false;
  for (const button of filters) button.addEventListener("click", () => filter(button));
  filter(filters[0]);
  function followLink() {
    const chapter = chapters.find(section => "#" + section.id === location.hash);
    if (!chapter) return;
    if (chapter.hidden) filter(filters[0]);
    chapter.open = true;
    chapter.scrollIntoView({ block: "start" });
  }
  // A second visit to the same fragment won't fire hashchange.
  for (const link of document.querySelectorAll('a[href^="#chapter-"]')) {
    link.addEventListener("click", () => {
      if (link.hash === location.hash) followLink();
    });
  }
  window.addEventListener("hashchange", followLink);
  followLink();
})();

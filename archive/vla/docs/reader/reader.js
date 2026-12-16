const modeButtons = [...document.querySelectorAll(".mode")];
const estimateProgress = document.querySelector(".progress span");
const outlineLinks = [...document.querySelectorAll(".outline a")];
const outlinedSections = outlineLinks.map(link => document.querySelector(link.hash));
const sidebar = document.querySelector(".sidebar");
const sidebarToggle = document.querySelector(".sidebar-toggle");
const dialog = document.querySelector(".search-dialog");
const searchButton = document.querySelector(".search-button");
const searchInput = document.querySelector("#paper-search");
const searchStatus = document.querySelector(".search-status");
const searchResults = document.querySelector(".search-results");
const indexedBlocks = [...document.querySelectorAll("[data-index]")].map(node => ({
  id: node.id,
  section: node.dataset.index,
  text: node.textContent.replace(/\s+/g, " ").trim(),
  segments: [...node.querySelectorAll("[data-language]")].map(item => item.textContent.trim())
}));

function translate(zh, en) {
  return document.body.dataset.mode === "en" ? en : zh;
}

function setMode(mode) {
  if (!modeButtons.some(button => button.dataset.mode === mode)) return;
  document.body.dataset.mode = mode;
  document.documentElement.lang = mode === "en" ? "en" : "zh-CN";
  for (const button of modeButtons) {
    button.setAttribute("aria-pressed", String(button.dataset.mode === mode));
  }
  for (const label of document.querySelectorAll("[data-label-en]")) {
    label.textContent = translate(label.dataset.labelZh, label.dataset.labelEn);
  }
  searchInput.placeholder = translate("输入术语或章节，例如 RTC", "Find a term or section, e.g. RTC");
  searchInput.setAttribute("aria-label", translate("搜索论文", "Search the manuscript"));
  if (dialog.open) renderSearch();
  try {
    localStorage.setItem("embodied-profile-language", mode);
  } catch {
    // Local-file or restricted browser sessions can still use all reading modes.
  }
  queueReadingUpdate();
}

function toggleOutline(expanded) {
  sidebar.dataset.expanded = String(expanded);
  sidebarToggle.setAttribute("aria-expanded", String(expanded));
}

let updatePending = false;
function queueReadingUpdate() {
  if (updatePending) return;
  updatePending = true;
  requestAnimationFrame(() => {
    const currentScroll = window.scrollY;
    const scrollable = document.documentElement.scrollHeight - window.innerHeight;
    estimateProgress.style.width = scrollable > 0 ? Math.min(100, currentScroll * 100 / scrollable) + "%" : "0%";
    let current = -1;
    for (const [index, section] of outlinedSections.entries()) {
      if (section.getBoundingClientRect().top <= 144) current = index;
    }
    for (const [index, link] of outlineLinks.entries()) {
      if (index === current) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    }
    updatePending = false;
  });
}

function describeMatch(text, query) {
  const index = text.toLowerCase().indexOf(query);
  const start = Math.max(0, index - 28);
  const end = Math.min(text.length, Math.max(index, 0) + 125);
  return (start > 0 ? "…" : "") + text.slice(start, end) + (end < text.length ? "…" : "");
}

function renderSearch() {
  const query = searchInput.value.trim().toLowerCase();
  searchResults.replaceChildren();
  if (!query) {
    searchStatus.textContent = translate("可搜索中文标题、英文术语、表格和参考文献。", "Search Chinese and English headings, text, tables, and references.");
    return;
  }
  const matches = indexedBlocks.filter(block => block.text.toLowerCase().includes(query));
  const visibleMatches = matches.slice(0, 16);
  searchStatus.textContent = matches.length
    ? translate("显示 " + visibleMatches.length + " / " + matches.length + " 条匹配", visibleMatches.length + " of " + matches.length + " matching blocks")
    : translate("没有匹配项。", "No matches.");
  for (const block of visibleMatches) {
    const item = document.createElement("li");
    const link = document.createElement("a");
    const title = document.createElement("strong");
    const snippet = document.createElement("span");
    const matchText = block.segments.find(value => value.toLowerCase().includes(query)) || block.text;
    link.href = "#" + block.id;
    title.textContent = block.section;
    snippet.textContent = describeMatch(matchText, query);
    link.append(title, snippet);
    item.append(link);
    searchResults.append(item);
  }
}

function openSearch() {
  if (!dialog.open) dialog.showModal();
  renderSearch();
  searchInput.focus();
}

for (const button of modeButtons) button.addEventListener("click", () => setMode(button.dataset.mode));
sidebarToggle.addEventListener("click", () => toggleOutline(sidebar.dataset.expanded === "false"));
for (const link of outlineLinks) link.addEventListener("click", () => toggleOutline(false));
searchButton.addEventListener("click", openSearch);
searchInput.addEventListener("input", renderSearch);
searchResults.addEventListener("click", event => {
  if (event.target.closest("a")) dialog.close();
});
searchInput.addEventListener("keydown", event => {
  if (event.key === "Enter") searchResults.querySelector("a")?.click();
});
document.addEventListener("keydown", event => {
  const editable = event.target.closest("input, textarea, select, [contenteditable='true']");
  if (event.key === "/" && !editable && !dialog.open && !event.metaKey && !event.ctrlKey && !event.altKey) {
    event.preventDefault();
    openSearch();
  }
});
window.addEventListener("scroll", queueReadingUpdate, { passive: true });
window.addEventListener("resize", queueReadingUpdate);
window.addEventListener("hashchange", queueReadingUpdate);

let savedMode = "both";
try {
  savedMode = localStorage.getItem("embodied-profile-language") || savedMode;
} catch {
  // Storage is optional when the reader is opened directly from disk.
}
toggleOutline(false);
setMode(savedMode);
queueReadingUpdate();

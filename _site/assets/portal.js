(function () {
  const saved = localStorage.getItem("odl_theme");
  if (saved) document.documentElement.setAttribute("data-theme", saved);
  window.toggleTheme = function () {
    const cur = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", cur);
    localStorage.setItem("odl_theme", cur);
  };
  window.copyCode = function (btn) {
    const code = btn.closest(".code-wrap").querySelector("code").innerText;
    navigator.clipboard?.writeText(code).then(() => {
      const old = btn.textContent;
      btn.textContent = "Copied";
      setTimeout(() => (btn.textContent = old), 1400);
    });
  };
  window.getProgressMap = function () {
    try { return JSON.parse(localStorage.getItem("odl_progress_v1") || "{}"); }
    catch { return {}; }
  };
  window.setPageProgress = function (pageId, done) {
    const map = window.getProgressMap();
    if (done) map[pageId] = new Date().toISOString();
    else delete map[pageId];
    localStorage.setItem("odl_progress_v1", JSON.stringify(map));
    window.refreshProgressWidgets();
  };
  window.refreshProgressWidgets = function () {
    const map = window.getProgressMap();
    const cb = document.getElementById("lessonDoneCheckbox");
    if (cb) {
      const pid = cb.getAttribute("data-page-id");
      cb.checked = Boolean(map[pid]);
    }
    document.querySelectorAll("[data-progress-group]").forEach((el) => {
      const ids = (el.getAttribute("data-progress-ids") || "").split(",").filter(Boolean);
      const doneCount = ids.filter((id) => map[id]).length;
      const pct = ids.length ? Math.round((doneCount / ids.length) * 100) : 0;
      const fill = el.querySelector(".progress-bar-fill");
      const txt = el.querySelector(".progress-text");
      if (fill) fill.style.width = pct + "%";
      if (txt) txt.textContent = `${doneCount} از ${ids.length} (${pct}٪) — ذخیره محلی در مرورگر`;
    });
  };
  document.addEventListener("DOMContentLoaded", window.refreshProgressWidgets);
})();

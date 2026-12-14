// Search and type filter for file lists. Works without JS: every file is in the HTML.
(() => {
  const list = document.getElementById("files"); if (!list) return;
  const q = document.getElementById("q"), count = document.getElementById("count"), empty = document.querySelector(".empty");
  const rows = [...list.children], chips = [...document.querySelectorAll(".filter .chip")];
  let kind = "";
  const apply = () => {
    const words = q.value.toLowerCase().split(/\s+/).filter(Boolean); let n = 0;
    for (const r of rows) { const ok = (!kind || r.dataset.kind === kind) && words.every(w => r.dataset.q.includes(w)); r.hidden = !ok; n += ok; }
    count.textContent = `${n} of ${rows.length} files`; empty.hidden = n > 0;
  };
  q.addEventListener("input", apply);
  chips.forEach(c => c.addEventListener("click", () => { kind = c.dataset.kind; chips.forEach(x => x.setAttribute("aria-pressed", x === c)); apply(); }));
  apply();
})();

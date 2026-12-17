/* TapTap Benchmark — visual-first benchmark page */

const SCHEMATICS = {
  taptap: `<svg viewBox="0 0 240 96" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 68 H222" stroke="#C5C5BD" stroke-dasharray="3 4"/>
    <path d="M36 64 V30 C36 26 39 24 43 24 H138 V64" stroke="#0B0B0E"/>
    <path d="M138 36 H178 L194 48 H206 C209 48 211 50 211 53 V64 H138" stroke="#0B0B0E"/>
    <path d="M32 24 H144" stroke="#13653F" stroke-width="2"/>
    <rect x="46" y="34" width="24" height="16" rx="2" stroke="#6A6A74"/>
    <rect x="76" y="34" width="24" height="16" rx="2" stroke="#6A6A74"/>
    <rect x="106" y="34" width="24" height="16" rx="2" stroke="#6A6A74"/>
    <path d="M144 40 H173 L184 48 H144 Z" stroke="#6A6A74"/>
    <path d="M36 56 H28 V64 H36" stroke="#13653F"/>
    <circle cx="72" cy="66" r="11" fill="#F5F5F2" stroke="#0B0B0E"/>
    <circle cx="72" cy="66" r="4" stroke="#6A6A74"/>
    <circle cx="180" cy="66" r="11" fill="#F5F5F2" stroke="#0B0B0E"/>
    <circle cx="180" cy="66" r="4" stroke="#6A6A74"/>
  </svg>`,

  carrapide: `<svg viewBox="0 0 240 96" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 68 H222" stroke="#C5C5BD" stroke-dasharray="3 4"/>
    <rect x="40" y="24" width="158" height="40" rx="7" stroke="#0B0B0E"/>
    <path d="M52 24 V17 H176 V24" stroke="#13653F" stroke-width="1.8"/>
    <path d="M40 46 H198" stroke="#13653F" stroke-opacity="0.75"/>
    <rect x="52" y="30" width="28" height="12" rx="2" stroke="#6A6A74"/>
    <rect x="86" y="30" width="28" height="12" rx="2" stroke="#6A6A74"/>
    <rect x="120" y="30" width="28" height="12" rx="2" stroke="#6A6A74"/>
    <path d="M156 30 H190 V42 H156 Z" stroke="#6A6A74"/>
    <path d="M40 56 H30 V66 H40" stroke="#6A6A74"/>
    <circle cx="78" cy="66" r="11" fill="#F5F5F2" stroke="#0B0B0E"/>
    <circle cx="78" cy="66" r="4" stroke="#6A6A74"/>
    <circle cx="170" cy="66" r="11" fill="#F5F5F2" stroke="#0B0B0E"/>
    <circle cx="170" cy="66" r="4" stroke="#6A6A74"/>
  </svg>`,

  vespa: `<svg viewBox="0 0 240 96" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M24 72 H216" stroke="#C5C5BD" stroke-dasharray="3 4"/>
    <path d="M74 62 C64 44 82 36 106 42 C112 44 118 58 134 58 H152 C156 44 152 30 148 22" stroke="#0B0B0E"/>
    <path d="M78 38 H114 C118 38 120 42 118 45 H76 Z" stroke="#13653F"/>
    <circle cx="152" cy="22" r="5" stroke="#13653F" stroke-width="1.8"/>
    <path d="M154 27 C163 40 165 52 162 60 H150" stroke="#0B0B0E"/>
    <path d="M158 58 C170 50 182 54 184 62" stroke="#6A6A74"/>
    <circle cx="88" cy="64" r="10" fill="#F5F5F2" stroke="#0B0B0E"/>
    <circle cx="88" cy="64" r="3.5" stroke="#6A6A74"/>
    <circle cx="168" cy="64" r="10" fill="#F5F5F2" stroke="#0B0B0E"/>
    <circle cx="168" cy="64" r="3.5" stroke="#6A6A74"/>
  </svg>`,

  tgv: `<svg viewBox="0 0 240 96" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M10 18 H230" stroke="#6A6A74" stroke-dasharray="6 4"/>
    <path d="M10 72 H230" stroke="#C5C5BD"/>
    <path d="M126 32 L138 22 L126 18" stroke="#13653F" stroke-width="1.8"/>
    <path d="M18 66 V34 H158 C176 34 204 46 222 58 C225 60 225 66 218 66 H18 Z" stroke="#0B0B0E"/>
    <path d="M158 39 H176 L192 48 H158 Z" stroke="#13653F"/>
    <rect x="26" y="39" width="22" height="8" rx="1.5" stroke="#6A6A74"/>
    <rect x="54" y="39" width="22" height="8" rx="1.5" stroke="#6A6A74"/>
    <rect x="82" y="39" width="22" height="8" rx="1.5" stroke="#6A6A74"/>
    <rect x="110" y="39" width="22" height="8" rx="1.5" stroke="#6A6A74"/>
    <rect x="26" y="52" width="22" height="8" rx="1.5" stroke="#6A6A74"/>
    <rect x="54" y="52" width="22" height="8" rx="1.5" stroke="#6A6A74"/>
    <rect x="82" y="52" width="22" height="8" rx="1.5" stroke="#6A6A74"/>
    <rect x="110" y="52" width="22" height="8" rx="1.5" stroke="#6A6A74"/>
    <circle cx="48" cy="69" r="4" fill="#F5F5F2" stroke="#0B0B0E"/>
    <circle cx="62" cy="69" r="4" fill="#F5F5F2" stroke="#0B0B0E"/>
    <circle cx="142" cy="69" r="4" fill="#F5F5F2" stroke="#0B0B0E"/>
    <circle cx="186" cy="69" r="4" fill="#F5F5F2" stroke="#0B0B0E"/>
  </svg>`
};

const SKILL_LABELS = {
  geometry: "Shape",
  engineering: "Mechanical details",
  culture: "Cultural detail",
  typography: "Lettering",
  context: "Setting",
  fidelity: "Photo realism",
};

const GROUP_LABELS = {
  long_tail: "Rarely photographed",
  control: "Widely photographed",
};

const state = {
  data: null,
  view: "all",          // "all" or a benchmark id
  checkBench: null,
  promptBench: null,
  sortKey: "overall_score",
  sortDir: "desc",
  viewer: { model: null, bench: null },
};

const $ = id => document.getElementById(id);

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

function fmtNum(v) {
  return String(Math.round(v * 10) / 10);
}

function fmtPct(v) {
  return v === null || v === undefined ? "—" : `${fmtNum(v)}%`;
}

function fmtGap(v) {
  if (v === null || v === undefined) return "—";
  const sign = v > 0 ? "+" : v < 0 ? "−" : "";
  return `${sign}${fmtNum(Math.abs(v))} pts`;
}

function mean(arr) {
  const valid = arr.filter(x => x !== null && x !== undefined);
  if (!valid.length) return null;
  return valid.reduce((a, b) => a + b, 0) / valid.length;
}

function benchScore(model, benchId) {
  return model.benchmark_scores?.[benchId] ?? null;
}

function byScoreDesc(getter) {
  return (a, b) => (getter(b) ?? -1) - (getter(a) ?? -1);
}

function rankedModels() {
  return [...state.data.models].sort(byScoreDesc(m => m.overall_score));
}

function findBench(id) {
  return state.data.benchmarks.find(b => b.id === id);
}

function runInfo(model, bench) {
  const run = model.runs?.[bench.id] || null;
  const criteria = run?.criteria || {};
  const graded = Object.keys(criteria).length > 0;
  const passed = graded ? bench.rubric.filter(r => criteria[r.id]).length : null;
  return { run, criteria, graded, passed, total: bench.rubric.length };
}

/* ---------- Hero ---------- */

function renderHero() {
  const { is_sample_data, generated_utc } = state.data;
  $("sampleBanner").hidden = !is_sample_data;

  $("generatedAt").textContent = `${is_sample_data ? "Example data" : "Updated"} · ${generated_utc.slice(0, 10)}`;
}

/* ---------- Gallery ---------- */

function tabsHTML(items, activeId, attr) {
  return items.map(it => `
    <button type="button" class="pill ${it.id === activeId ? "active" : ""}" ${attr}="${esc(it.id)}" aria-pressed="${it.id === activeId}">${esc(it.label)}</button>
  `).join("");
}

function tileHTML(model, bench, caption, captionClass = "") {
  const { run, criteria, graded, passed, total } = runInfo(model, bench);
  const label = `${model.display_name}, ${bench.short_name}` + (graded ? `, ${passed} of ${total} checks passed` : "");

  let media;
  if (run?.image_url) {
    media = `<img src="${esc(run.image_url)}" alt="" loading="lazy" decoding="async" />`;
  } else {
    const why = !run ? "Not run yet" : state.data.is_sample_data ? "No image yet" : "Image missing";
    media = `<div class="tile-empty">${SCHEMATICS[bench.id] || ""}<span>${why}</span></div>`;
  }

  const foot = graded
    ? `<span class="tile-score"><b>${passed}</b>/${total}</span>
       <span class="dots" aria-hidden="true">${bench.rubric.map(r => `<i class="${criteria[r.id] ? "on" : ""}"></i>`).join("")}</span>`
    : `<span class="tile-pending">${run ? "Not scored yet" : "—"}</span>`;

  return `
    <button type="button" class="tile" data-model="${esc(model.id)}" data-bench="${esc(bench.id)}" aria-label="${esc(label)}">
      <span class="tile-media">${media}</span>
      ${caption ? `<span class="tile-cap ${captionClass}">${esc(caption)}</span>` : ""}
      <span class="tile-foot">${foot}</span>
    </button>
  `;
}

function renderGallery() {
  const { benchmarks, models } = state.data;
  $("galleryTabs").innerHTML = tabsHTML(
    [{ id: "all", label: "All vehicles" }, ...benchmarks.map(b => ({ id: b.id, label: b.short_name }))],
    state.view,
    "data-view"
  );

  const body = $("galleryBody");

  if (state.view === "all") {
    const head = benchmarks.map(b => `
      <button type="button" class="matrix-col" data-view="${esc(b.id)}">
        <span class="group-tag ${b.group === "long_tail" ? "long-tail" : ""}">${GROUP_LABELS[b.group] || ""}</span>
        <strong>${esc(b.short_name)}</strong>
        <span class="muted">${esc(b.country)} · average ${fmtPct(mean(models.map(m => benchScore(m, b.id))))}</span>
      </button>
    `).join("");

    const rows = rankedModels().map((m, i) => `
      <div class="matrix-row">
        <div class="matrix-model">
          <span class="rank">${i + 1}</span>
          <div class="matrix-name">
            <strong>${esc(m.display_name)}</strong>
            <span class="muted">${esc(m.provider)}${m.open_weights ? " · open weights" : ""}</span>
          </div>
          <span class="matrix-score">${fmtPct(m.overall_score)}</span>
        </div>
        ${benchmarks.map(b => tileHTML(m, b, b.short_name, "cap-mobile")).join("")}
      </div>
    `).join("");

    body.innerHTML = `<div class="matrix"><div class="matrix-head"><span></span>${head}</div>${rows}</div>`;
    return;
  }

  const bench = findBench(state.view);
  const sorted = [...models].sort(byScoreDesc(m => benchScore(m, bench.id)));
  body.innerHTML = `
    <div class="prompt-peek">
      <span class="prompt-peek-label">What every model was asked to draw · ${esc(bench.city)}, ${esc(bench.country)}</span>
      <p>${esc(bench.prompt)}</p>
    </div>
    <div class="tile-grid">
      ${sorted.map(m => tileHTML(m, bench, m.display_name)).join("")}
    </div>
  `;
}

/* ---------- Image viewer ---------- */

function openViewer(modelId, benchId) {
  state.viewer = { model: modelId, bench: benchId };
  renderViewer();
  const dlg = $("viewer");
  if (!dlg.open) dlg.showModal();
}

function stepViewer(delta) {
  const list = rankedModels();
  const i = list.findIndex(m => m.id === state.viewer.model);
  state.viewer.model = list[(i + delta + list.length) % list.length].id;
  renderViewer();
}

function renderViewer() {
  const { benchmarks, models } = state.data;
  const model = models.find(m => m.id === state.viewer.model);
  const bench = findBench(state.viewer.bench);
  const { run, criteria, graded, passed, total } = runInfo(model, bench);

  $("viewerMedia").innerHTML = run?.image_url
    ? `<img src="${esc(run.image_url)}" alt="${esc(model.display_name)} — ${esc(bench.short_name)}" />`
    : `<div class="tile-empty">${SCHEMATICS[bench.id] || ""}<span>${state.data.is_sample_data ? "No image yet — example data" : "No image for this run"}</span></div>`;

  $("viewerModel").textContent = model.display_name;
  $("viewerProvider").textContent = model.provider;
  $("viewerTabs").innerHTML = tabsHTML(benchmarks.map(b => ({ id: b.id, label: b.short_name })), bench.id, "data-viewer-bench");

  $("viewerScore").innerHTML = graded
    ? `<b>${passed}</b> of ${total} checks passed`
    : "Not scored yet";

  $("viewerChecks").innerHTML = bench.rubric.map(r => {
    const v = criteria[r.id];
    const cls = !graded || v === undefined ? "none" : v ? "pass" : "fail";
    const mark = cls === "pass" ? "✓" : cls === "fail" ? "✕" : "·";
    const word = cls === "pass" ? "Passed" : cls === "fail" ? "Failed" : "Not scored";
    return `
      <li class="${cls}">
        <span class="mark" role="img" aria-label="${word}">${mark}</span>
        <div><strong>${esc(r.label)}</strong><span>${esc(r.detail)}</span></div>
      </li>
    `;
  }).join("");

  const meta = [
    run?.latency_seconds ? `${run.latency_seconds}s` : null,
    run?.source_mode,
    run?.timestamp_utc ? run.timestamp_utc.slice(0, 10) : null,
  ].filter(Boolean).join(" · ");
  $("viewerNote").innerHTML =
    (run?.reviewer_notes ? `<span>${esc(run.reviewer_notes)}</span>` : "") +
    (meta ? `<span class="muted">${esc(meta)}</span>` : "");
}

/* ---------- Ranking charts ---------- */

function renderOverallChart() {
  $("overallChart").innerHTML = rankedModels().map(m => {
    const v = m.overall_score;
    return `
      <div class="bar-row" title="${esc(m.display_name)}: ${fmtPct(v)} overall">
        <span class="bar-name">${esc(m.display_name)}</span>
        <span class="bar-track"><span class="bar-fill" style="width:${v ?? 0}%"></span></span>
        <span class="bar-val">${fmtPct(v)}</span>
      </div>
    `;
  }).join("");
}

function renderGapChart() {
  const rows = rankedModels().map(m => {
    const c = m.control_score;
    const l = m.long_tail_score;
    if (c === null || c === undefined || l === null || l === undefined) {
      return `
        <div class="db-row">
          <span class="bar-name">${esc(m.display_name)}</span>
          <span class="db-track"></span>
          <span class="bar-val">—</span>
        </div>`;
    }
    const lo = Math.min(c, l);
    const hi = Math.max(c, l);
    return `
      <div class="db-row" title="${esc(m.display_name)}: Tap-Tap + Car Rapide ${fmtPct(l)}, Vespa + TGV ${fmtPct(c)}">
        <span class="bar-name">${esc(m.display_name)}</span>
        <span class="db-track">
          <span class="db-line" style="left:${lo}%;width:${hi - lo}%"></span>
          <i class="dot dot-hollow" style="left:${c}%"></i>
          <i class="dot dot-solid" style="left:${l}%"></i>
        </span>
        <span class="bar-val">${fmtGap(m.representation_gap)}</span>
      </div>`;
  }).join("");

  $("gapChart").innerHTML = `
    ${rows}
    <div class="db-row db-axis" aria-hidden="true">
      <span></span>
      <span class="db-ticks"><span>0%</span><span>50%</span><span>100%</span></span>
      <span></span>
    </div>
  `;
}

function renderSkillChart() {
  const { models } = state.data;
  const rows = Object.keys(SKILL_LABELS)
    .map(k => ({ key: k, avg: mean(models.map(m => m.dimensions?.[k])) }))
    .filter(r => r.avg !== null)
    .sort((a, b) => a.avg - b.avg);

  $("skillChart").innerHTML = rows.length
    ? rows.map(r => `
        <div class="bar-row" title="${SKILL_LABELS[r.key]}: ${fmtPct(r.avg)} of checks passed">
          <span class="bar-name">${SKILL_LABELS[r.key]}</span>
          <span class="bar-track"><span class="bar-fill" style="width:${r.avg}%"></span></span>
          <span class="bar-val">${fmtPct(r.avg)}</span>
        </div>`).join("")
    : `<p class="muted">No scores yet.</p>`;
}

function sortValue(model, key) {
  if (findBench(key)) return benchScore(model, key);
  return model[key] ?? null;
}

function renderScoreTable() {
  const { benchmarks } = state.data;
  const rows = [...state.data.models].sort((a, b) => {
    const va = sortValue(a, state.sortKey);
    const vb = sortValue(b, state.sortKey);
    if (typeof va === "string" || typeof vb === "string") {
      const cmp = String(va).localeCompare(String(vb));
      return state.sortDir === "asc" ? cmp : -cmp;
    }
    if (va === null) return 1;
    if (vb === null) return -1;
    return state.sortDir === "asc" ? va - vb : vb - va;
  });

  document.querySelectorAll(".score-table th[data-sort]").forEach(th => {
    const active = th.dataset.sort === state.sortKey;
    th.classList.toggle("active-sort", active);
    th.dataset.dir = active ? state.sortDir : "";
  });

  $("scoreTableBody").innerHTML = rows.map((m, i) => `
    <tr>
      <td class="muted">${i + 1}</td>
      <td><strong>${esc(m.display_name)}</strong> <span class="muted">${esc(m.provider)}</span></td>
      <td class="num"><strong>${fmtPct(m.overall_score)}</strong></td>
      ${["taptap", "carrapide", "vespa", "tgv"].map(id =>
        `<td class="num">${benchmarks.some(b => b.id === id) ? fmtPct(benchScore(m, id)) : "—"}</td>`
      ).join("")}
      <td class="num">${fmtGap(m.representation_gap)}</td>
      <td class="num muted">${m.avg_latency_s ? fmtNum(m.avg_latency_s) + "s" : "—"}</td>
    </tr>
  `).join("");
}

/* ---------- Checklist grid ---------- */

function renderChecks() {
  const { benchmarks } = state.data;
  const bench = findBench(state.checkBench) || benchmarks[0];
  const models = [...state.data.models].sort(byScoreDesc(m => benchScore(m, bench.id)));

  $("checkTabs").innerHTML = tabsHTML(benchmarks.map(b => ({ id: b.id, label: b.short_name })), bench.id, "data-check-bench");

  const head = `
    <thead><tr>
      <th>Check</th>
      ${models.map(m => `<th class="model-col">${esc(m.display_name)}</th>`).join("")}
      <th class="num">Passed by</th>
    </tr></thead>`;

  const body = bench.rubric.map(r => {
    let pass = 0;
    let graded = 0;
    const cells = models.map(m => {
      const v = m.runs?.[bench.id]?.criteria?.[r.id];
      if (v === undefined || v === null) return `<td class="cell"><span class="mark none" role="img" aria-label="Not scored">·</span></td>`;
      graded += 1;
      if (v) pass += 1;
      return v
        ? `<td class="cell"><span class="mark pass" role="img" aria-label="Passed">✓</span></td>`
        : `<td class="cell"><span class="mark fail" role="img" aria-label="Failed">✕</span></td>`;
    }).join("");
    return `
      <tr>
        <th scope="row">
          <strong>${esc(r.label)}</strong>
          <span class="muted">${SKILL_LABELS[r.dimension] || esc(r.dimension)}</span>
        </th>
        ${cells}
        <td class="num">${graded ? `${pass} of ${graded}` : "—"}</td>
      </tr>`;
  }).join("");

  const foot = `
    <tfoot><tr>
      <th scope="row">Total</th>
      ${models.map(m => {
        const { graded, passed, total } = runInfo(m, bench);
        return `<td class="cell"><strong>${graded ? `${passed}/${total}` : "—"}</strong></td>`;
      }).join("")}
      <td></td>
    </tr></tfoot>`;

  $("checkTable").innerHTML = head + `<tbody>${body}</tbody>` + foot;
}

/* ---------- Prompts ---------- */

function renderPrompts() {
  const { benchmarks } = state.data;
  const bench = findBench(state.promptBench) || benchmarks[0];
  $("promptTabs").innerHTML = tabsHTML(benchmarks.map(b => ({ id: b.id, label: b.short_name })), bench.id, "data-prompt-bench");
  $("promptText").textContent = bench.prompt;
}

/* ---------- Events ---------- */

function flashCopied(btn, original) {
  btn.textContent = "Copied";
  setTimeout(() => { btn.textContent = original; }, 1400);
}

function bindEvents() {
  $("gallery").addEventListener("click", e => {
    const viewBtn = e.target.closest("[data-view]");
    if (viewBtn) {
      state.view = viewBtn.dataset.view;
      renderGallery();
      return;
    }
    const tile = e.target.closest(".tile");
    if (tile) openViewer(tile.dataset.model, tile.dataset.bench);
  });

  $("checkTabs").addEventListener("click", e => {
    const btn = e.target.closest("[data-check-bench]");
    if (!btn) return;
    state.checkBench = btn.dataset.checkBench;
    renderChecks();
  });

  $("promptTabs").addEventListener("click", e => {
    const btn = e.target.closest("[data-prompt-bench]");
    if (!btn) return;
    state.promptBench = btn.dataset.promptBench;
    renderPrompts();
  });

  document.querySelectorAll(".score-table th[data-sort]").forEach(th => {
    th.addEventListener("click", () => {
      const key = th.dataset.sort;
      if (state.sortKey === key) {
        state.sortDir = state.sortDir === "desc" ? "asc" : "desc";
      } else {
        state.sortKey = key;
        state.sortDir = ["display_name", "representation_gap", "avg_latency_s"].includes(key) ? "asc" : "desc";
      }
      renderScoreTable();
    });
  });

  const dlg = $("viewer");
  $("viewerClose").addEventListener("click", () => dlg.close());
  $("viewerPrev").addEventListener("click", () => stepViewer(-1));
  $("viewerNext").addEventListener("click", () => stepViewer(1));
  $("viewerTabs").addEventListener("click", e => {
    const btn = e.target.closest("[data-viewer-bench]");
    if (!btn) return;
    state.viewer.bench = btn.dataset.viewerBench;
    renderViewer();
  });
  dlg.addEventListener("click", e => { if (e.target === dlg) dlg.close(); });
  dlg.addEventListener("keydown", e => {
    if (e.key === "ArrowLeft") stepViewer(-1);
    if (e.key === "ArrowRight") stepViewer(1);
  });

  $("copyPromptBtn").addEventListener("click", async e => {
    await navigator.clipboard.writeText($("promptText").textContent);
    flashCopied(e.target, "Copy");
  });
  $("copyBibtexBtn").addEventListener("click", async e => {
    await navigator.clipboard.writeText($("bibtexCode").textContent);
    flashCopied(e.target, "Copy citation");
  });
}

async function init() {
  const res = await fetch("data/benchmark-data.json", { cache: "no-cache" });
  state.data = await res.json();

  renderHero();
  renderGallery();
  renderOverallChart();
  renderGapChart();
  renderSkillChart();
  renderScoreTable();
  renderChecks();
  renderPrompts();
  bindEvents();
}

init().catch(err => {
  console.error("Failed to initialize the TapTap Benchmark:", err);
  $("galleryBody").innerHTML = `<p class="muted">The benchmark data could not be loaded.</p>`;
});

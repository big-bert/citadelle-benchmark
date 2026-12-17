/* Citadelle Benchmark — output-first page: each model's own render, then the figures. */

const MODEL_VIEWER_SRC = "https://unpkg.com/@google/model-viewer@4/dist/model-viewer.min.js";

const PLACEHOLDERS = {
  "citadelle": `<svg viewBox="0 0 240 96" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
  <path d="M10 84 C50 70 70 60 96 58 H186 C204 62 220 74 232 84" stroke="#C5C5BD" stroke-dasharray="3 4"/>
  <path d="M70 60 V30 L112 22 V60" stroke="#0B0B0E"/>
  <path d="M112 60 V26 H176 V60" stroke="#0B0B0E"/>
  <path d="M176 60 V34 L196 40 V62" stroke="#0B0B0E"/>
  <path d="M112 26 L124 16 H164 L176 26" stroke="#13653F"/>
  <path d="M124 38 H130 M140 38 H146 M156 38 H162 M124 48 H130 M140 48 H146 M156 48 H162 M82 42 H88 M96 40 H102" stroke="#6A6A74"/>
</svg>`,
  "tap-tap": `<svg viewBox="0 0 240 96" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
  <path d="M18 68 H222" stroke="#C5C5BD" stroke-dasharray="3 4"/>
  <path d="M36 64 V30 C36 26 39 24 43 24 H138 V64" stroke="#0B0B0E"/>
  <path d="M138 36 H178 L194 48 H206 C209 48 211 50 211 53 V64 H138" stroke="#0B0B0E"/>
  <path d="M32 24 H144" stroke="#13653F" stroke-width="2"/>
  <rect x="46" y="34" width="24" height="16" rx="2" stroke="#6A6A74"/>
  <rect x="76" y="34" width="24" height="16" rx="2" stroke="#6A6A74"/>
  <rect x="106" y="34" width="24" height="16" rx="2" stroke="#6A6A74"/>
  <path d="M144 40 H173 L184 48 H144 Z" stroke="#6A6A74"/>
  <circle cx="72" cy="66" r="11" fill="#F5F5F2" stroke="#0B0B0E"/>
  <circle cx="180" cy="66" r="11" fill="#F5F5F2" stroke="#0B0B0E"/>
</svg>`,
};

const state = { data: null, subject: null, sortKey: null, sortDir: "desc", viewer: null };

const $ = id => document.getElementById(id);

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

const fmtCost = v => (v === null || v === undefined ? "—" : `$${Number(v).toFixed(2)}`);
const fmtMin = v => (v === null || v === undefined ? "—" : `${v} min`);
function fmtTris(v) {
  if (v === null || v === undefined) return "—";
  return v >= 1000 ? `${Math.round(v / 1000)}k` : String(v);
}

function subject() {
  return state.data.subjects.find(s => s.id === state.subject) || state.data.subjects[0];
}

function placeholder() {
  return PLACEHOLDERS[subject().id] || "";
}

function ranModels() {
  return subject().models.filter(m => m.run);
}

/* ---------- Hero ---------- */

function renderHero() {
  const { subjects, model_count, generated_utc, time_limit_minutes, reasoning_effort } = state.data;
  const ran = subjects.reduce((n, s) => n + s.models.filter(m => m.run).length, 0);
  $("emptyBanner").hidden = ran > 0;
  $("modelCount").textContent = model_count;
  $("timeLimit").textContent = time_limit_minutes;
  $("effort").textContent = reasoning_effort;
  $("generatedAt").textContent = `${ran} of ${model_count * subjects.length} runs recorded · updated ${generated_utc.slice(0, 10)}`;
}

/* ---------- Subjects ---------- */

function renderSubject() {
  const cur = subject();
  $("subjectTabs").innerHTML = state.data.subjects.map(s => {
    const n = s.models.filter(m => m.run).length;
    return `<button type="button" class="pill ${s.id === cur.id ? "active" : ""}" data-subject="${esc(s.id)}"
      aria-pressed="${s.id === cur.id}">${esc(s.name)} · ${n ? `${n} of ${s.models.length}` : "not run yet"}</button>`;
  }).join("");
  $("promptTitle").textContent = `The exact prompt: ${cur.name}`;
  $("promptText").textContent = cur.prompt;
  renderGallery();
  renderFigures();
}

/* ---------- Gallery ---------- */

function tileHTML(m) {
  if (!m.run) {
    return `<div class="tile pending">
      <span class="tile-media"><span class="tile-empty">${placeholder()}<span>Not run yet</span></span></span>
      <span class="tile-cap"><strong>${esc(m.name)}</strong><span>${esc(m.org)}</span></span>
      <span class="tile-foot">${esc(m.harness_label)}</span>
    </div>`;
  }
  const r = m.run;
  const media = r.thumb
    ? `<img src="${esc(r.thumb)}" alt="${esc(m.name)}: its own render of the ${esc(subject().short_name)}" loading="lazy" />`
    : `<span class="tile-empty">${placeholder()}<span>No render delivered</span></span>`;
  const foot = [r.status === "incomplete" ? "Incomplete" : null, fmtCost(r.cost_usd), fmtMin(r.minutes), r.triangles != null ? `${fmtTris(r.triangles)} triangles` : null]
    .filter(x => x && x !== "—").join(" · ");
  return `<button type="button" class="tile" data-open="${esc(m.slug)}">
    <span class="tile-media">${media}</span>
    <span class="tile-cap"><strong>${esc(m.name)}</strong><span>${esc(m.org)}</span></span>
    <span class="tile-foot">${esc(foot || "Figures missing")}</span>
  </button>`;
}

function renderGallery() {
  const { models } = subject();
  const ran = models.filter(m => m.run);
  const waiting = models.filter(m => !m.run);
  // Before the first run, placeholders show what the page will hold. After it, only real results get a tile.
  $("galleryGrid").innerHTML = (ran.length ? ran : waiting).map(tileHTML).join("");
  $("galleryWaiting").hidden = !ran.length || !waiting.length;
  $("galleryWaiting").textContent = `Still to run: ${waiting.map(m => m.name).join(", ")}.`;
}

/* ---------- Figures table ---------- */

function sortValue(m, key) {
  if (key === "name" || key === "harness_label") return m[key];
  return m.run ? m.run[key] : null;
}

function renderFigures() {
  let rows = [...subject().models];
  const { sortKey, sortDir } = state;
  if (sortKey) {
    rows.sort((a, b) => {
      const va = sortValue(a, sortKey), vb = sortValue(b, sortKey);
      if (va == null && vb == null) return 0;
      if (va == null) return 1;           // models without a figure always last
      if (vb == null) return -1;
      const cmp = typeof va === "string" ? va.localeCompare(vb) : va - vb;
      return sortDir === "asc" ? cmp : -cmp;
    });
  }
  document.querySelectorAll(".score-table th[data-sort]").forEach(th => {
    const active = th.dataset.sort === sortKey;
    th.classList.toggle("active-sort", active);
    th.dataset.dir = active ? sortDir : "";
  });

  $("figuresBody").innerHTML = rows.map(m => {
    const r = m.run;
    if (!r) {
      return `<tr class="pending"><td>${esc(m.name)}</td><td>${esc(m.harness_label)}</td>
        <td class="num">—</td><td class="num">—</td><td class="num">—</td><td>Not run yet</td></tr>`;
    }
    const files = [
      r.glb && `<a href="#" data-open="${esc(m.slug)}">3D</a>`,
      r.page && `<a href="${esc(r.page)}" target="_blank" rel="noopener">its page</a>`,
      r.build && `<a href="${esc(r.build)}" target="_blank" rel="noopener">build.py</a>`,
      r.glb && `<a href="${esc(r.glb)}" download>scene.glb</a>`,
    ].filter(Boolean).join("");
    return `<tr>
      <td><strong>${esc(m.name)}</strong></td>
      <td>${esc(m.harness_label)}</td>
      <td class="num" title="${esc(r.cost_basis)}">${fmtCost(r.cost_usd)}</td>
      <td class="num">${fmtMin(r.minutes)}${r.timed_out ? " (limit)" : ""}</td>
      <td class="num">${fmtTris(r.triangles)}</td>
      <td class="files">${files || "Nothing delivered"}</td>
    </tr>`;
  }).join("");
}

/* ---------- 3D viewer ---------- */

let modelViewerLoaded = false;
function loadModelViewer() {
  if (modelViewerLoaded) return;
  modelViewerLoaded = true;
  const s = document.createElement("script");
  s.type = "module";
  s.src = MODEL_VIEWER_SRC;
  document.head.appendChild(s);
}

function openViewer(slug) {
  state.viewer = slug;
  renderViewer();
  if (!$("viewer").open) $("viewer").showModal();
}

function stepViewer(delta) {
  const list = ranModels();
  const i = list.findIndex(m => m.slug === state.viewer);
  state.viewer = list[(i + delta + list.length) % list.length].slug;
  renderViewer();
}

function renderViewer() {
  const m = subject().models.find(x => x.slug === state.viewer);
  if (!m || !m.run) return;
  const r = m.run;

  if (r.glb) {
    loadModelViewer();
    // Blender's +X (the front, per the prompt) stays +X in the GLB: start on a front three-quarter view.
    $("viewerMedia").innerHTML = `<model-viewer src="${esc(r.glb)}" ${r.thumb ? `poster="${esc(r.thumb)}"` : ""}
      alt="${esc(m.name)}: 3D model of the ${esc(subject().short_name)}" camera-controls touch-action="pan-y"
      camera-orbit="55deg 72deg auto" shadow-intensity="0.9" exposure="1" ${r.animation_clips ? "autoplay" : ""}></model-viewer>
      <span class="viewer-hint">Drag to turn · scroll to zoom</span>`;
  } else if (r.render) {
    $("viewerMedia").innerHTML = `<img src="${esc(r.render)}" alt="${esc(m.name)}: its own render" />`;
  } else {
    $("viewerMedia").innerHTML = `<div class="tile-empty">${placeholder()}<span>No 3D model delivered</span></div>`;
  }

  $("viewerModel").textContent = m.name;
  $("viewerOrg").textContent = `${m.org} · ran in ${m.harness_label}`;

  const facts = [
    ["Model cost", fmtCost(r.cost_usd)],
    ...(r.compute ? [["GPU", r.compute.devices.join(", ")], ["Blender", r.compute.blender]] : []),
    ["Time", fmtMin(r.minutes) + (r.timed_out ? " (stopped at the limit)" : "")],
    ["Triangles", r.triangles != null ? r.triangles.toLocaleString("en") : "—"],
    ["Objects", r.mesh_objects ?? "—"],
    ["Materials", r.materials ?? "—"],
    ["File size", r.glb_mb != null ? `${r.glb_mb} MB` : "—"],
  ];
  $("viewerFacts").innerHTML = facts.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("");

  const links = [
    r.page && [r.page, "Open the model's own page", "btn-primary"],
    r.render && [r.render, "Its render", "btn-ghost"],
    r.build && [r.build, "build.py", "btn-ghost"],
    r.glb && [r.glb, "scene.glb", "btn-ghost"],
  ].filter(Boolean);
  $("viewerLinks").innerHTML = links.map(([href, label, cls]) =>
    `<a class="btn ${cls}" href="${esc(href)}" target="_blank" rel="noopener">${esc(label)}</a>`).join("");

  $("viewerNote").textContent = r.notes || "";
  $("viewerNav").hidden = ranModels().length < 2;
}

/* ---------- Prompt ---------- */

async function copyText(text, btn) {
  const original = btn.textContent;
  try {
    await navigator.clipboard.writeText(text);
    btn.textContent = "Copied";
  } catch {
    btn.textContent = "Copy failed";
  }
  setTimeout(() => { btn.textContent = original; }, 1500);
}

/* ---------- Wiring ---------- */

function wire() {
  document.addEventListener("click", e => {
    const tab = e.target.closest("[data-subject]");
    if (tab) {
      state.subject = tab.dataset.subject;
      // Context links select the subject and let the browser navigate to their section.
      if (tab.tagName !== "A") history.replaceState(null, "", `#${state.subject}`);
      renderSubject();
      return;
    }
    const opener = e.target.closest("[data-open]");
    if (opener) {
      e.preventDefault();
      openViewer(opener.dataset.open);
    }
  });

  document.querySelectorAll(".score-table th[data-sort]").forEach(th => {
    th.addEventListener("click", () => {
      const key = th.dataset.sort;
      if (state.sortKey === key) {
        state.sortDir = state.sortDir === "desc" ? "asc" : "desc";
      } else {
        state.sortKey = key;
        state.sortDir = "asc";
      }
      renderFigures();
    });
  });

  const viewer = $("viewer");
  $("viewerClose").addEventListener("click", () => viewer.close());
  $("viewerPrev").addEventListener("click", () => stepViewer(-1));
  $("viewerNext").addEventListener("click", () => stepViewer(1));
  viewer.addEventListener("click", e => { if (e.target === viewer) viewer.close(); });
  viewer.addEventListener("close", () => { $("viewerMedia").innerHTML = ""; });
  viewer.addEventListener("keydown", e => {
    if (e.target.closest("model-viewer")) return;   // arrows turn the model there
    if (e.key === "ArrowLeft") stepViewer(-1);
    if (e.key === "ArrowRight") stepViewer(1);
  });

  $("copyPromptBtn").addEventListener("click", e => copyText(subject().prompt, e.currentTarget));
}

async function init() {
  const res = await fetch("data/benchmark-data.json", { cache: "no-cache" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  state.data = await res.json();
  // Links: #citadelle shows a subject, #citadelle/fable-5-2 opens that model in 3D.
  const [, wantSubject, wantModel] = location.hash.match(/^#([^/]+)(?:\/(.+))?$/) || [];
  const found = state.data.subjects.find(x => x.id === wantSubject);
  // Default: the first subject that has results, else the first subject.
  state.subject = (found || state.data.subjects.find(x => x.models.some(m => m.run)) || state.data.subjects[0]).id;
  renderHero();
  renderSubject();
  wire();
  if (found && found.models.some(m => m.slug === wantModel && m.run)) openViewer(wantModel);
}

init().catch(err => {
  console.error("Failed to initialize Citadelle Benchmark:", err);
  $("galleryGrid").innerHTML = `<p class="muted">The data could not be loaded. Run <code>python3 harness/build_site.py</code>.</p>`;
});

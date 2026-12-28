/**
 * Interactive GitHub Pages SPA controller for RuralFinder
 * Powered live in-browser by the custom JS port of Trie, Inverted Index, Hash Table & Max Heap.
 */

const APP_STORAGE_KEY = "ruralfinder_demo_applications_v1";
const REPO_URL = "https://github.com/ARUNKARTHIKEYAN05/Rural-Employment-and-Skill-Development-Resource-Finder";

const engine = new window.RuralSearchEngine(window.PORTAL_DATA);
let detailModal;

const fmtInr = (val) => `₹${Math.round(Number(val || 0)).toLocaleString("en-IN")}`;
const esc = (str) => {
  const d = document.createElement("div");
  d.textContent = str == null ? "" : String(str);
  return d.innerHTML;
};

function getSavedApps() {
  try {
    return JSON.parse(localStorage.getItem(APP_STORAGE_KEY) || "[]");
  } catch {
    return [];
  }
}
function saveApps(apps) {
  localStorage.setItem(APP_STORAGE_KEY, JSON.stringify(apps));
}

function showToast(message, type = "success") {
  const area = document.getElementById("toastArea");
  const id = `toast-${Date.now()}`;
  const icon = type === "success" ? "check-circle-fill" : type === "warning" ? "exclamation-circle-fill" : "info-circle-fill";
  area.insertAdjacentHTML("beforeend", `
    <div id="${id}" class="toast align-items-center text-bg-${type} border-0 shadow" role="alert">
      <div class="d-flex">
        <div class="toast-body"><i class="bi bi-${icon} me-2"></i>${esc(message)}</div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
      </div>
    </div>`);
  const el = document.getElementById(id);
  const t = new bootstrap.Toast(el, { delay: 4000 });
  el.addEventListener("hidden.bs.toast", () => el.remove());
  t.show();
}

function setActiveTab(tabName) {
  document.querySelectorAll("[data-nav-tab]").forEach((btn) => {
    btn.classList.toggle("active", btn.getAttribute("data-nav-tab") === tabName);
  });
  window.scrollTo({ top: 0, behavior: "instant" });
}

function renderJobCard(job) {
  const applied = getSavedApps().some((a) => a.job_id === job.job_id);
  return `
    <div class="col-md-6 col-lg-4">
      <div class="surface-card surface-card-hover p-3 h-100 d-flex flex-column">
        <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
          <span class="badge-priority"><i class="bi bi-sort-up me-1"></i>Score ${Number(job.heap_priority || job.priority_score).toFixed(1)}</span>
          <div class="d-flex gap-1">
            ${applied ? '<span class="badge bg-success text-white rounded-pill">Applied</span>' : ""}
            ${job.is_verified ? '<span class="badge-verified">Verified</span>' : '<span class="badge-sample">Sample Record</span>'}
          </div>
        </div>
        <h3 class="h6 fw-bold mb-1">
          <a href="#" class="text-decoration-none text-dark" onclick="openJobDetail(${job.job_id}); return false;">${esc(job.title)}</a>
        </h3>
        <div class="small text-secondary mb-2"><i class="bi bi-building me-1"></i>${esc(job.company)}</div>
        <p class="small text-muted mb-3">${esc(job.description.slice(0, 118))}${job.description.length > 118 ? "..." : ""}</p>
        <div class="small text-secondary d-grid gap-1 mb-3">
          <span><i class="bi bi-geo-alt me-1 text-success"></i>${esc(job.location)}</span>
          <span><i class="bi bi-cash-stack me-1 text-success"></i>${fmtInr(job.salary_min)} - ${fmtInr(job.salary_max)} / mo</span>
        </div>
        ${(job.matched_terms && job.matched_terms.length) ? `<div class="mb-2 d-flex flex-wrap gap-1">${job.matched_terms.map((t) => `<span class="badge bg-success-subtle text-success border border-success-subtle">${esc(t)}</span>`).join("")}</div>` : ""}
        <div class="mt-auto d-flex justify-content-between align-items-center pt-2 border-top">
          <span class="small text-muted">${esc(job.category)}</span>
          <button class="btn btn-sm btn-navy" onclick="openJobDetail(${job.job_id})">View &amp; Apply</button>
        </div>
      </div>
    </div>`;
}

function renderTrainingCard(t) {
  return `
    <div class="col-md-6 col-lg-4">
      <div class="surface-card surface-card-hover p-3 h-100 d-flex flex-column">
        <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
          <span class="badge bg-success-subtle text-success fw-semibold">${esc(t.duration)} &middot; ${esc(t.mode)}</span>
          <span class="badge-sample">${esc(t.fees)}</span>
        </div>
        <h3 class="h6 fw-bold mb-1"><a href="#" class="text-decoration-none text-dark" onclick="openTrainingDetail(${t.program_id}); return false;">${esc(t.title)}</a></h3>
        <div class="small text-secondary mb-2"><i class="bi bi-building me-1"></i>${esc(t.training_centre)}</div>
        <p class="small text-muted mb-3">${esc(t.description.slice(0, 118))}...</p>
        <div class="small text-secondary d-grid gap-1 mb-3">
          <span><i class="bi bi-tools me-1 text-success"></i>Skill: <strong>${esc(t.skill_name)}</strong></span>
          <span><i class="bi bi-geo-alt me-1 text-success"></i>${esc(t.location)}</span>
        </div>
        <div class="mt-auto pt-2 border-top d-flex justify-content-between align-items-center">
          <span class="small text-muted">ID #${t.program_id}</span>
          <button class="btn btn-sm btn-navy" onclick="openTrainingDetail(${t.program_id})">View Details</button>
        </div>
      </div>
    </div>`;
}

function renderSchemeCard(s) {
  return `
    <article class="surface-card p-4">
      <div class="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-2">
        <div>
          <div class="d-flex flex-wrap align-items-center gap-2 mb-1">
            <span class="badge border text-dark fw-bold" style="background:#e8eef6">${esc(s.short_code)}</span>
            <span class="skill-chip">${esc(s.category)}</span>
            ${s.is_verified
              ? '<span class="badge-verified"><i class="bi bi-patch-check-fill me-1"></i>Verified Official Government Scheme</span>'
              : '<span class="badge-sample"><i class="bi bi-flask me-1"></i>Sample Demonstration Record (Not Official)</span>'}
          </div>
          <h3 class="h5 fw-bold mb-0">${esc(s.name)}</h3>
          <div class="small text-secondary">${esc(s.ministry)}</div>
        </div>
        <a href="${esc(s.official_url)}" target="_blank" rel="noopener" class="btn ${s.is_verified ? "btn-emerald" : "btn-outline-secondary"} btn-sm">
          ${s.is_verified ? "Official Website" : "Reference Link"} <i class="bi bi-box-arrow-up-right ms-1"></i>
        </a>
      </div>
      <p class="small text-secondary mb-3">${esc(s.description)}</p>
      <div class="row g-3 small">
        <div class="col-md-4"><div class="p-3 rounded-3 bg-light h-100"><div class="fw-bold mb-1 text-dark">Eligibility</div><div class="text-secondary">${esc(s.eligibility)}</div></div></div>
        <div class="col-md-4"><div class="p-3 rounded-3 bg-light h-100"><div class="fw-bold mb-1 text-dark">Key Benefits</div><div class="text-secondary">${esc(s.benefits)}</div></div></div>
        <div class="col-md-4"><div class="p-3 rounded-3 bg-light h-100"><div class="fw-bold mb-1 text-dark">How to Apply</div><div class="text-secondary">${esc(s.how_to_apply)}</div></div></div>
      </div>
      ${s.last_verified_date ? `<div class="small text-muted mt-3"><i class="bi bi-shield-check text-success me-1"></i>Official link verified: ${esc(s.last_verified_date)}</div>` : ""}
    </article>`;
}

/* -------------------- VIEWS -------------------- */
function renderHome() {
  setActiveTab("home");
  const stats = engine.getStats();
  const topJobs = engine.jobHeap.getTopK(6).map((e) => ({ ...e.payload, heap_priority: e.priority }));
  const featuredTrainings = window.PORTAL_DATA.trainings.slice(0, 4);
  const featuredSchemes = window.PORTAL_DATA.schemes.slice(0, 4);
  const verifiedSchemesCount = window.PORTAL_DATA.schemes.filter((s) => s.is_verified).length;

  document.getElementById("appRoot").innerHTML = `
    <section class="hero-section py-5">
      <div class="hero-bg-image" aria-hidden="true"></div>
      <div class="container hero-content">
        <div class="row align-items-center">
          <div class="col-lg-7">
            <h1 class="hero-title mb-3">Rural Employment and Skill Development Resource Finder</h1>
            <p class="lead text-secondary mb-4" style="max-width:56ch">
              Discover local jobs, skill training programmes, and verified Government of India schemes through an interactive Information Retrieval System running <strong>Trie, Inverted Index, Hash Table &amp; Max Heap</strong> live in your browser.
            </p>
            <form onsubmit="handleHeroSearch(event)" class="hero-search-card mb-3">
              <div class="row g-2 align-items-center">
                <div class="col-md-6 autocomplete-wrapper">
                  <div class="input-group">
                    <span class="input-group-text bg-transparent border-0 text-secondary"><i class="bi bi-search fs-5"></i></span>
                    <input type="text" id="heroQuery" class="form-control py-2" placeholder='Try "soft", "Python programming", "solar"...' autocomplete="off" data-scope="all">
                  </div>
                </div>
                <div class="col-md-3">
                  <select id="heroType" class="form-select py-2 text-secondary">
                    <option value="all">All Resources</option>
                    <option value="jobs">Jobs Only</option>
                    <option value="training">Skill Training</option>
                    <option value="schemes">Gov. Schemes</option>
                  </select>
                </div>
                <div class="col-md-3 d-grid">
                  <button type="submit" class="btn btn-emerald py-2"><i class="bi bi-search me-1"></i>Search</button>
                </div>
              </div>
            </form>
            <div class="d-flex flex-wrap align-items-center gap-2">
              <span class="small fw-semibold text-secondary">Quick try:</span>
              ${["Software", "Python programming", "Solar", "MGNREGA"].map((q) => `<a href="#" class="hero-quick-link" onclick="renderSearch('${q}','all'); return false;">${q}</a>`).join("")}
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="container" style="margin-top:-28px; position:relative; z-index:1;">
      <div class="row g-3">
        <div class="col-6 col-lg-3"><div class="stat-tile d-flex align-items-center gap-3"><div class="stat-icon stat-icon-navy"><i class="bi bi-briefcase-fill"></i></div><div><div class="stat-value">${window.PORTAL_DATA.jobs.length}</div><div class="stat-label">Active Job Listings</div></div></div></div>
        <div class="col-6 col-lg-3"><div class="stat-tile d-flex align-items-center gap-3"><div class="stat-icon stat-icon-green"><i class="bi bi-mortarboard-fill"></i></div><div><div class="stat-value">${window.PORTAL_DATA.trainings.length}</div><div class="stat-label">Skill Programmes</div></div></div></div>
        <div class="col-6 col-lg-3"><div class="stat-tile d-flex align-items-center gap-3"><div class="stat-icon stat-icon-navy"><i class="bi bi-bank2"></i></div><div><div class="stat-value">${verifiedSchemesCount}</div><div class="stat-label">Verified Gov. Schemes</div></div></div></div>
        <div class="col-6 col-lg-3"><div class="stat-tile d-flex align-items-center gap-3"><div class="stat-icon stat-icon-green"><i class="bi bi-cpu-fill"></i></div><div><div class="stat-value">${stats.invertedIndex.uniqueTerms}</div><div class="stat-label">Indexed Keywords</div></div></div></div>
      </div>
    </section>

    <section class="container py-5">
      <div class="d-flex flex-wrap justify-content-between align-items-end gap-2 mb-4">
        <div>
          <h2 class="h3 fw-bold mb-1">Top-Ranked Job Opportunities</h2>
          <p class="text-secondary mb-0">Ordered dynamically using our custom <strong>Max Heap</strong> priority queue.</p>
        </div>
        <button class="btn btn-outline-navy btn-sm" onclick="renderJobs()">Explore All Jobs <i class="bi bi-arrow-right ms-1"></i></button>
      </div>
      <div class="row g-3">${topJobs.map(renderJobCard).join("")}</div>
    </section>

    <section class="py-5 bg-white border-top border-bottom">
      <div class="container">
        <div class="row g-4">
          <div class="col-lg-6">
            <div class="d-flex justify-content-between align-items-center mb-3">
              <div><h2 class="h4 fw-bold mb-1">Skill Development Programmes</h2><p class="small text-secondary mb-0">Indexed by skill name, location &amp; centre.</p></div>
              <button class="btn btn-outline-navy btn-sm" onclick="renderTraining()">View All</button>
            </div>
            <div class="d-grid gap-3">
              ${featuredTrainings.map((item) => `
                <a href="#" onclick="openTrainingDetail(${item.program_id}); return false;" class="surface-card surface-card-hover p-3 text-decoration-none">
                  <div class="d-flex justify-content-between align-items-start gap-2">
                    <div><h3 class="h6 fw-bold mb-1 text-dark">${esc(item.title)}</h3><div class="small text-secondary"><i class="bi bi-building me-1"></i>${esc(item.training_centre)} &middot; ${esc(item.location)}</div></div>
                    <span class="badge bg-success-subtle text-success fw-semibold">${esc(item.duration)}</span>
                  </div>
                </a>`).join("")}
            </div>
          </div>
          <div class="col-lg-6">
            <div class="d-flex justify-content-between align-items-center mb-3">
              <div><h2 class="h4 fw-bold mb-1">Verified Government Schemes</h2><p class="small text-secondary mb-0">Direct links to official Government of India portals.</p></div>
              <button class="btn btn-outline-navy btn-sm" onclick="renderSchemes()">View All</button>
            </div>
            <div class="d-grid gap-3">
              ${featuredSchemes.map((s) => `
                <div class="surface-card p-3">
                  <div class="d-flex justify-content-between align-items-start gap-2 mb-1">
                    <h3 class="h6 fw-bold mb-0">${esc(s.name)}</h3>
                    <span class="badge-verified flex-shrink-0">Verified Official</span>
                  </div>
                  <div class="small text-secondary mb-2">${esc(s.ministry)}</div>
                  <div class="d-flex justify-content-between align-items-center">
                    <span class="skill-chip">${esc(s.short_code)}</span>
                    <a href="${esc(s.official_url)}" target="_blank" rel="noopener" class="small fw-semibold text-success text-decoration-none">Official Portal <i class="bi bi-box-arrow-up-right ms-1"></i></a>
                  </div>
                </div>`).join("")}
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="container py-5">
      <div class="surface-card p-4 d-flex flex-wrap justify-content-between align-items-center gap-3" style="border-left:4px solid var(--green-700)">
        <div>
          <h2 class="h5 fw-bold mb-1"><i class="bi bi-github me-2"></i>Full Python + Flask + MySQL Source Code</h2>
          <p class="small text-secondary mb-0">This live GitHub Pages site runs the 4 custom ADS algorithms natively in JavaScript. For authentication, Werkzeug hashing, MySQL persistence &amp; Admin CRUD, clone and run the full Flask app from GitHub.</p>
        </div>
        <div class="d-flex gap-2">
          <button class="btn btn-outline-navy btn-sm" onclick="renderAdsInspector()"><i class="bi bi-cpu me-1"></i>ADS Inspector</button>
          <a href="${REPO_URL}" target="_blank" rel="noopener" class="btn btn-navy btn-sm"><i class="bi bi-github me-1"></i>View Repository</a>
        </div>
      </div>
    </section>`;
  wireAutocomplete(document.getElementById("heroQuery"), "all");
}

function handleHeroSearch(e) {
  e.preventDefault();
  renderSearch(document.getElementById("heroQuery").value, document.getElementById("heroType").value);
}

function renderJobs(params = {}) {
  setActiveTab("jobs");
  const locations = [...new Set(window.PORTAL_DATA.jobs.map((j) => j.location))].sort();
  const categories = [...new Set(window.PORTAL_DATA.jobs.map((j) => j.category))].sort();
  const { results, trace } = engine.searchJobs(params);
  document.getElementById("appRoot").innerHTML = `
    <section class="page-banner"><div class="container"><h1 class="mb-1"><i class="bi bi-briefcase me-2"></i>Job Finder</h1><p class="mb-0">Trie autocomplete + Inverted Index + Custom Hash Table + Max Heap ranking.</p></div></section>
    <section class="container py-4">
      <div class="surface-card p-3 p-md-4 mb-4">
        <form id="jobsFilterForm" class="row g-3 align-items-end">
          <div class="col-md-4 autocomplete-wrapper"><label class="form-label">Job Title / Keyword</label><input id="jfQ" class="form-control" value="${esc(params.q || "")}" placeholder="e.g., soft, Python, Solar" autocomplete="off"></div>
          <div class="col-md-3"><label class="form-label">Location</label><select id="jfLoc" class="form-select"><option value="">All Locations</option>${locations.map((l) => `<option ${params.location === l ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></div>
          <div class="col-md-3"><label class="form-label">Category</label><select id="jfCat" class="form-select"><option value="">All Categories</option>${categories.map((c) => `<option ${params.category === c ? "selected" : ""}>${esc(c)}</option>`).join("")}</select></div>
          <div class="col-md-2 d-grid"><button type="submit" class="btn btn-emerald">Search</button></div>
        </form>
      </div>
      <div class="ads-trace-panel mb-4 d-flex flex-wrap justify-content-between align-items-center gap-2">
        <span><i class="bi bi-cpu text-success me-1"></i><strong>ADS Trace:</strong> ${trace.indexHits} matched IDs &middot; ${trace.hashLookups} O(1) Hash Table lookups &middot; Top Max Heap score <strong>${trace.topPriority}</strong></span>
        <span class="badge bg-light text-dark border">${trace.elapsedMs} ms</span>
      </div>
      <div class="row g-3">${results.length ? results.map(renderJobCard).join("") : '<div class="col-12"><div class="surface-card p-5 text-center text-secondary">No matching jobs found.</div></div>'}</div>
    </section>`;
  const input = document.getElementById("jfQ");
  wireAutocomplete(input, "jobs");
  document.getElementById("jobsFilterForm").addEventListener("submit", (e) => {
    e.preventDefault();
    renderJobs({ q: input.value, location: document.getElementById("jfLoc").value, category: document.getElementById("jfCat").value });
  });
}

function renderTraining(params = {}) {
  setActiveTab("training");
  const locations = [...new Set(window.PORTAL_DATA.trainings.map((t) => t.location))].sort();
  const centres = [...new Set(window.PORTAL_DATA.trainings.map((t) => t.training_centre))].sort();
  const { results, trace } = engine.searchTrainings(params);
  document.getElementById("appRoot").innerHTML = `
    <section class="page-banner"><div class="container"><h1 class="mb-1"><i class="bi bi-mortarboard me-2"></i>Skill Development Programmes</h1><p class="mb-0">Search vocational &amp; digital training courses by skill, location, and training centre.</p></div></section>
    <section class="container py-4">
      <div class="surface-card p-3 p-md-4 mb-4">
        <form id="trFilterForm" class="row g-3 align-items-end">
          <div class="col-md-4 autocomplete-wrapper"><label class="form-label">Skill / Course Name</label><input id="trQ" class="form-control" value="${esc(params.q || "")}" placeholder="e.g., Python, Solar, Tailoring" autocomplete="off"></div>
          <div class="col-md-3"><label class="form-label">Location</label><select id="trLoc" class="form-select"><option value="">All Locations</option>${locations.map((l) => `<option ${params.location === l ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></div>
          <div class="col-md-3"><label class="form-label">Training Centre</label><select id="trCen" class="form-select"><option value="">All Centres</option>${centres.map((c) => `<option ${params.centre === c ? "selected" : ""}>${esc(c)}</option>`).join("")}</select></div>
          <div class="col-md-2 d-grid"><button type="submit" class="btn btn-emerald">Search</button></div>
        </form>
      </div>
      <div class="small text-secondary mb-3">Showing <strong>${results.length}</strong> programme(s) in <strong>${trace.elapsedMs} ms</strong> via Inverted Index &amp; Hash Table (${trace.hashLookups} lookups).</div>
      <div class="row g-3">${results.length ? results.map(renderTrainingCard).join("") : '<div class="col-12"><div class="surface-card p-5 text-center text-secondary">No matching training programmes.</div></div>'}</div>
    </section>`;
  const input = document.getElementById("trQ");
  wireAutocomplete(input, "training");
  document.getElementById("trFilterForm").addEventListener("submit", (e) => {
    e.preventDefault();
    renderTraining({ q: input.value, location: document.getElementById("trLoc").value, centre: document.getElementById("trCen").value });
  });
}

function renderSchemes(params = {}) {
  setActiveTab("schemes");
  const categories = [...new Set(window.PORTAL_DATA.schemes.map((s) => s.category))].sort();
  const { results, trace } = engine.searchSchemes(params);
  const vCount = window.PORTAL_DATA.schemes.filter((s) => s.is_verified).length;
  const sCount = window.PORTAL_DATA.schemes.length - vCount;
  document.getElementById("appRoot").innerHTML = `
    <section class="page-banner"><div class="container"><h1 class="mb-1"><i class="bi bi-bank2 me-2"></i>Government Employment Schemes</h1><p class="mb-0">Verified official Government of India portals clearly separated from sample demonstration records.</p></div></section>
    <section class="container py-4">
      <div class="d-flex flex-wrap gap-2 mb-3"><span class="badge-verified"><i class="bi bi-patch-check-fill me-1"></i>${vCount} Verified Official Schemes</span><span class="badge-sample">${sCount} Sample Demo Record(s)</span></div>
      <div class="surface-card p-3 p-md-4 mb-4">
        <form id="scFilterForm" class="row g-3 align-items-end">
          <div class="col-md-5 autocomplete-wrapper"><label class="form-label">Search Keyword</label><input id="scQ" class="form-control" value="${esc(params.q || "")}" placeholder="e.g., MGNREGA, PMKVY, artisan loan" autocomplete="off"></div>
          <div class="col-md-3"><label class="form-label">Category</label><select id="scCat" class="form-select"><option value="">All Categories</option>${categories.map((c) => `<option ${params.category === c ? "selected" : ""}>${esc(c)}</option>`).join("")}</select></div>
          <div class="col-md-2"><label class="form-label">Source</label><select id="scSrc" class="form-select"><option value="all">All</option><option value="verified" ${params.source === "verified" ? "selected" : ""}>Verified Official</option><option value="sample" ${params.source === "sample" ? "selected" : ""}>Sample Demo</option></select></div>
          <div class="col-md-2 d-grid"><button type="submit" class="btn btn-emerald">Search</button></div>
        </form>
      </div>
      <div class="small text-secondary mb-3">Retrieved <strong>${results.length}</strong> scheme(s) in <strong>${trace.elapsedMs} ms</strong>.</div>
      <div class="d-grid gap-3">${results.map(renderSchemeCard).join("")}</div>
    </section>`;
  const input = document.getElementById("scQ");
  wireAutocomplete(input, "schemes");
  document.getElementById("scFilterForm").addEventListener("submit", (e) => {
    e.preventDefault();
    renderSchemes({ q: input.value, category: document.getElementById("scCat").value, source: document.getElementById("scSrc").value });
  });
}

function renderSearch(query = "", type = "all") {
  setActiveTab("search");
  const { jobs, trainings, schemes, trace } = engine.globalSearch(query, type);
  document.getElementById("appRoot").innerHTML = `
    <section class="page-banner">
      <div class="container">
        <h1 class="mb-2"><i class="bi bi-cpu me-2"></i>Unified Smart Search</h1>
        <form id="globalSearchForm" class="row g-2 mt-1">
          <div class="col-md-7 autocomplete-wrapper"><input id="gsQ" class="form-control form-control-lg" value="${esc(query)}" placeholder="Search jobs, Python programming, MGNREGA..." autocomplete="off"></div>
          <div class="col-md-3"><select id="gsType" class="form-select form-select-lg"><option value="all" ${type === "all" ? "selected" : ""}>All Resources</option><option value="jobs" ${type === "jobs" ? "selected" : ""}>Jobs Only</option><option value="training" ${type === "training" ? "selected" : ""}>Skill Training</option><option value="schemes" ${type === "schemes" ? "selected" : ""}>Gov. Schemes</option></select></div>
          <div class="col-md-2 d-grid"><button type="submit" class="btn btn-emerald btn-lg">Search</button></div>
        </form>
      </div>
    </section>
    <section class="container py-4">
      <div class="ads-trace-panel mb-4">
        <div class="d-flex flex-wrap justify-content-between gap-2 mb-3">
          <div>
            <div class="fw-bold text-dark"><i class="bi bi-diagram-3-fill text-success me-1"></i>Coordinated 4-ADS Execution Trace</div>
            <div class="small text-secondary">${query ? `Query <strong>"${esc(query)}"</strong> tokenized to: ${trace.tokens.map((t) => `<code class="mx-1">${esc(t)}</code>`).join("") || "<em>none</em>"}` : "Showing all indexed resources."}</div>
          </div>
          <span class="badge bg-success-subtle text-success border px-3 py-2">${trace.totalResults} results &middot; ${trace.elapsedMs} ms</span>
        </div>
        <div class="row g-2">
          <div class="col-6 col-lg-3"><div class="ads-metric-pill"><div class="ads-metric-label">1. Trie</div><div class="ads-metric-value">${trace.trieHits} prefix hits</div><div class="small text-muted">${trace.trieNodes} nodes</div></div></div>
          <div class="col-6 col-lg-3"><div class="ads-metric-pill"><div class="ads-metric-label">2. Inverted Index</div><div class="ads-metric-value">${trace.indexHits} doc matches</div><div class="small text-muted">${trace.uniqueTerms} terms</div></div></div>
          <div class="col-6 col-lg-3"><div class="ads-metric-pill"><div class="ads-metric-label">3. Hash Table</div><div class="ads-metric-value">${trace.hashLookups} O(1) reads</div><div class="small text-muted">LF ${trace.loadFactor}</div></div></div>
          <div class="col-6 col-lg-3"><div class="ads-metric-pill"><div class="ads-metric-label">4. Max Heap</div><div class="ads-metric-value">Top ${trace.topScore}</div><div class="small text-muted">${jobs.length} jobs ranked</div></div></div>
        </div>
      </div>
      ${jobs.length ? `<h2 class="h4 fw-bold mb-3">Jobs (${jobs.length})</h2><div class="row g-3 mb-4">${jobs.map(renderJobCard).join("")}</div>` : ""}
      ${trainings.length ? `<h2 class="h4 fw-bold mb-3">Skill Programmes (${trainings.length})</h2><div class="row g-3 mb-4">${trainings.map(renderTrainingCard).join("")}</div>` : ""}
      ${schemes.length ? `<h2 class="h4 fw-bold mb-3">Government Schemes (${schemes.length})</h2><div class="d-grid gap-3">${schemes.map(renderSchemeCard).join("")}</div>` : ""}
      ${!trace.totalResults ? '<div class="surface-card p-5 text-center text-secondary">No matching resources found. Try "Software", "Python", "Solar", or "MGNREGA".</div>' : ""}
    </section>`;
  const input = document.getElementById("gsQ");
  wireAutocomplete(input, "all");
  document.getElementById("globalSearchForm").addEventListener("submit", (e) => {
    e.preventDefault();
    renderSearch(input.value, document.getElementById("gsType").value);
  });
}

function renderApplications() {
  setActiveTab("apps");
  const apps = getSavedApps();
  document.getElementById("appRoot").innerHTML = `
    <section class="page-banner"><div class="container"><h1 class="mb-1"><i class="bi bi-clock-history me-2"></i>Demo Application History</h1><p class="mb-0">Stored locally in your browser (localStorage) for the GitHub Pages demo. Duplicate applications are blocked automatically.</p></div></section>
    <section class="container py-4">
      <div class="surface-card overflow-hidden">
        ${apps.length ? `
          <div class="table-responsive"><table class="table table-portal align-middle mb-0">
            <thead><tr><th>#</th><th>Job</th><th>Qualification</th><th>Applied</th><th>Status</th><th></th></tr></thead>
            <tbody>${apps.map((a, i) => `
              <tr>
                <td>${i + 1}</td>
                <td><div class="fw-bold">${esc(a.title)}</div><div class="small text-secondary">${esc(a.company)}</div></td>
                <td class="small">${esc(a.qualification)}</td>
                <td class="small text-secondary">${esc(a.applied_at)}</td>
                <td><span class="badge rounded-pill badge-status-pending">${esc(a.status)}</span></td>
                <td><button class="btn btn-sm btn-outline-danger" onclick="removeDemoApp(${a.job_id})">Withdraw</button></td>
              </tr>`).join("")}</tbody>
          </table></div>` : '<div class="p-5 text-center text-secondary">No demo applications submitted yet. Browse <a href="#" onclick="renderJobs(); return false;">Jobs</a> to try duplicate-safe applying!</div>'}
      </div>
    </section>`;
}

function renderAdsInspector() {
  setActiveTab("ads");
  const st = engine.getStats();
  document.getElementById("appRoot").innerHTML = `
    <section class="page-banner"><div class="container"><h1 class="mb-1"><i class="bi bi-cpu me-2"></i>Live ADS Data Structures Inspector</h1><p class="mb-0">Internal metrics of all four manually implemented data structures running in your browser.</p></div></section>
    <section class="container py-4">
      <div class="row g-3 mb-4">
        <div class="col-md-6 col-lg-3"><div class="surface-card p-3 h-100"><h2 class="h6 fw-bold text-success">1. Trie (Prefix Tree)</h2><div class="small">Global phrases: <strong>${st.trie.global.totalPhrases}</strong><br>Total nodes: <strong>${st.trie.global.totalNodes}</strong><br>Jobs/Trainings/Schemes: ${st.trie.jobs.totalPhrases} / ${st.trie.training.totalPhrases} / ${st.trie.schemes.totalPhrases}</div></div></div>
        <div class="col-md-6 col-lg-3"><div class="surface-card p-3 h-100"><h2 class="h6 fw-bold text-primary">2. Inverted Index</h2><div class="small">Documents: <strong>${st.invertedIndex.totalDocuments}</strong><br>Unique terms: <strong>${st.invertedIndex.uniqueTerms}</strong><br>Total postings: <strong>${st.invertedIndex.totalPostings}</strong></div></div></div>
        <div class="col-md-6 col-lg-3"><div class="surface-card p-3 h-100"><h2 class="h6 fw-bold text-success">3. Custom Hash Table</h2><div class="small">Size / Cap: <strong>${st.hashTable.jobs.size} / ${st.hashTable.jobs.capacity}</strong><br>Load factor: <strong>${st.hashTable.jobs.loadFactor}</strong><br>Collisions / Max chain: <strong>${st.hashTable.jobs.collisions} / ${st.hashTable.jobs.maxChainLength}</strong></div></div></div>
        <div class="col-md-6 col-lg-3"><div class="surface-card p-3 h-100"><h2 class="h6 fw-bold text-primary">4. Binary Max Heap</h2><div class="small">Heap size: <strong>${st.maxHeap.jobs.size}</strong><br>Top priority: <strong>${st.maxHeap.jobs.topPriority}</strong><br>Root Job ID: <strong>#${st.maxHeap.jobs.topItemId}</strong></div></div></div>
      </div>
      <div class="row g-4">
        <div class="col-lg-6"><div class="surface-card p-4 h-100"><h3 class="h6 fw-bold mb-3">Max Heap Top-6 Ranking Preview</h3><table class="table table-portal mb-0"><thead><tr><th>Rank</th><th>Job Title</th><th>Priority</th></tr></thead><tbody>${st.maxHeap.jobs.orderPreview.map((r, i) => `<tr><td>#${i + 1}</td><td>${esc(r.title)}</td><td><span class="badge-priority">${r.priority}</span></td></tr>`).join("")}</tbody></table></div></div>
        <div class="col-lg-6"><div class="surface-card p-4 h-100"><h3 class="h6 fw-bold mb-3">Hash Table Bucket Chaining Preview</h3><table class="table table-portal mb-0"><thead><tr><th>Bucket Index</th><th>Chained Job IDs (Linked List)</th></tr></thead><tbody>${st.hashTable.jobs.preview.map((b) => `<tr><td><code>bucket[${b.bucket}]</code></td><td>${b.keys.map((k) => `<span class="badge bg-light text-dark border me-1">job_id=${k}</span>`).join(" &rarr; ")}</td></tr>`).join("")}</tbody></table></div></div>
      </div>
    </section>`;
}

/* -------------------- MODALS & DEMO APPLY -------------------- */
function openJobDetail(jobId) {
  const job = engine.jobTable.search(jobId); // O(1) Custom Hash Table lookup!
  if (!job) return;
  const applied = getSavedApps().some((a) => a.job_id === jobId);
  document.getElementById("modalTitle").textContent = job.title;
  document.getElementById("modalBody").innerHTML = `
    <div class="d-flex flex-wrap gap-2 mb-3">
      <span class="badge-priority">Heap Score ${job.heap_priority}</span>
      <span class="badge bg-light text-dark border"><i class="bi bi-grid-3x3-gap text-success me-1"></i>Retrieved via Custom Hash Table O(1)</span>
      <span class="badge-sample">${esc(job.data_source)}</span>
    </div>
    <p class="small text-secondary mb-2"><strong>${esc(job.company)}</strong> &middot; ${esc(job.location)} &middot; ${esc(job.employment_type)}</p>
    <p class="small fw-semibold text-success mb-3">${fmtInr(job.salary_min)} - ${fmtInr(job.salary_max)} / month &middot; ${job.vacancies} vacancies &middot; Deadline: ${esc(job.deadline)}</p>
    <h6 class="fw-bold">Description</h6><p class="small text-secondary">${esc(job.description)}</p>
    <h6 class="fw-bold">Eligibility</h6><p class="small text-secondary">${esc(job.eligibility)}</p>
    <hr>
    ${applied
      ? '<div class="alert alert-success small mb-0"><i class="bi bi-check-circle-fill me-1"></i>You already applied for this job in this demo session. Duplicate applications are blocked.</div>'
      : `<form onsubmit="submitDemoApp(event, ${job.job_id})">
          <label class="form-label small">Qualification / Skills Summary *</label>
          <input id="demoAppQual" class="form-control form-control-sm mb-2" required placeholder="e.g., MCA Graduate | Python, Flask">
          <button type="submit" class="btn btn-emerald btn-sm w-100"><i class="bi bi-send me-1"></i>Submit Demo Application</button>
        </form>`}`;
  detailModal.show();
}

function submitDemoApp(e, jobId) {
  e.preventDefault();
  const apps = getSavedApps();
  if (apps.some((a) => a.job_id === jobId)) {
    showToast("Duplicate application blocked: you already applied.", "warning");
    return;
  }
  const job = engine.jobTable.search(jobId);
  apps.unshift({
    job_id: jobId,
    title: job.title,
    company: job.company,
    qualification: document.getElementById("demoAppQual").value.trim(),
    applied_at: new Date().toLocaleDateString("en-IN"),
    status: "Pending"
  });
  saveApps(apps);
  detailModal.hide();
  showToast(`Application submitted for "${job.title}" (demo mode).`, "success");
  if (document.querySelector('[data-nav-tab="jobs"].active')) renderJobs();
}

function removeDemoApp(jobId) {
  saveApps(getSavedApps().filter((a) => a.job_id !== jobId));
  showToast("Demo application withdrawn.", "info");
  renderApplications();
}

function openTrainingDetail(programId) {
  const t = engine.trainingTable.search(programId);
  if (!t) return;
  document.getElementById("modalTitle").textContent = t.title;
  document.getElementById("modalBody").innerHTML = `
    <div class="d-flex flex-wrap gap-2 mb-3">
      <span class="badge bg-success-subtle text-success">${esc(t.duration)} &middot; ${esc(t.mode)}</span>
      <span class="badge bg-light text-dark border"><i class="bi bi-grid-3x3-gap text-success me-1"></i>Hash Table O(1) Lookup</span>
    </div>
    <p class="small text-secondary mb-2"><strong>${esc(t.training_centre)}</strong> &middot; ${esc(t.location)} &middot; Fees: ${esc(t.fees)}</p>
    <h6 class="fw-bold">Overview</h6><p class="small text-secondary">${esc(t.description)}</p>
    <h6 class="fw-bold">Eligibility</h6><p class="small text-secondary">${esc(t.eligibility)}</p>
    <h6 class="fw-bold">Certification</h6><p class="small text-secondary">${esc(t.certification)}</p>
    ${t.official_link ? `<a href="${esc(t.official_link)}" target="_blank" rel="noopener" class="btn btn-emerald btn-sm w-100">Reference Portal <i class="bi bi-box-arrow-up-right ms-1"></i></a>` : ""}`;
  detailModal.show();
}

/* -------------------- LIVE TRIE AUTOCOMPLETE -------------------- */
function wireAutocomplete(input, scope) {
  if (!input) return;
  const wrapper = input.closest(".autocomplete-wrapper") || input.parentElement;
  wrapper.querySelectorAll(".autocomplete-dropdown").forEach((el) => el.remove());
  const dropdown = document.createElement("div");
  dropdown.className = "autocomplete-dropdown";
  wrapper.appendChild(dropdown);

  const close = () => { dropdown.classList.remove("show"); dropdown.innerHTML = ""; };
  input.addEventListener("input", () => {
    const val = input.value.trim();
    if (!val) return close();
    const hits = engine.autocomplete(val, scope, 6);
    if (!hits.length) return close();
    dropdown.innerHTML = `<div class="autocomplete-header"><span><i class="bi bi-diagram-3 me-1"></i>Trie Suggestions for "${esc(val)}"</span><span class="badge bg-success-subtle text-success">${hits.length}</span></div>` +
      hits.map((item) => {
        const meta = (item.metadata && item.metadata[0]) || {};
        return `<div class="autocomplete-item" data-val="${esc(item.text)}"><div><div class="autocomplete-item-title">${esc(item.text)}</div><div class="autocomplete-item-meta">${esc(meta.type || "match")} &middot; ${esc(meta.subtitle || "")}</div></div><span class="badge bg-light text-secondary border">Select</span></div>`;
      }).join("");
    dropdown.classList.add("show");
    dropdown.querySelectorAll(".autocomplete-item").forEach((el) => {
      el.addEventListener("mousedown", (e) => {
        e.preventDefault();
        input.value = el.getAttribute("data-val");
        close();
        input.closest("form")?.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
      });
    });
  });
  input.addEventListener("blur", () => setTimeout(close, 160));
}

document.addEventListener("DOMContentLoaded", () => {
  detailModal = new bootstrap.Modal(document.getElementById("detailModal"));
  renderHome();
});

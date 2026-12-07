const CREDS_STORAGE_KEY = "jobfindhub_portal_creds";

function getDeviceCredsMap() {
  try {
    return JSON.parse(localStorage.getItem(CREDS_STORAGE_KEY) || "{}");
  } catch (_) {
    return {};
  }
}

function getPortalDeviceCreds(slug) {
  if (!slug) return {};
  const all = getDeviceCredsMap();
  return all[slug] || {};
}

function setPortalDeviceCreds(slug, creds) {
  if (!slug) return;
  const all = getDeviceCredsMap();
  const current = all[slug] || {};
  const next = {
    username: creds.username !== undefined ? creds.username : (current.username || ""),
    password: creds.password !== undefined && creds.password !== "" ? creds.password : (current.password || ""),
    session_token: creds.session_token !== undefined && creds.session_token !== "" ? creds.session_token : (current.session_token || ""),
  };
  if (!next.username && !next.password && !next.session_token) {
    delete all[slug];
  } else {
    all[slug] = next;
  }
  localStorage.setItem(CREDS_STORAGE_KEY, JSON.stringify(all));
}

function clearPortalDeviceCreds(slug) {
  if (!slug) return;
  const all = getDeviceCredsMap();
  delete all[slug];
  localStorage.setItem(CREDS_STORAGE_KEY, JSON.stringify(all));
}

function maskSecret(val) {
  if (!val) return "";
  if (val.length <= 4) return "••••";
  return `${val.slice(0, 2)}${"•".repeat(Math.min(8, val.length - 4))}${val.slice(-2)}`;
}

const state = {
  adapters: [],
  portals: [],
  jobs: [],
  stats: {},
  profile: {},
  selectedJobId: null,
};

async function api(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch (_) {}
    throw new Error(detail);
  }
  return res.json();
}

function showToast(message, type = "info") {
  const container = document.getElementById("toastContainer");
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => el.remove(), 4500);
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

const KNOWN_SKILLS = [
  { label: "Python", re: /\bpython\b/i },
  { label: "FastAPI", re: /\bfastapi\b/i },
  { label: "Django", re: /\bdjango\b/i },
  { label: "Flask", re: /\bflask\b/i },
  { label: "Kafka", re: /\bkafka\b/i },
  { label: "RabbitMQ", re: /\brabbitmq\b/i },
  { label: "Redis", re: /\bredis\b/i },
  { label: "Celery", re: /\bcelery\b/i },
  { label: "PostgreSQL", re: /\b(postgres|postgresql)\b/i },
  { label: "MySQL", re: /\bmysql\b/i },
  { label: "MongoDB", re: /\bmongodb\b/i },
  { label: "SQL", re: /\bsql\b/i },
  { label: "NoSQL", re: /\bnosql\b/i },
  { label: "Elasticsearch", re: /\belasticsearch\b/i },
  { label: "GraphQL", re: /\bgraphql\b/i },
  { label: "REST API", re: /\b(rest\s*api|restful)\b/i },
  { label: "gRPC", re: /\bgrpc\b/i },
  { label: "Microservices", re: /\bmicroservices?\b/i },
  { label: "Docker", re: /\bdocker\b/i },
  { label: "Kubernetes", re: /\b(kubernetes|k8s)\b/i },
  { label: "AWS", re: /\baws\b/i },
  { label: "GCP", re: /\b(gcp|google cloud)\b/i },
  { label: "Azure", re: /\bazure\b/i },
  { label: "Terraform", re: /\bterraform\b/i },
  { label: "CI/CD", re: /\bci\s*\/\s*cd\b/i },
  { label: "Git", re: /\bgit\b/i },
  { label: "Linux", re: /\blinux\b/i },
  { label: "JavaScript", re: /\bjavascript\b/i },
  { label: "TypeScript", re: /\btypescript\b/i },
  { label: "React", re: /\breact(\.js)?\b/i },
  { label: "Next.js", re: /\bnext(\.js)?\b/i },
  { label: "Node.js", re: /\bnode(\.js)?\b/i },
  { label: "Go", re: /\b(golang|go\s+language)\b/i },
  { label: "Java", re: /\bjava\b/i },
  { label: "Spring Boot", re: /\bspring\s*boot\b/i },
  { label: "Rust", re: /\brust\b/i },
  { label: "C++", re: /\bc\+\+/i },
  { label: "Machine Learning", re: /\bmachine\s+learning\b/i },
  { label: "LLM / GenAI", re: /\b(llm|large\s+language\s+model|generative\s+ai|genai)\b/i },
  { label: "PyTorch", re: /\bpytorch\b/i },
  { label: "TensorFlow", re: /\btensorflow\b/i },
  { label: "Pandas", re: /\bpandas\b/i },
  { label: "Spark", re: /\b(spark|pyspark)\b/i },
  { label: "Airflow", re: /\bairflow\b/i },
  { label: "Fluent English", re: /\b(fluent\s+english|english\s+fluency|excellent\s+english|strong\s+english|proficient\s+in\s+english|c1\s+english|c2\s+english)\b/i },
  { label: "English", re: /\benglish\b/i },
];

function extractRequirementsSummary(job) {
  const fullText = `${job.title || ""}\n${job.description || ""}`;
  const skills = [];
  const seenLower = new Set();

  // Match known skills & topics
  for (const item of KNOWN_SKILLS) {
    if (item.label === "English" && seenLower.has("fluent english")) continue;
    if (item.re.test(fullText) && !seenLower.has(item.label.toLowerCase())) {
      skills.push(item.label);
      seenLower.add(item.label.toLowerCase());
    }
  }

  // Extract years of experience if mentioned
  const expMatch = fullText.match(/(\d+\s*\+?\s*(?:-\s*\d+\s*)?years?\s+(?:of\s+)?experience)/i);
  if (expMatch && !seenLower.has(expMatch[1].toLowerCase())) {
    skills.push(expMatch[1].replace(/\s+/g, " ").trim());
    seenLower.add(expMatch[1].toLowerCase());
  }

  // Include portal tags that aren't already represented
  for (const t of job.tags || []) {
    const clean = String(t || "").trim();
    if (clean && !seenLower.has(clean.toLowerCase())) {
      skills.push(clean);
      seenLower.add(clean.toLowerCase());
    }
  }

  // Extract key requirement sentences/lines
  const reqPatterns = /(must have|required|requirement|qualification|experience with|experience in|proficient in|proficiency in|knowledge of|fluent|strong understanding|familiarity with|hands-on|years of|bachelor|master's|ability to)/i;
  const rawLines = (job.description || "")
    .split(/\n+|(?<=[.!?])\s+/)
    .map((s) => s.replace(/^[\s•\-*–]+/, "").trim())
    .filter((s) => s.length >= 18 && s.length <= 220);

  const highlights = [];
  const seenLines = new Set();
  for (const line of rawLines) {
    if (reqPatterns.test(line) && !seenLines.has(line.toLowerCase())) {
      highlights.push(line);
      seenLines.add(line.toLowerCase());
      if (highlights.length >= 5) break;
    }
  }

  return { skills: skills.slice(0, 16), highlights };
}

// Navigation tabs
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
  });
});

async function loadInitial() {
  const [adaptersData, portalsData, statsData] = await Promise.all([
    api("/api/adapters"),
    api("/api/portals"),
    api("/api/stats"),
  ]);
  state.adapters = adaptersData.adapters;
  state.portals = portalsData.portals;
  state.stats = statsData;

  populateAdapterSelect();
  renderPortals();
  renderPortalFilter();
  renderStats();
  await loadJobs();
}

function renderStats() {
  const s = state.stats;
  const bs = s.by_status || {};
  const cards = [
    { label: "Total Jobs", value: s.total || 0 },
    { label: "New", value: bs.new || 0 },
    { label: "Saved", value: bs.saved || 0 },
    { label: "Applied", value: bs.applied || 0 },
    { label: "Interview", value: bs.interview || 0 },
  ];
  document.getElementById("statsBar").innerHTML = cards
    .map(
      (c) => `
    <div class="stat-card">
      <div class="stat-label">${c.label}</div>
      <div class="stat-value">${c.value}</div>
    </div>`
    )
    .join("");
}

function renderPortalFilter() {
  const sel = document.getElementById("portalFilter");
  const current = sel.value;
  const countMap = {};
  (state.stats.by_portal || []).forEach((item) => {
    countMap[item.portal_id] = item.count || 0;
  });
  const total = state.stats.total || 0;
  sel.innerHTML =
    `<option value="">All Portals (${total})</option>` +
    state.portals
      .map((p) => `<option value="${p.id}">${escapeHtml(p.name)} (${countMap[p.id] || 0})</option>`)
      .join("");
  sel.value = current;
}

async function loadJobs() {
  const q = document.getElementById("searchInput").value.trim();
  const portalId = document.getElementById("portalFilter").value;
  const status = document.getElementById("statusFilter").value;
  const remoteOnly = document.getElementById("remoteFilter").checked;

  const params = new URLSearchParams();
  if (q) params.set("q", q);
  if (portalId) params.set("portal_id", portalId);
  if (status) params.set("status", status);
  if (remoteOnly) params.set("remote_only", "true");

  const data = await api(`/api/jobs?${params.toString()}`);
  state.jobs = data.jobs;
  renderJobsList();
}

function renderJobsList() {
  const listEl = document.getElementById("jobsList");
  if (!state.jobs.length) {
    listEl.innerHTML = `<div class="empty-state">No jobs match your filters. Click <strong>Sync All Portals</strong> to fetch jobs!</div>`;
    document.getElementById("jobDetail").innerHTML = `<div class="empty-state">No job selected.</div>`;
    return;
  }

  if (!state.selectedJobId || !state.jobs.some((j) => j.id === state.selectedJobId)) {
    state.selectedJobId = state.jobs[0].id;
  }

  listEl.innerHTML = state.jobs
    .map((j) => {
      const active = j.id === state.selectedJobId ? "active" : "";
      const statusBadge =
        j.status === "applied"
          ? `<span class="badge badge-applied">Applied</span>`
          : j.status === "saved"
          ? `<span class="badge badge-saved">Saved</span>`
          : `<span class="badge">${escapeHtml(j.status)}</span>`;

      return `
      <div class="job-card ${active}" data-id="${j.id}">
        <div class="job-card-top">
          <span class="badge">${escapeHtml(j.portal_name)}</span>
          ${statusBadge}
        </div>
        <h4>${escapeHtml(j.title)}</h4>
        <div class="job-meta">
          <span>${escapeHtml(j.company || "Company")}</span>
          <span>•</span>
          <span>${escapeHtml(j.location || (j.is_remote ? "Remote" : "Unspecified"))}</span>
          ${j.salary ? `<span>• ${escapeHtml(j.salary)}</span>` : ""}
        </div>
      </div>`;
    })
    .join("");

  listEl.querySelectorAll(".job-card").forEach((card) => {
    card.addEventListener("click", () => {
      state.selectedJobId = Number(card.dataset.id);
      renderJobsList();
    });
  });

  renderJobDetail();
}

function renderJobDetail() {
  const detailEl = document.getElementById("jobDetail");
  const job = state.jobs.find((j) => j.id === state.selectedJobId);
  if (!job) {
    detailEl.innerHTML = `<div class="empty-state">Select a job to review details.</div>`;
    return;
  }

  const statuses = ["new", "saved", "applied", "interview", "rejected", "archived"];
  const reqSummary = extractRequirementsSummary(job);

  const reqSkillsHtml = reqSummary.skills
    .map((s) => `<span class="req-chip">${escapeHtml(s)}</span>`)
    .join("");

  const highlightsHtml = reqSummary.highlights.length
    ? `<ul class="req-bullets">${reqSummary.highlights.map((h) => `<li>${escapeHtml(h)}</li>`).join("")}</ul>`
    : `<p class="muted" style="margin:6px 0 0 0;">No detailed requirement lines found in summary — review full description below or open portal.</p>`;

  detailEl.innerHTML = `
    <div class="detail-header">
      <div>
        <span class="badge">${escapeHtml(job.portal_name)}</span>
        <h2>${escapeHtml(job.title)}</h2>
        <div class="job-meta">
          <strong>${escapeHtml(job.company || "Unknown Company")}</strong>
          <span>• ${escapeHtml(job.location || (job.is_remote ? "Remote" : "Unspecified"))}</span>
          ${job.salary ? `<span>• ${escapeHtml(job.salary)}</span>` : ""}
          ${job.job_type ? `<span>• ${escapeHtml(job.job_type)}</span>` : ""}
          ${job.posted_at ? `<span>• Posted: ${escapeHtml(job.posted_at)}</span>` : ""}
        </div>
      </div>
      <div class="detail-actions">
        <a id="downloadCvBtn" href="/api/jobs/${job.id}/resume.pdf" class="btn btn-success" title="Download 1-page ATS-tailored PDF CV">
          ⬇ PDF CV
        </a>
        <a id="downloadDocxBtn" href="/api/jobs/${job.id}/resume.docx" class="btn" title="Download 1-page ATS-tailored Word (.docx) CV">
          ⬇ Word CV
        </a>
        <a id="applyLinkBtn" href="${escapeHtml(job.apply_url || job.url)}" target="_blank" rel="noopener noreferrer" class="btn btn-primary">
          Apply on ${escapeHtml(job.portal_name)} ↗
        </a>
      </div>
    </div>

    <div class="status-pills">
      ${statuses
        .map(
          (st) =>
            `<button class="status-pill ${job.status === st ? "active" : ""}" data-status="${st}">${st.toUpperCase()}</button>`
        )
        .join("")}
    </div>

    <div class="req-summary-card">
      <div class="req-summary-title">Requirements &amp; Skills Summary</div>
      ${
        reqSkillsHtml
          ? `<div class="req-chips">${reqSkillsHtml}</div>`
          : `<p class="muted" style="margin:4px 0;">No specific skill keywords detected in snippet.</p>`
      }
      <div id="atsMatchBox" class="ats-match-box">Checking ATS CV alignment...</div>
      ${highlightsHtml}
    </div>

    <div class="description-box">${escapeHtml(job.description || "No description provided. Click Apply to view on portal.")}</div>

    <div class="notes-box">
      <label for="jobNotes"><strong>Application Notes</strong></label>
      <textarea id="jobNotes" rows="3" placeholder="Add interview dates, recruiter contact, or follow-up notes...">${escapeHtml(job.notes || "")}</textarea>
      <div>
        <button id="saveNotesBtn" class="btn">Save Notes</button>
      </div>
    </div>
  `;

  // Fetch strict ATS CV alignment (matched vs missing skills, never fabricated)
  api(`/api/jobs/${job.id}/resume-analysis`)
    .then((res) => {
      const box = document.getElementById("atsMatchBox");
      if (!box || state.selectedJobId !== job.id) return;
      const a = res.analysis;
      const matched = (a.matched_keywords || [])
        .map((k) => `<span class="req-chip req-chip-match">✓ ${escapeHtml(k)}</span>`)
        .join("");
      const missing = (a.missing_keywords || [])
        .map((k) => `<span class="req-chip req-chip-missing">! ${escapeHtml(k)}</span>`)
        .join("");
      box.innerHTML = `
        <div class="ats-match-row">
          <span class="muted"><strong>CV Match (Factual):</strong></span>
          ${matched || `<span class="muted">General backend profile aligned</span>`}
        </div>
        ${
          missing
            ? `<div class="ats-match-row" style="margin-top:4px;">
                 <span class="muted"><strong>Not in CV (not fabricated):</strong></span>
                 ${missing}
               </div>`
            : ""
        }
      `;
    })
    .catch(() => {
      const box = document.getElementById("atsMatchBox");
      if (box) box.innerHTML = "";
    });

  detailEl.querySelectorAll(".status-pill").forEach((pill) => {
    pill.addEventListener("click", async () => {
      await updateJobStatus(job.id, pill.dataset.status, document.getElementById("jobNotes").value);
    });
  });

  document.getElementById("saveNotesBtn").addEventListener("click", async () => {
    await updateJobStatus(job.id, job.status, document.getElementById("jobNotes").value);
    showToast("Notes saved", "ok");
  });

  document.getElementById("applyLinkBtn").addEventListener("click", async () => {
    if (job.status === "new" || job.status === "saved") {
      await updateJobStatus(job.id, "applied", document.getElementById("jobNotes").value);
      showToast(`Opened ${job.portal_name} & marked as Applied`, "ok");
    }
  });
}

async function updateJobStatus(jobId, status, notes) {
  const data = await api(`/api/jobs/${jobId}`, {
    method: "PATCH",
    body: JSON.stringify({ status, notes }),
  });
  const idx = state.jobs.findIndex((j) => j.id === jobId);
  if (idx >= 0) state.jobs[idx] = data.job;
  state.stats = await api("/api/stats");
  renderStats();
  renderJobsList();
}

// Portals UI
function renderPortals() {
  const grid = document.getElementById("portalsGrid");
  grid.innerHTML = state.portals
    .map((p) => {
      const syncClass =
        p.last_sync_status === "ok"
          ? "badge-ok"
          : p.last_sync_status === "blocked"
          ? "badge-blocked"
          : p.last_sync_status === "error"
          ? "badge-error"
          : "";
      const localCreds = getPortalDeviceCreds(p.slug);
      const hasLocal = Boolean(localCreds.username || localCreds.password || localCreds.session_token);
      const credsBadge = hasLocal
        ? `<span class="badge badge-ok">Saved on This Device (${escapeHtml(maskSecret(localCreds.username) || "Token")})</span>`
        : `<span class="badge">No Local Credentials</span>`;

      return `
      <div class="card portal-card">
        <div class="portal-card-head">
          <div>
            <h3 style="margin:0">${escapeHtml(p.name)}</h3>
            <span class="muted">${escapeHtml(p.adapter_type)} • ${p.enabled ? "Enabled" : "Disabled"}</span>
          </div>
          <span class="badge ${syncClass}">${escapeHtml(p.last_sync_status || "never")}</span>
        </div>
        <div class="job-meta">
          <span>Query: <strong>${escapeHtml(p.search_query || "—")}</strong></span>
          <span>Location: <strong>${escapeHtml(p.location || "Any")}</strong></span>
        </div>
        <div>${credsBadge}</div>
        <p class="muted">${escapeHtml(p.last_sync_message || "Not synced yet.")}</p>
        <div class="portal-card-actions">
          <button class="btn btn-primary sync-one-btn" data-id="${p.id}">↻ Sync</button>
          <button class="btn edit-portal-btn" data-id="${p.id}">Edit / Credentials</button>
          ${p.base_url ? `<a href="${escapeHtml(p.base_url)}" target="_blank" rel="noopener noreferrer" class="btn">Open ↗</a>` : ""}
          <button class="btn btn-danger delete-portal-btn" data-id="${p.id}">Delete</button>
        </div>
      </div>`;
    })
    .join("");

  grid.querySelectorAll(".sync-one-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      btn.disabled = true;
      btn.textContent = "Syncing...";
      try {
        const p = state.portals.find((x) => x.id === Number(btn.dataset.id));
        const localCreds = p ? getPortalDeviceCreds(p.slug) : {};
        const res = await api(`/api/portals/${btn.dataset.id}/sync`, {
          method: "POST",
          body: JSON.stringify({
            username: localCreds.username || "",
            password: localCreds.password || "",
            session_token: localCreds.session_token || "",
          }),
        });
        const s = res.sync;
        showToast(`${s.name}: ${s.message}`, s.status);
        await refreshAll();
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        btn.disabled = false;
        btn.textContent = "↻ Sync";
      }
    });
  });

  grid.querySelectorAll(".edit-portal-btn").forEach((btn) => {
    btn.addEventListener("click", () => openPortalModal(Number(btn.dataset.id)));
  });

  grid.querySelectorAll(".delete-portal-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!confirm("Delete this portal and all its fetched jobs?")) return;
      await api(`/api/portals/${btn.dataset.id}`, { method: "DELETE" });
      showToast("Portal deleted", "ok");
      await refreshAll();
    });
  });
}

function populateAdapterSelect() {
  const sel = document.getElementById("portalAdapter");
  sel.innerHTML = state.adapters
    .map((a) => `<option value="${a.type}">${escapeHtml(a.label)}</option>`)
    .join("");
  sel.addEventListener("change", updateAdapterHint);
}

function updateAdapterHint() {
  const type = document.getElementById("portalAdapter").value;
  const meta = state.adapters.find((a) => a.type === type);
  document.getElementById("adapterHint").textContent = meta ? meta.hint : "";
  const urlInput = document.getElementById("portalBaseUrl");
  if (!document.getElementById("portalId").value && meta && meta.default_url) {
    urlInput.value = meta.default_url;
  }
}

function openPortalModal(portalId = null) {
  const modal = document.getElementById("portalModal");
  const isEdit = portalId !== null;
  document.getElementById("modalTitle").textContent = isEdit ? "Edit Portal & Credentials" : "Add Job Portal";
  document.getElementById("clearCredsWrap").style.display = isEdit ? "inline-flex" : "none";
  document.getElementById("portalClearCreds").checked = false;

  if (isEdit) {
    const p = state.portals.find((x) => x.id === portalId);
    const localCreds = getPortalDeviceCreds(p.slug);
    document.getElementById("portalId").value = p.id;
    document.getElementById("portalName").value = p.name;
    document.getElementById("portalAdapter").value = p.adapter_type;
    document.getElementById("portalBaseUrl").value = p.base_url || "";
    document.getElementById("portalQuery").value = p.search_query || "";
    document.getElementById("portalLocation").value = p.location || "";
    document.getElementById("portalUsername").value = localCreds.username || "";
    document.getElementById("portalUsername").placeholder = localCreds.username
      ? `Saved on device: ${maskSecret(localCreds.username)}`
      : "Optional (stored only on this device)";
    document.getElementById("portalPassword").value = "";
    document.getElementById("portalPassword").placeholder = localCreds.password
      ? "Saved on device (leave blank to keep)"
      : "Optional (stored only on this device)";
    document.getElementById("portalToken").value = "";
    document.getElementById("portalToken").placeholder = localCreds.session_token
      ? "Saved on device (leave blank to keep)"
      : "Optional cookie or API token (stored only on this device)";
    document.getElementById("portalExtra").value = JSON.stringify(p.extra_config || {}, null, 2);
    document.getElementById("portalEnabled").checked = p.enabled;
  } else {
    document.getElementById("portalForm").reset();
    document.getElementById("portalId").value = "";
    document.getElementById("portalUsername").placeholder = "Optional";
    document.getElementById("portalExtra").value = JSON.stringify({ limit: 30 }, null, 2);
    document.getElementById("portalEnabled").checked = true;
  }
  updateAdapterHint();
  modal.classList.remove("hidden");
}

function closePortalModal() {
  document.getElementById("portalModal").classList.add("hidden");
}

document.getElementById("addPortalBtn").addEventListener("click", () => openPortalModal(null));
document.getElementById("closeModalBtn").addEventListener("click", closePortalModal);
document.getElementById("cancelModalBtn").addEventListener("click", closePortalModal);

document.getElementById("portalForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("portalId").value;
  let extraConfig = {};
  const extraRaw = document.getElementById("portalExtra").value.trim();
  if (extraRaw) {
    try {
      extraConfig = JSON.parse(extraRaw);
    } catch (_) {
      showToast("Extra Config must be valid JSON", "error");
      return;
    }
  }

  const payload = {
    name: document.getElementById("portalName").value.trim(),
    adapter_type: document.getElementById("portalAdapter").value,
    base_url: document.getElementById("portalBaseUrl").value.trim(),
    search_query: document.getElementById("portalQuery").value.trim(),
    location: document.getElementById("portalLocation").value.trim(),
    enabled: document.getElementById("portalEnabled").checked,
    extra_config: extraConfig,
  };

  const uname = document.getElementById("portalUsername").value.trim();
  const pwd = document.getElementById("portalPassword").value;
  const tok = document.getElementById("portalToken").value.trim();
  const clearCreds = Boolean(id && document.getElementById("portalClearCreds").checked);

  try {
    let savedPortal;
    if (id) {
      const res = await api(`/api/portals/${id}`, { method: "PUT", body: JSON.stringify(payload) });
      savedPortal = res.portal;
      showToast("Portal updated (credentials kept on this device only)", "ok");
    } else {
      const res = await api("/api/portals", { method: "POST", body: JSON.stringify(payload) });
      savedPortal = res.portal;
      showToast("Portal added (credentials kept on this device only)", "ok");
    }

    if (clearCreds) {
      clearPortalDeviceCreds(savedPortal.slug);
    } else if (uname || pwd || tok) {
      setPortalDeviceCreds(savedPortal.slug, {
        username: uname,
        password: pwd,
        session_token: tok,
      });
    }

    closePortalModal();
    await refreshAll();
  } catch (err) {
    showToast(err.message, "error");
  }
});

// Sync All
document.getElementById("syncAllBtn").addEventListener("click", async () => {
  const btn = document.getElementById("syncAllBtn");
  btn.disabled = true;
  btn.textContent = "Syncing all...";
  try {
    const credentials = {};
    state.portals
      .filter((p) => p.enabled)
      .forEach((p) => {
        const c = getPortalDeviceCreds(p.slug);
        if (c.username || c.password || c.session_token) {
          credentials[String(p.id)] = {
            username: c.username || "",
            password: c.password || "",
            session_token: c.session_token || "",
          };
        }
      });
    const res = await api("/api/sync-all", {
      method: "POST",
      body: JSON.stringify({ credentials }),
    });
    (res.results || []).forEach((r) => showToast(`${r.name}: ${r.message}`, r.status));
    await refreshAll();
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<span class="btn-icon">↻</span> Sync All Portals`;
  }
});

// Filters
let searchTimer = null;
document.getElementById("searchInput").addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(loadJobs, 250);
});
document.getElementById("portalFilter").addEventListener("change", loadJobs);
document.getElementById("statusFilter").addEventListener("change", loadJobs);
document.getElementById("remoteFilter").addEventListener("change", loadJobs);
document.getElementById("clearFiltersBtn").addEventListener("click", () => {
  document.getElementById("searchInput").value = "";
  document.getElementById("portalFilter").value = "";
  document.getElementById("statusFilter").value = "all";
  document.getElementById("remoteFilter").checked = false;
  loadJobs();
});

async function refreshAll() {
  const [portalsData, statsData] = await Promise.all([api("/api/portals"), api("/api/stats")]);
  state.portals = portalsData.portals;
  state.stats = statsData;
  renderPortals();
  renderPortalFilter();
  renderStats();
  await loadJobs();
}

loadInitial().catch((err) => showToast(`Failed to load: ${err.message}`, "error"));

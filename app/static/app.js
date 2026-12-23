// Elevix — Modern Analytics Dashboard Client (zero-build vanilla JS + inline SVG)

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

const VIEW_ORDER = ["insights", "match", "toolkit", "compare", "settings"];
const VIEW_TITLES = {
  insights: "Career Insights",
  match: "Job Match",
  toolkit: "Career Toolkit",
  compare: "Compare Versions",
  settings: "Settings",
};

const SAMPLE_STUDENT_RESUME = `Aarav Sharma
aarav.sharma@example.edu | github.com/aarav-sharma | linkedin.com/in/aarav-sharma

EDUCATION
Bachelor of Technology in Computer Science & Engineering — State Institute of Technology
Expected Graduation: 2024 - 2028 (3rd Semester) | CGPA: 8.7 / 10

TECHNICAL SKILLS
Languages: C, C++, Python, SQL
Backend & Web: Flask, SQLAlchemy, REST APIs, HTML/CSS
Databases: MySQL, MongoDB, Supabase
Tools & Practices: Git, Testing, Pytest, Linux

PROJECTS
Campus Expense & Split Tracker | Python, Flask, SQLAlchemy, MySQL, Pytest
- Built a full-stack REST API with Flask and SQLAlchemy ORM to track shared hostel expenses for 60+ student users.
- Designed normalized MySQL schemas and wrote 35+ automated Pytest unit and integration tests covering settlement logic.
- Reduced query latency by 40% by adding composite indexes on transaction timestamps and group IDs.

StudySync Collaborative Notes Hub | Python, Flask, MongoDB, Supabase, Git
- Developed a real-time study notes and quiz-sharing portal backed by MongoDB and Supabase authentication.
- Implemented tag-based search and version history, supporting 200+ uploaded course summaries during exam week.

LRU Cache & Memory Allocator Simulator | C, C++
- Implemented a fixed-block memory allocator and O(1) LRU cache in C and C++ using doubly linked lists and hash maps.
- Verified memory safety and edge cases with automated test suites achieving 95% branch coverage.

COURSEWORK & ACHIEVEMENTS
Data Structures & Algorithms, Database Management Systems, Operating Systems, Software Testing
- Finalist, University Hackathon 2025 (Top 5 of 48 teams) for building an accessible timetable planner.`;

const SAMPLE_EXPERIENCED_RESUME = `Priya Nair
priya.nair@example.com | +1 (415) 555-0194 | github.com/priyanair-dev | linkedin.com/in/priyanair

SUMMARY
Backend & Full-Stack Software Engineer with 5+ years of experience designing high-throughput Python services, containerized APIs, and distributed data pipelines.

EXPERIENCE
Senior Backend Engineer — CloudScale Systems (2022 - Present)
- Architected and deployed 12+ Python and FastAPI microservices handling 18M daily REST API requests at 99.97% uptime.
- Reduced p95 endpoint latency by 46% by introducing Redis caching layers and optimizing PostgreSQL query plans.
- Containerized production workloads with Docker and automated CI/CD pipelines, cutting release times from 45 minutes to 7 minutes.
- Mentored 4 junior engineers through code reviews, design docs, and automated Pytest regression suites.

Software Engineer — FinPulse Analytics (2020 - 2022)
- Built real-time transaction ingestion pipelines in Python, PostgreSQL, and Redis processing $120M+ in monthly volume.
- Collaborated with frontend and QA teams to ship customer-facing analytics dashboards and strengthen API test coverage to 91%.
- Led migration of legacy monolithic jobs to Dockerized worker queues, lowering cloud compute costs by 28%.

TECHNICAL SKILLS
Languages: Python, TypeScript, SQL
Frameworks & APIs: FastAPI, Flask, REST APIs, React
Data & Infrastructure: PostgreSQL, Redis, Docker, Linux, CI/CD, Git, Pytest

PROJECTS
OpenMetrics Telemetry Collector | Python, FastAPI, Docker, PostgreSQL, Redis
- Created an open-source service health aggregator ingesting structured logs and latency histograms with sub-second alerting.

EDUCATION
B.S. in Computer Science — University of California, Davis (2016 - 2020)`;

const SUN_SVG = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>`;
const MOON_SVG = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>`;
const COPY_SVG = `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>`;
const CHECK_SVG = `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>`;

// Core DOM elements
const form = $("#analyzer-form");
const fileInput = $("#resume-file");
const dropzone = $("#dropzone");
const fileName = $("#file-name");
const resumeText = $("#resume-text");
const charCount = $("#char-count");
const targetRoleSelect = $("#target-role");
const scoringModeSelect = $("#scoring-mode");
const uploadPanel = $("#upload-panel");
const activeResumeBar = $("#active-resume-bar");
const toggleUploadPanelBtn = $("#toggle-upload-panel");
const toast = $("#toast");
const content = $("#insights-content");
const emptyInsights = $("#insights-empty");
const exportButton = $("#print-report");
const sidebar = $("#sidebar");
const scrim = $("#sidebar-scrim");
const menuToggle = $("#menu-toggle");
const themeButton = $("#theme-toggle");

// Application state
let latestAnalysis = null;
let latestReadinessData = null;
let currentResumeText = "";
let roadmapData = null;
let toastTimer = null;

// Utilities
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  '"': "&quot;",
  "'": "&#039;",
}[char]));

const asArray = (value) => (Array.isArray(value) ? value : []);
const clampScore = (value) => Math.max(0, Math.min(100, Math.round(Number(value) || 0)));
const scoreText = (value) => (value === null || value === undefined ? "N/A" : `${clampScore(value)}%`);

function scoreAccent(score) {
  const val = clampScore(score);
  if (val >= 80) return "var(--chart-good)";
  if (val >= 55) return "var(--chart-warn)";
  return "var(--chart-low)";
}

function barFillClass(percent) {
  const val = clampScore(percent);
  if (val >= 80) return "fill-good";
  if (val >= 50) return "fill-warn";
  return "fill-low";
}

function setText(selector, text) {
  const el = $(selector);
  if (el) el.textContent = text;
}

function setHtml(selector, html) {
  const el = $(selector);
  if (el) el.innerHTML = html;
}

function updateCharCount() {
  if (!charCount || !resumeText) return;
  charCount.textContent = `${resumeText.value.length.toLocaleString()} / 50,000`;
}

function notify(message, type = "error") {
  if (!toast) return;
  clearTimeout(toastTimer);
  toast.textContent = message;
  toast.classList.toggle("success", type === "success");
  toast.classList.add("visible");
  toastTimer = setTimeout(() => toast.classList.remove("visible"), 4500);
}

async function requestJson(url, options) {
  const response = await fetch(url, options);
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error("The server returned an unreadable response. Please try again.");
  }
  if (!response.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((item) => item.msg).join("; ")
      : data.detail;
    throw new Error(detail || "The request could not be completed.");
  }
  return data;
}

function setLoading(button, loading, label) {
  if (!button) return;
  if (loading) {
    button.dataset.originalLabel = button.innerHTML;
    button.disabled = true;
    button.innerHTML = `<span class="loading-label">${escapeHtml(label)}</span><span class="loading-dots" aria-hidden="true">...</span>`;
  } else {
    button.disabled = false;
    button.innerHTML = button.dataset.originalLabel || escapeHtml(label);
    delete button.dataset.originalLabel;
  }
}

// ---------------------------------------------------------------------------
// 1. App-Style View Switching & Keyboard Shortcuts (1..5)
// ---------------------------------------------------------------------------
function closeSidebar() {
  if (sidebar) sidebar.classList.remove("open");
  if (scrim) scrim.hidden = true;
  if (menuToggle) menuToggle.setAttribute("aria-expanded", "false");
}

function switchView(viewName) {
  const targetView = VIEW_ORDER.includes(viewName) ? viewName : "insights";

  $$(".view-pane[data-view]").forEach((pane) => {
    pane.hidden = pane.dataset.view !== targetView;
  });

  $$(".nav-link[data-view]").forEach((link) => {
    const isActive = link.dataset.view === targetView;
    link.classList.toggle("active", isActive);
    if (isActive) {
      link.setAttribute("aria-current", "page");
    } else {
      link.removeAttribute("aria-current");
    }
  });

  setText("#current-view-title", VIEW_TITLES[targetView] || "Career Insights");
  closeSidebar();

  const mainEl = $("main");
  if (mainEl) mainEl.scrollTop = 0;
  window.scrollTo({ top: 0, behavior: "auto" });
}

document.addEventListener("click", (event) => {
  const navLink = event.target.closest(".nav-link[data-view]");
  if (navLink) {
    event.preventDefault();
    switchView(navLink.dataset.view);
    return;
  }

  const gotoTrigger = event.target.closest("[data-goto-view]");
  if (gotoTrigger) {
    event.preventDefault();
    switchView(gotoTrigger.dataset.gotoView);
    return;
  }

  const copyBtn = event.target.closest(".copy-btn[data-copy]");
  if (copyBtn) {
    event.preventDefault();
    handleCopyButton(copyBtn);
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    closeSidebar();
    return;
  }
  if (event.ctrlKey || event.altKey || event.metaKey || event.shiftKey) return;

  const target = event.target;
  if (
    target &&
    (target.tagName === "INPUT" ||
      target.tagName === "TEXTAREA" ||
      target.tagName === "SELECT" ||
      target.isContentEditable ||
      target.closest?.('[contenteditable="true"]'))
  ) {
    return;
  }

  const index = Number(event.key) - 1;
  if (Number.isInteger(index) && index >= 0 && index < VIEW_ORDER.length && event.key.length === 1) {
    event.preventDefault();
    switchView(VIEW_ORDER[index]);
  }
});

// ---------------------------------------------------------------------------
// 5. Power-User 1-Click Copy
// ---------------------------------------------------------------------------
async function copyTextToClipboard(text) {
  if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
    await navigator.clipboard.writeText(text);
    return;
  }
  const helper = document.createElement("textarea");
  helper.value = text;
  helper.setAttribute("readonly", "");
  helper.style.position = "fixed";
  helper.style.opacity = "0";
  document.body.appendChild(helper);
  helper.select();
  document.execCommand("copy");
  helper.remove();
}

async function handleCopyButton(button) {
  const text = button.dataset.copy || "";
  if (!text) return;
  try {
    await copyTextToClipboard(text);
    if (!button.dataset.originalHtml) {
      button.dataset.originalHtml = button.innerHTML;
    }
    clearTimeout(Number(button.dataset.copyTimer || 0));
    button.classList.add("copied");
    button.innerHTML = `${CHECK_SVG}<span>Copied</span>`;
    notify("Copied to clipboard.", "success");
    const timer = setTimeout(() => {
      button.classList.remove("copied");
      if (button.dataset.originalHtml) {
        button.innerHTML = button.dataset.originalHtml;
      }
    }, 1800);
    button.dataset.copyTimer = String(timer);
  } catch {
    notify("Could not copy to clipboard.");
  }
}

// ---------------------------------------------------------------------------
// 3. Inline SVG Data Visualizations (Zero Dependencies)
// ---------------------------------------------------------------------------
function renderRadialGauge(score, accentColor, label = "Score") {
  const pct = clampScore(score);
  const color = accentColor || scoreAccent(pct);
  const radius = 34;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - pct / 100);

  return `<svg class="radial-gauge" viewBox="0 0 84 84" width="72" height="72" role="img" aria-label="${escapeHtml(label)}: ${pct}%">
    <circle cx="42" cy="42" r="${radius}" fill="none" style="stroke:var(--border-strong, currentColor)" stroke-opacity="0.35" stroke-width="7"></circle>
    <circle cx="42" cy="42" r="${radius}" fill="none" style="stroke:${escapeHtml(color)}" stroke-width="7" stroke-linecap="round" stroke-dasharray="${circumference.toFixed(2)}" stroke-dashoffset="${dashOffset.toFixed(2)}" transform="rotate(-90 42 42)"></circle>
    <text x="42" y="42" text-anchor="middle" dominant-baseline="central" fill="currentColor" font-size="16" font-weight="700" style="font-variant-numeric:tabular-nums">${pct}%</text>
  </svg>`;
}

function compactRadarLabel(name) {
  const text = String(name || "").trim();
  const shortMap = {
    "Technical depth": "Tech Depth",
    "Technical skills": "Tech Skills",
    "Project impact": "Projects",
    "Experience depth": "Experience",
    "Communication & clarity": "Clarity",
    "Leadership & ownership": "Leadership",
    "Problem solving": "Problem Solving",
    "Domain alignment": "Domain Fit",
    "Education & credentials": "Education",
    "Tooling & ecosystem": "Tooling",
  };
  for (const [key, short] of Object.entries(shortMap)) {
    if (text.toLowerCase() === key.toLowerCase()) return short;
  }
  return text.length > 15 ? `${text.slice(0, 14)}…` : text;
}

function renderRadarChart(indicators) {
  const items = asArray(indicators).slice(0, 6);
  if (items.length < 3) {
    return '<p class="micro-copy">Not enough indicators to plot a Career DNA radar.</p>';
  }

  const cx = 130;
  const cy = 110;
  const maxR = 68;
  const labelR = maxR + 17;
  const count = items.length;
  const levels = [0.25, 0.5, 0.75, 1];

  const pointAt = (index, radius) => {
    const angle = -Math.PI / 2 + (2 * Math.PI * index) / count;
    return {
      x: cx + radius * Math.cos(angle),
      y: cy + radius * Math.sin(angle),
      angle,
    };
  };

  const gridPolygons = levels.map((lvl) => {
    const pts = items.map((_, i) => {
      const p = pointAt(i, maxR * lvl);
      return `${p.x.toFixed(1)},${p.y.toFixed(1)}`;
    }).join(" ");
    return `<polygon points="${pts}" fill="none" style="stroke:var(--border-strong, currentColor)" stroke-opacity="${lvl === 1 ? "0.7" : "0.4"}" stroke-width="1"></polygon>`;
  }).join("");

  const axisLines = items.map((_, i) => {
    const p = pointAt(i, maxR);
    return `<line x1="${cx}" y1="${cy}" x2="${p.x.toFixed(1)}" y2="${p.y.toFixed(1)}" style="stroke:var(--border-strong, currentColor)" stroke-opacity="0.45" stroke-width="1"></line>`;
  }).join("");

  const dataCoords = items.map((item, i) => {
    const ratio = clampScore(item.score) / 100;
    return pointAt(i, Math.max(4, maxR * ratio));
  });

  const dataPointsStr = dataCoords.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");

  const vertexDots = dataCoords.map((p, i) => {
    const score = clampScore(items[i].score);
    return `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="3.5" style="fill:var(--chart-primary);stroke:var(--chart-secondary)" stroke-width="1.5"><title>${escapeHtml(items[i].name)}: ${score}%</title></circle>`;
  }).join("");

  const labels = items.map((item, i) => {
    const p = pointAt(i, labelR);
    const cos = Math.cos(p.angle);
    const sin = Math.sin(p.angle);
    let anchor = "middle";
    if (cos > 0.25) anchor = "start";
    else if (cos < -0.25) anchor = "end";
    const dy = sin > 0.5 ? "0.8em" : sin < -0.5 ? "-0.2em" : "0.35em";
    return `<text x="${p.x.toFixed(1)}" y="${p.y.toFixed(1)}" dy="${dy}" text-anchor="${anchor}" style="fill:var(--muted, currentColor)" font-size="9.5" font-weight="600">${escapeHtml(compactRadarLabel(item.name))}</text>`;
  }).join("");

  return `<svg class="dna-radar" viewBox="0 0 260 220" width="100%" height="220" role="img" aria-label="Career DNA 6-axis radar chart">
    <defs>
      <linearGradient id="dna-radar-fill" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" style="stop-color:var(--chart-primary)" stop-opacity="0.32"></stop>
        <stop offset="100%" style="stop-color:var(--chart-secondary)" stop-opacity="0.16"></stop>
      </linearGradient>
    </defs>
    ${gridPolygons}
    ${axisLines}
    <polygon points="${dataPointsStr}" fill="url(#dna-radar-fill)" style="stroke:var(--chart-primary)" stroke-width="2" stroke-linejoin="round"></polygon>
    ${vertexDots}
    ${labels}
  </svg>`;
}

// ---------------------------------------------------------------------------
// 4. Shared Render Helpers (Safe Lists, Denominators, Semantic Bars)
// ---------------------------------------------------------------------------
function renderBars(items, kind = "metric") {
  return asArray(items).map((item) => {
    const score = item.score;
    const hasMax = item.max_score !== undefined && item.max_score !== null && Number(item.max_score) > 0;
    let shown;
    let width;
    if (score === null || score === undefined) {
      shown = "N/A";
      width = 0;
    } else if (hasMax) {
      const numericScore = Math.max(0, Number(score) || 0);
      const maxScore = Number(item.max_score);
      shown = `${numericScore} / ${maxScore}`;
      width = Math.max(0, Math.min(100, Math.round((numericScore / maxScore) * 100)));
    } else {
      shown = scoreText(score);
      width = clampScore(score);
    }

    const fillClass = score === null || score === undefined ? "" : ` ${barFillClass(width)}`;
    const label = escapeHtml(item.name);
    const noteText = item.evidence || item.detail || "";
    const detail = noteText ? `<p class="metric-evidence">${escapeHtml(noteText)}</p>` : "";

    return `<div class="${kind === "metric" ? "metric-row" : "category-row"}">
      <span class="metric-label">${label}</span>
      <span class="bar-track" aria-label="${label}: ${shown}"><span class="bar-fill${fillClass}" style="width:${width}%"></span></span>
      <span class="metric-value">${shown}</span>${detail}
    </div>`;
  }).join("");
}

function formatListItem(item) {
  if (typeof item === "string" || typeof item === "number") {
    return escapeHtml(item);
  }
  if (item && typeof item === "object") {
    const primary = item.message ?? item.improvement ?? item.title ?? item.reason ?? "";
    const prefixParts = [];
    if (item.category) prefixParts.push(escapeHtml(item.category));
    if (item.points !== undefined && item.points !== null && item.points !== "") {
      prefixParts.push(`${escapeHtml(item.points)} pts`);
    }
    const prefix = prefixParts.length ? `<strong>${prefixParts.join(" · ")}:</strong> ` : "";
    if (primary) {
      return `${prefix}${escapeHtml(primary)}`;
    }
    const fallback = Object.values(item)
      .filter((value) => typeof value === "string" || typeof value === "number")
      .join(" — ");
    return prefix + escapeHtml(fallback || "Improvement item");
  }
  return escapeHtml(item);
}

function renderList(items) {
  const values = asArray(items);
  if (!values.length) return "<li>No items detected.</li>";
  return values.map((item) => `<li>${formatListItem(item)}</li>`).join("");
}

function renderRoles(roles) {
  const values = asArray(roles);
  if (!values.length) return '<p class="micro-copy">No role recommendations are available.</p>';
  return values.map((role) => {
    const score = clampScore(role.suitability_score);
    return `<div class="role-item">
      <div class="role-topline"><span>${escapeHtml(role.role)}</span><span class="role-score">${score}% skill coverage</span></div>
      <div class="bar-track"><span class="bar-fill ${barFillClass(score)}" style="width:${score}%"></span></div>
      <p>${escapeHtml(role.reason)}</p>
    </div>`;
  }).join("");
}

function renderIntelligence(data, sourceMeta = {}) {
  latestAnalysis = data.analysis;
  latestReadinessData = data.readiness
    ? { ...data.readiness, categories: asArray(data.readiness.categories).map((item) => ({ ...item })) }
    : null;
  roadmapData = data.roadmap;
  window.careerQuestions = asArray(data.interview_questions);

  const selectedMode = scoringModeSelect?.value || "auto";
  const selectedRole = targetRoleSelect?.value || "";
  const isStudentMode = Boolean(data.ats?.student_mode);
  const isAutoDetected =
    data.ats?.student_mode_source === "auto" ||
    data.ats?.student_mode_auto === true ||
    (!data.ats?.student_mode_source && selectedMode === "auto");

  // Collapsible Active Resume Bar
  if (uploadPanel) uploadPanel.hidden = true;
  if (activeResumeBar) activeResumeBar.hidden = false;
  if (toggleUploadPanelBtn) toggleUploadPanelBtn.setAttribute("aria-expanded", "false");

  const sourceLabel = sourceMeta.fileName
    ? sourceMeta.fileName
    : `Pasted resume · ${(sourceMeta.charLength ?? currentResumeText.length).toLocaleString()} chars`;
  setText("#active-resume-source", sourceLabel);
  setText("#active-resume-role", selectedRole ? `Target: ${selectedRole}` : "No target role");
  setText(
    "#active-resume-mode",
    isStudentMode
      ? (isAutoDetected ? "Student / Fresher · Auto" : "Student / Fresher")
      : "Experienced"
  );

  // Enable downstream controls & show insights
  if (emptyInsights) emptyInsights.hidden = true;
  if (content) content.hidden = false;
  if (exportButton) exportButton.disabled = false;
  const matchBtn = $("#match-button");
  if (matchBtn) matchBtn.disabled = false;
  const interviewBtn = $("#generate-interview");
  if (interviewBtn) interviewBtn.disabled = false;

  // Top 4 KPI Telemetry Strip
  const atsScore = clampScore(data.ats?.score);
  const readinessScore = clampScore(data.readiness?.score);
  const techSkills = asArray(data.career_dna?.technical_skills);
  const softSkills = asArray(data.career_dna?.soft_skills);
  const deductions = asArray(data.ats?.deductions);
  const readinessCategories = asArray(data.readiness?.categories);
  const assessedCount = readinessCategories.filter((c) => c.score !== null && c.score !== undefined).length;
  const topRole = asArray(data.analysis?.job_recommendations)[0];

  setHtml("#kpi-ats-gauge", renderRadialGauge(atsScore, scoreAccent(atsScore), "ATS Score"));
  setText(
    "#kpi-ats-meta",
    deductions.length
      ? `${deductions.length} deduction${deductions.length === 1 ? "" : "s"} to fix`
      : "All checklist checks passed"
  );

  setHtml("#kpi-readiness-gauge", renderRadialGauge(readinessScore, scoreAccent(readinessScore), "Placement Readiness"));
  setText("#kpi-readiness-meta", `${assessedCount} of ${readinessCategories.length || assessedCount} signals assessed`);

  setText("#kpi-skills-count", String(techSkills.length + softSkills.length));
  setText("#kpi-skills-meta", `${techSkills.length} technical · ${softSkills.length} soft`);

  setText("#kpi-role-value", topRole ? topRole.role : "—");
  setText("#kpi-role-meta", topRole ? `${clampScore(topRole.suitability_score)}% skill coverage` : "Add skills for role fit");

  // Summary & Career DNA
  setText("#resume-summary", data.analysis?.resume_summary || "");
  setText("#dna-note", data.career_dna?.interpretation || "");
  setHtml("#dna-radar", renderRadarChart(data.career_dna?.indicators));
  setHtml("#dna-bars", renderBars(data.career_dna?.indicators, "metric"));
  setHtml(
    "#skill-chips",
    [
      ...techSkills.map((skill) => `<span class="skill-chip">${escapeHtml(skill)}</span>`),
      ...softSkills.map((skill) => `<span class="skill-chip soft-chip">${escapeHtml(skill)}</span>`),
    ].join("") || '<span class="micro-copy">No catalogued skills detected in this resume text.</span>'
  );
  setHtml("#strength-list", renderList(data.career_dna?.strengths));

  // ATS Breakdown
  setText("#ats-score", `${atsScore}%`);
  const atsModeBadge = $("#ats-mode-badge");
  if (atsModeBadge) {
    if (isStudentMode) {
      atsModeBadge.textContent = isAutoDetected
        ? "Student / Fresher mode · auto-detected"
        : "Student / Fresher mode";
      atsModeBadge.hidden = false;
    } else {
      atsModeBadge.textContent = "";
      atsModeBadge.hidden = true;
    }
  }
  setText("#ats-disclaimer", data.ats?.disclaimer || "");
  setHtml("#ats-bars", renderBars(data.ats?.categories, "category"));
  setHtml(
    "#ats-deductions",
    deductions
      .map(
        (item) =>
          `<li><strong>${escapeHtml(item.points)} points · ${escapeHtml(item.category)}:</strong> ${escapeHtml(item.reason)}<em>${escapeHtml(item.improvement)}</em></li>`
      )
      .join("") || "<li>No checklist points were deducted.</li>"
  );

  // Placement Readiness
  setText("#readiness-score", `${readinessScore}%`);
  setText("#readiness-formula", data.readiness?.formula || "");
  setHtml("#readiness-bars", renderBars(data.readiness?.categories, "category"));
  setHtml("#readiness-strengths", renderList(data.readiness?.strengths));
  setHtml("#readiness-weaknesses", renderList(data.readiness?.weaknesses));
  setHtml("#readiness-priorities", renderList(data.readiness?.priorities));
  setText("#readiness-disclaimer", data.readiness?.disclaimer || "");

  // Role Recommendations & Skill Gaps
  setHtml("#role-list", renderRoles(data.analysis?.job_recommendations));
  const skillGapBadge = $("#skill-gap-badge");
  if (skillGapBadge) {
    skillGapBadge.textContent = "";
    skillGapBadge.hidden = true;
  }
  setHtml(
    "#skill-gap-list",
    asArray(data.analysis?.missing_skills)
      .map(
        (item) =>
          `<div class="role-item"><div class="role-topline"><span>${escapeHtml(item.skill)}</span><span class="role-score">${escapeHtml(item.priority)}</span></div><p>${escapeHtml(item.reason)}</p></div>`
      )
      .join("") || '<p class="micro-copy">No role-specific skill gaps detected. Choose a target role for a focused comparison.</p>'
  );

  // Condition-Driven Resume Feedback
  const improvements = asArray(data.analysis?.resume_improvements);
  setHtml(
    "#resume-improvements",
    improvements.length
      ? improvements
          .map(
            (item) =>
              `<div class="role-item"><div class="role-topline"><span>${escapeHtml(item.section)}</span></div><p>${escapeHtml(item.issue)}</p><p><b>Try:</b> ${escapeHtml(item.suggestion)}</p></div>`
          )
          .join("")
      : `<div class="pass-state"><p class="positive-note">All automated structure, contact, and formatting checks passed.</p></div>`
  );

  // Toolkit & Match reset
  setHtml("#interview-content", "");
  setHtml("#roadmap-content", renderRoadmap(data.roadmap, "days_30"));
  setHtml(
    "#match-result",
    '<div class="empty-feature"><h3>Find your overlap</h3><p>Paste a job description to see detected skills, related experience, keyword overlap, and synced readiness updates.</p></div>'
  );
}

// ---------------------------------------------------------------------------
// Roadmap 30 / 60 / 90 Tabs
// ---------------------------------------------------------------------------
function renderRoadmap(data, selected) {
  if (!data) return '<p class="tool-empty">Analyze a resume to build a role-focused roadmap.</p>';
  const period = data[selected];
  const milestones = asArray(period?.milestones);
  return `<div class="roadmap-tabs" role="tablist" aria-label="Roadmap duration">
    <button class="roadmap-tab ${selected === "days_30" ? "active" : ""}" type="button" data-period="days_30" role="tab" aria-selected="${selected === "days_30"}">30 days</button>
    <button class="roadmap-tab ${selected === "days_60" ? "active" : ""}" type="button" data-period="days_60" role="tab" aria-selected="${selected === "days_60"}">60 days</button>
    <button class="roadmap-tab ${selected === "days_90" ? "active" : ""}" type="button" data-period="days_90" role="tab" aria-selected="${selected === "days_90"}">90 days</button>
  </div>
  <p class="roadmap-focus">${escapeHtml(period?.focus || "")} · ${escapeHtml(data.target_role)}</p>
  ${
    milestones.length
      ? milestones
          .map(
            (item) =>
              `<div class="milestone"><span class="milestone-week">WEEK ${escapeHtml(item.week)}</span><p><strong>${escapeHtml(item.focus)}</strong> — ${escapeHtml(item.task)}</p></div>`
          )
          .join("")
      : '<p class="micro-copy">No milestones are available for this period.</p>'
  }
  <div class="roadmap-extra"><strong>Suggested learning topics</strong>${
    asArray(data.learning_topics)
      .map((item) => `<p><b>${escapeHtml(item.topic)}:</b> ${asArray(item.resources).map(escapeHtml).join(" · ")}</p>`)
      .join("") || "<p>Choose a target role to prioritize learning topics.</p>"
  }</div>
  <div class="roadmap-extra"><strong>Portfolio project prompts</strong>${asArray(data.portfolio_projects).map((item) => `<p>${escapeHtml(item)}</p>`).join("")}</div>
  <p class="micro-copy">${escapeHtml(data.disclaimer)}</p>`;
}

$("#roadmap-content")?.addEventListener("click", (event) => {
  const button = event.target.closest("[data-period]");
  if (button && roadmapData) {
    setHtml("#roadmap-content", renderRoadmap(roadmapData, button.dataset.period));
  }
});

// ---------------------------------------------------------------------------
// 2. Sample Resume Loaders, Active Resume Bar Toggle, Upload & Drag-Drop
// ---------------------------------------------------------------------------
function loadSampleResume(text, label) {
  if (!resumeText) return;
  resumeText.value = text;
  if (fileInput) fileInput.value = "";
  if (fileName) fileName.textContent = "";
  if (scoringModeSelect) scoringModeSelect.value = "auto";
  if (uploadPanel) uploadPanel.hidden = false;
  if (toggleUploadPanelBtn) toggleUploadPanelBtn.setAttribute("aria-expanded", "true");
  updateCharCount();
  notify(label, "success");
}

$("#load-sample-student")?.addEventListener("click", () => {
  loadSampleResume(SAMPLE_STUDENT_RESUME, "Loaded 3rd-semester CS student sample resume.");
});

$("#load-sample-experienced")?.addEventListener("click", () => {
  loadSampleResume(SAMPLE_EXPERIENCED_RESUME, "Loaded experienced backend engineer sample resume.");
});

toggleUploadPanelBtn?.addEventListener("click", () => {
  if (!uploadPanel) return;
  uploadPanel.hidden = !uploadPanel.hidden;
  toggleUploadPanelBtn.setAttribute("aria-expanded", String(!uploadPanel.hidden));
});

updateCharCount();

resumeText?.addEventListener("input", () => {
  if (fileInput?.files?.length) {
    fileInput.value = "";
    if (fileName) fileName.textContent = "";
  }
  updateCharCount();
});

fileInput?.addEventListener("change", () => {
  if (fileName) fileName.textContent = fileInput.files[0]?.name || "";
});

if (dropzone && fileInput) {
  ["dragover", "dragenter"].forEach((eventName) => {
    dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.add("active");
    });
  });

  ["dragleave", "drop"].forEach((eventName) => {
    dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.remove("active");
    });
  });

  dropzone.addEventListener("drop", (event) => {
    const file = event.dataTransfer?.files?.[0];
    if (!file) return;
    if (!/\.(pdf|docx)$/i.test(file.name)) {
      notify("Choose a PDF or DOCX resume.");
      return;
    }
    const transfer = new DataTransfer();
    transfer.items.add(file);
    fileInput.files = transfer.files;
    if (fileName) fileName.textContent = file.name;
  });
}

// ---------------------------------------------------------------------------
// Resume Analysis Form Submission
// ---------------------------------------------------------------------------
form?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = resumeText ? resumeText.value.trim() : "";
  const file = fileInput?.files?.[0];
  if (!file && text.length < 50) {
    notify("Upload a PDF/DOCX or paste at least 50 characters of resume text.");
    return;
  }

  const role = targetRoleSelect?.value || "";
  const mode = scoringModeSelect?.value || "auto";
  const studentMode = mode === "auto" ? null : mode === "student";
  const submitBtn = $("#analyze-submit") || form.querySelector('button[type="submit"]');

  setLoading(submitBtn, true, "Analyzing resume");
  if (emptyInsights) {
    emptyInsights.hidden = false;
    emptyInsights.innerHTML = '<h3>Reading your resume evidence</h3><p class="micro-copy">Extracting skills, ATS structure, and placement readiness signals...</p><div class="skeleton" style="width:min(360px,75vw)"></div><div class="skeleton" style="width:min(260px,60vw)"></div>';
  }
  if (content) content.hidden = true;

  try {
    let response;
    if (file) {
      const body = new FormData();
      body.append("file", file);
      if (role) body.append("target_role", role);
      if (mode !== "auto") body.append("student_mode", String(studentMode));
      response = await requestJson("/api/intelligence/file", { method: "POST", body });
      currentResumeText = "";
      renderIntelligence(response, { fileName: file.name });
    } else {
      currentResumeText = text;
      response = await requestJson("/api/intelligence", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resume_text: text,
          target_role: role || null,
          student_mode: studentMode,
        }),
      });
      renderIntelligence(response, { charLength: text.length });
    }
    notify("Resume analysis is ready.", "success");
  } catch (error) {
    if (emptyInsights) {
      emptyInsights.innerHTML = '<h3>Your insights will take shape here</h3><p>Analyze a resume to see evidence-based career insights.</p>';
      emptyInsights.hidden = false;
    }
    if (content) content.hidden = true;
    notify(error.message);
  } finally {
    setLoading(submitBtn, false, "Analyze resume");
  }
});

// ---------------------------------------------------------------------------
// Dynamic Job Description Matching + Insights Sync
// ---------------------------------------------------------------------------
$("#match-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!latestAnalysis) {
    notify("Analyze your resume before comparing it with a job description.");
    return;
  }
  const description = $("#job-description")?.value.trim() || "";
  if (description.length < 50) {
    notify("Paste at least 50 characters from the job description.");
    return;
  }

  const button = $("#match-button");
  setLoading(button, true, "Comparing text");
  try {
    let result;
    const file = fileInput?.files?.[0];
    if (file) {
      const body = new FormData();
      body.append("file", file);
      body.append("job_description", description);
      result = await requestJson("/api/job-match/file", { method: "POST", body });
    } else {
      result = await requestJson("/api/job-match", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resume_text: currentResumeText,
          job_description: description,
        }),
      });
    }
    renderMatch(result);
    notify("Job match synced with Career Insights.", "success");
  } catch (error) {
    notify(error.message);
  } finally {
    setLoading(button, false, "Compare with this role");
  }
});

function renderMatch(data) {
  const matchScore = clampScore(data.score);
  const kwScore = clampScore(data.keyword_compatibility?.score);

  setHtml(
    "#match-result",
    `<div class="match-scoreline">
      <div class="match-gauge">${renderRadialGauge(matchScore, scoreAccent(matchScore), "Job Match")}</div>
      <div>
        <h3>Text compatibility</h3>
        <p>${escapeHtml(data.mode)} · not a hiring prediction</p>
      </div>
      <button type="button" class="secondary-button" data-goto-view="insights">View synced Insights</button>
    </div>
    <div class="bar-track"><span class="bar-fill ${barFillClass(matchScore)}" style="width:${matchScore}%"></span></div>
    <div class="result-section"><strong>Matching skills</strong><div class="chip-list">${
      asArray(data.matched_skills)
        .map((skill) => `<span class="skill-chip soft-chip">${escapeHtml(skill)}</span>`)
        .join("") || '<span class="micro-copy">No catalogued skill overlap detected.</span>'
    }</div></div>
    <div class="result-section"><strong>Missing listed skills</strong><div class="chip-list">${
      asArray(data.missing_skills)
        .map((skill) => `<span class="skill-chip">${escapeHtml(skill)}</span>`)
        .join("") || '<span class="micro-copy">No missing catalogued skills detected.</span>'
    }</div></div>
    <div class="result-section"><strong>Relevant resume evidence</strong><p>${
      asArray(data.relevant_experience?.evidence).map(escapeHtml).join(" · ") ||
      "No directly relevant experience lines detected."
    }</p></div>
    <div class="result-section"><strong>Keyword compatibility · ${kwScore}%</strong><p>${
      asArray(data.keyword_compatibility?.matched_terms).map(escapeHtml).join(", ") ||
      "No shared terms detected."
    }</p></div>
    <div class="result-section"><strong>Role-specific recommendations</strong>${asArray(data.role_recommendations)
      .map(
        (item) =>
          `<p><b>${escapeHtml(item.role)}:</b> ${escapeHtml(item.recommendation)}${
            asArray(item.missing_skills).length
              ? ` Missing evidence for: ${escapeHtml(item.missing_skills.join(", "))}.`
              : ""
          }</p>`
      )
      .join("")}</div>
    <div class="result-section"><strong>Suggestions</strong><ul>${renderList(data.suggestions)}</ul></div>
    <div class="result-section"><strong>How this score is calculated</strong><p>${escapeHtml(data.calculation)}</p></div>`
  );

  // Sync Placement Readiness (Target-role compatibility + overall mean + KPI gauge)
  if (latestReadinessData) {
    const compatScore = clampScore(data.target_role_compatibility ?? data.score);
    const categories = asArray(latestReadinessData.categories);
    const targetCategory = categories.find((item) => /target-role/i.test(String(item.name || "")));
    if (targetCategory) {
      targetCategory.score = compatScore;
      targetCategory.status = "custom job description";
      targetCategory.detail = "Synced with custom job description";
    } else {
      categories.push({
        name: "Target-role compatibility",
        score: compatScore,
        status: "custom job description",
        detail: "Synced with custom job description",
      });
    }

    const assessed = categories
      .map((item) => item.score)
      .filter((value) => value !== null && value !== undefined && !Number.isNaN(Number(value)))
      .map((value) => clampScore(value));

    if (assessed.length) {
      const mean = Math.round(assessed.reduce((sum, value) => sum + value, 0) / assessed.length);
      latestReadinessData.score = mean;
      setText("#readiness-score", `${mean}%`);
      setHtml("#kpi-readiness-gauge", renderRadialGauge(mean, scoreAccent(mean), "Placement Readiness"));
      setText("#kpi-readiness-meta", "Synced with custom JD");
    }
    setHtml("#readiness-bars", renderBars(categories, "category"));
  }

  // Sync Skill Gaps card
  const jdGaps = asArray(data.skill_gaps).length
    ? asArray(data.skill_gaps)
    : asArray(data.missing_skills).map((skill) =>
        typeof skill === "string"
          ? {
              skill,
              priority: "Job description",
              reason: "Listed in the pasted job description but not detected in your resume.",
            }
          : skill
      );

  const skillGapBadge = $("#skill-gap-badge");
  if (skillGapBadge) {
    skillGapBadge.textContent = "Synced with pasted Job Description";
    skillGapBadge.hidden = false;
  }
  setHtml(
    "#skill-gap-list",
    jdGaps
      .map(
        (item) =>
          `<div class="role-item"><div class="role-topline"><span>${escapeHtml(item.skill ?? item)}</span><span class="role-score">${escapeHtml(item.priority || "Job description")}</span></div><p>${escapeHtml(item.reason || "Listed in the pasted job description.")}</p></div>`
      )
      .join("") ||
      '<div class="pass-state"><p class="positive-note">All catalogued skills from the pasted job description were detected in your resume.</p></div>'
  );
}

// ---------------------------------------------------------------------------
// Interview Practice (with 1-Click Copy)
// ---------------------------------------------------------------------------
$("#generate-interview")?.addEventListener("click", () => {
  if (!latestAnalysis) {
    notify("Analyze a resume first to generate tailored questions.");
    return;
  }
  const questions = asArray(window.careerQuestions);
  if (!questions.length) {
    notify("Interview questions are unavailable. Analyze your resume again.");
    return;
  }
  setHtml(
    "#interview-content",
    questions
      .map(
        (item) => `<article class="question-card">
          <div class="card-row-head">
            <span class="question-type">${escapeHtml(item.type)}</span>
            <button type="button" class="copy-btn" data-copy="${escapeHtml(item.question)}" aria-label="Copy interview question">${COPY_SVG}<span>Copy</span></button>
          </div>
          <strong>${escapeHtml(item.question)}</strong>
          <p><b>Suggested structure:</b> ${escapeHtml(item.answer_structure)}</p>
          <p>${escapeHtml(item.why)}</p>
        </article>`
      )
      .join("")
  );
});

// ---------------------------------------------------------------------------
// Bullet Rewriter (with 1-Click Copy)
// ---------------------------------------------------------------------------
$("#rewrite-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const bullet = $("#bullet-input")?.value.trim() || "";
  if (bullet.length < 10) {
    notify("Enter an existing resume bullet with at least 10 characters.");
    return;
  }
  const button = event.currentTarget.querySelector('button[type="submit"]');
  setLoading(button, true, "Refining wording");
  try {
    const result = await requestJson("/api/rewrite-bullet", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ bullet }),
    });
    setHtml(
      "#rewrite-result",
      `${asArray(result.versions)
        .map(
          (item) => `<div class="rewrite-version">
            <div class="card-row-head">
              <span>${escapeHtml(item.style)}</span>
              <button type="button" class="copy-btn" data-copy="${escapeHtml(item.text)}" aria-label="Copy rewritten bullet">${COPY_SVG}<span>Copy</span></button>
            </div>
            <p>${escapeHtml(item.text)}</p>
          </div>`
        )
        .join("")}<p class="rewrite-note">${escapeHtml(result.metric_prompt)} ${escapeHtml(result.note)}</p>`
    );
  } catch (error) {
    notify(error.message);
  } finally {
    setLoading(button, false, "Show grounded rewrite");
  }
});

// ---------------------------------------------------------------------------
// Resume Version Comparison
// ---------------------------------------------------------------------------
const firstFile = $("#first-version");
const secondFile = $("#second-version");

firstFile?.addEventListener("change", () => {
  setText("#first-name", firstFile.files[0]?.name || "Choose file");
});

secondFile?.addEventListener("change", () => {
  setText("#second-name", secondFile.files[0]?.name || "Choose file");
});

$("#compare-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!firstFile?.files?.[0] || !secondFile?.files?.[0]) {
    notify("Select both resume versions to compare.");
    return;
  }
  const button = $("#compare-button");
  setLoading(button, true, "Comparing versions");
  try {
    const body = new FormData();
    body.append("first_file", firstFile.files[0]);
    body.append("second_file", secondFile.files[0]);
    const result = await requestJson("/api/compare", { method: "POST", body });
    renderComparison(result);
    notify("Resume versions compared.", "success");
  } catch (error) {
    notify(error.message);
  } finally {
    setLoading(button, false, "Compare versions");
  }
});

function renderDiffPills(items, removed = false) {
  const values = asArray(items);
  return values.length
    ? `<div class="diff-pills">${values.map((item) => `<span class="diff-pill ${removed ? "removed" : ""}">${escapeHtml(item)}</span>`).join("")}</div>`
    : "<p>No detected changes.</p>";
}

function renderContentChanges(items) {
  const values = asArray(items);
  return values.length
    ? `<ul class="content-diff">${values.map((line) => `<li>${escapeHtml(line)}</li>`).join("")}</ul>`
    : "<p>No line-level text changes detected.</p>";
}

function renderComparison(data) {
  const result = $("#compare-result");
  if (!result) return;
  result.hidden = false;
  const change = Number(data.ats_change);
  const changeLabel = change > 0 ? `+${change}` : String(change);
  result.innerHTML = `<div class="compare-summary"><h3>Version comparison</h3><span class="change-score">${escapeHtml(changeLabel)} ATS checklist points</span></div>
    <div class="compare-columns">
      <div class="compare-column"><strong>Earlier · ${clampScore(data.first?.ats_score)}%</strong><p>${Number(data.first?.characters || 0).toLocaleString()} characters · ${asArray(data.first?.sections).length} sections</p><p>Detected skills: ${asArray(data.first?.skills).map(escapeHtml).join(", ") || "None"}</p></div>
      <div class="compare-column"><strong>Updated · ${clampScore(data.second?.ats_score)}%</strong><p>${Number(data.second?.characters || 0).toLocaleString()} characters · ${asArray(data.second?.sections).length} sections</p><p>Detected skills: ${asArray(data.second?.skills).map(escapeHtml).join(", ") || "None"}</p></div>
    </div>
    <div class="compare-columns">
      <div class="compare-column"><strong>Added skills and sections</strong>${renderDiffPills([...asArray(data.added_skills), ...asArray(data.added_sections).map((item) => `${item} section`)])}</div>
      <div class="compare-column"><strong>Removed skills and sections</strong>${renderDiffPills([...asArray(data.removed_skills), ...asArray(data.removed_sections).map((item) => `${item} section`)], true)}</div>
    </div>
    <div class="compare-columns">
      <div class="compare-column"><strong>Added content</strong>${renderContentChanges(data.added_content)}</div>
      <div class="compare-column"><strong>Removed content</strong>${renderContentChanges(data.removed_content)}</div>
    </div>
    <p class="micro-copy">${escapeHtml(data.summary)}</p>`;
}

// ---------------------------------------------------------------------------
// PDF Report Export
// ---------------------------------------------------------------------------
exportButton?.addEventListener("click", async () => {
  if (!latestAnalysis) {
    notify("Analyze a resume before exporting a report.");
    return;
  }
  const originalHtml = exportButton.innerHTML;
  exportButton.disabled = true;
  exportButton.textContent = "Preparing PDF…";
  try {
    const response = await fetch("/api/report", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(latestAnalysis),
    });
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "The report could not be generated.");
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "elevix-report.pdf";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    notify("PDF report downloaded.", "success");
  } catch (error) {
    notify(error.message);
  } finally {
    exportButton.disabled = false;
    exportButton.innerHTML = originalHtml;
  }
});

// ---------------------------------------------------------------------------
// Theme Toggle (Light Cream Glass default + Black Glass Dark) & Mobile Sidebar
// ---------------------------------------------------------------------------
function setTheme(theme) {
  const normalized = theme === "dark" ? "dark" : "light";
  document.body.dataset.theme = normalized;
  const light = normalized === "light";
  if (themeButton) {
    themeButton.setAttribute("aria-label", `Switch to ${light ? "dark" : "light"} mode`);
  }
  setText("#theme-label", `${light ? "Dark" : "Light"} mode`);
  setHtml("#theme-icon", light ? MOON_SVG : SUN_SVG);
  try {
    localStorage.setItem("elevix-theme", normalized);
  } catch {
    // Ignore storage quota / privacy mode errors
  }
}

setTheme(localStorage.getItem("elevix-theme") || "light");

themeButton?.addEventListener("click", () => {
  setTheme(document.body.dataset.theme === "dark" ? "light" : "dark");
});

$("#settings-theme")?.addEventListener("click", () => {
  setTheme(document.body.dataset.theme === "dark" ? "light" : "dark");
});

menuToggle?.addEventListener("click", () => {
  if (!sidebar) return;
  const opening = !sidebar.classList.contains("open");
  sidebar.classList.toggle("open", opening);
  if (scrim) scrim.hidden = !opening;
  menuToggle.setAttribute("aria-expanded", String(opening));
});

scrim?.addEventListener("click", closeSidebar);

// Initialize default view
switchView("insights");

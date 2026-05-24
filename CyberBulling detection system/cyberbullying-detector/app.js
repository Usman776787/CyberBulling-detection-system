/* ══════════════════════════════════════════════════
   CyberShield AI — Frontend Logic v1.0
   Cyberbullying Detection System
   ══════════════════════════════════════════════════ */

// ── CONFIG ──────────────────────────────────────────
const API_BASE  = "http://localhost:5000";
const API_KEY   = "cs_demo_key_change_me";
const USE_MOCK  = false;   // Set to false when backend is running

// ── STATE ────────────────────────────────────────────
let selectedClassifier = "Logistic Regression";
let selectedPlatform   = "General";
let chartsInitialized  = false;
let chartInstances     = {};

// ── HEADERS ─────────────────────────────────────────
function getHeaders() {
  return {
    "Content-Type": "application/json",
    "Authorization": `Bearer ${API_KEY}`
  };
}

// ── INIT ────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  checkHealth();
  loadDetections();
  loadStats();
  loadClassifiers();
  initCharCount();
  initNav();
  initClassifierTabs();
  initPlatformTabs();
});

// ── NAV ─────────────────────────────────────────────
function initNav() {
  const nav  = document.getElementById("nav");
  const ham  = document.getElementById("hamburger");
  const menu = document.getElementById("mobileMenu");
  window.addEventListener("scroll", () => {
    nav.classList.toggle("scrolled", window.scrollY > 20);
  });
  ham.addEventListener("click", () => menu.classList.toggle("open"));
  menu.querySelectorAll("a").forEach(a => {
    a.addEventListener("click", () => menu.classList.remove("open"));
  });
}

// ── CHAR COUNT ───────────────────────────────────────
function initCharCount() {
  const ta  = document.getElementById("msgArea");
  const cnt = document.getElementById("charCount");
  ta.addEventListener("input", () => {
    const n = ta.value.length;
    cnt.textContent = `${n} / 2000 characters`;
    cnt.className = "char-count" + (n > 1800 ? " over" : n > 1400 ? " warn" : "");
  });
}

// ── CLASSIFIER TABS ──────────────────────────────────
function initClassifierTabs() {
  document.querySelectorAll(".clf-tab").forEach(tab => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".clf-tab").forEach(t => t.classList.remove("active"));
      tab.classList.add("active");
      selectedClassifier = tab.dataset.clf;
    });
  });
}

// ── PLATFORM TABS ────────────────────────────────────
function initPlatformTabs() {
  document.querySelectorAll(".platform-tab").forEach(tab => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".platform-tab").forEach(t => t.classList.remove("active"));
      tab.classList.add("active");
      selectedPlatform = tab.dataset.platform;
    });
  });
}

// ── LOAD SAMPLE ─────────────────────────────────────
function loadSample(text) {
  const ta  = document.getElementById("msgArea");
  const cnt = document.getElementById("charCount");
  ta.value = text;
  cnt.textContent = `${text.length} / 2000 characters`;
  ta.focus();
}

// ── HEALTH CHECK ─────────────────────────────────────
async function checkHealth() {
  const dot  = document.getElementById("apiDot");
  const text = document.getElementById("apiStatusText");
  const mode = document.getElementById("modeTag");
  if (USE_MOCK) {
    dot.className = "api-dot"; // amber
    text.textContent = "Mock Mode";
    mode.textContent = "⚡ mock mode";
    return;
  }
  try {
    const res  = await fetch(`${API_BASE}/api/health`);
    const data = await res.json();
    dot.className = "api-dot ok";
    text.textContent = data.mode === "real" ? "Live ML Active" : "Mock Fallback";
    mode.textContent = data.mode === "real" ? "🤖 real ML" : "⚡ mock mode";
    document.getElementById("reportBtn").disabled = false;
  } catch {
    dot.className = "api-dot err";
    text.textContent = "Backend Offline";
  }
}

// ── MOCK PREDICT ─────────────────────────────────────
const BULLY_KEYWORDS = [
  "stupid","idiot","loser","ugly","fat","hate you","kill yourself",
  "nobody likes you","worthless","die","freak","pathetic","dumb",
  "disgusting","trash","go away","shut up","moron","you suck","get lost",
  "gross","eww","cringe","lame"
];
const THREAT_KEYWORDS = [
  "kill","hurt","attack","beat","destroy","find you","hunt","stab",
  "shoot","bomb","murder","harm","threaten","watch out","gonna get you","make you pay"
];
const HATE_KEYWORDS = [
  "hate all","your kind","go back to","not welcome","belong here",
  "inferior","subhuman"
];

function getSeverity(score) {
  if (score >= 0.80) return "CRITICAL";
  if (score >= 0.60) return "HIGH";
  if (score >= 0.40) return "MEDIUM";
  return "LOW";
}

function mockPredict(text, clf) {
  const t0    = performance.now();
  const lower = text.toLowerCase();
  let score   = 0;
  const flags = [];

  const bullyHits  = BULLY_KEYWORDS.filter(w => lower.includes(w));
  const threatHits = THREAT_KEYWORDS.filter(w => lower.includes(w));
  const hateHits   = HATE_KEYWORDS.filter(w => lower.includes(w));

  if (bullyHits.length)  { score += Math.min(0.25 * bullyHits.length, 0.50);  flags.push(`Bullying language (${bullyHits.length} keyword${bullyHits.length>1?'s':''})`); }
  if (threatHits.length) { score += Math.min(0.30 * threatHits.length, 0.60); flags.push("Threatening language detected"); }
  if (hateHits.length)   { score += 0.40; flags.push("Hate speech indicators found"); }

  const caps = [...text].filter(c => c >= 'A' && c <= 'Z').length / Math.max(text.length, 1);
  if (caps > 0.30) { score += 0.15; flags.push("Aggressive capitalisation"); }

  const excl = (text.match(/!/g) || []).length;
  if (excl > 3) { score += 0.10; flags.push(`Excessive punctuation (${excl} !)`); }

  const variances = { "Logistic Regression": 0, "Naive Bayes": -0.03, "Random Forest": -0.02 };
  score = Math.min(Math.max(score + (variances[clf] || 0), 0), 1);

  const isBully = score > 0.20;
  const conf    = isBully
    ? Math.min(0.45 + score * 0.55, 0.99)
    : Math.min(0.80 + (0.20 - score) * 0.80, 0.99);

  return {
    label:      isBully ? "CYBERBULLYING" : "SAFE",
    confidence: Math.round(conf * 10000) / 10000,
    flags:      isBully ? flags.slice(0, 4) : ["No threatening language found", "Tone appears respectful", "No hate speech indicators"],
    latency_ms: Math.round(performance.now() - t0),
    classifier: clf,
    severity:   isBully ? getSeverity(score) : "NONE",
    saved_id:   null
  };
}

// ── ANALYZE MESSAGE ───────────────────────────────────
async function analyzeMessage() {
  const ta  = document.getElementById("msgArea");
  const msg = ta.value.trim();
  if (!msg || msg.length < 3) { showToast("Please enter a message to analyze.", "error"); return; }

  setLoading(true);
  document.getElementById("alertBanner").style.display = "none";

  let result;
  if (USE_MOCK) {
    await delay(300 + Math.random() * 200);
    result = mockPredict(msg, selectedClassifier);
    // Save to mock local store
    saveMockDetection(msg, result, selectedPlatform);
  } else {
    try {
      const res = await fetch(`${API_BASE}/api/detect`, {
        method: "POST",
        headers: getHeaders(),
        body: JSON.stringify({ message: msg, classifier: selectedClassifier, platform: selectedPlatform })
      });
      if (!res.ok) { const e = await res.json(); throw new Error(e.detail || "API error"); }
      result = await res.json();
    } catch (err) {
      showToast("Backend error — falling back to mock mode.", "warning");
      await delay(200);
      result = mockPredict(msg, selectedClassifier);
    }
  }

  displayResult(result);
  loadStats();
  loadDetections();
  setLoading(false);
}

// ── DISPLAY RESULT ────────────────────────────────────
function displayResult(r) {
  const isBully = r.label === "CYBERBULLYING";

  document.getElementById("resultEmpty").style.display   = "none";
  document.getElementById("resultContent").style.display = "block";

  // Verdict badge
  const vb = document.getElementById("verdictBadge");
  vb.textContent = isBully ? "⚠ CYBERBULLYING" : "✓ SAFE";
  vb.className   = `verdict-badge ${isBully ? "bully" : "safe"}`;

  // Severity badge
  const sb = document.getElementById("severityBadge");
  sb.textContent = `Severity: ${r.severity}`;
  sb.className   = `severity-badge severity-${r.severity}`;

  // Confidence
  const pct = Math.round(r.confidence * 100);
  document.getElementById("confValue").textContent = `${pct}%`;
  const fill = document.getElementById("confFill");
  fill.className = `conf-fill ${isBully ? "bully" : "safe"}`;
  setTimeout(() => { fill.style.width = `${pct}%`; }, 50);

  // Flags
  const fl = document.getElementById("flagsList");
  fl.innerHTML = r.flags.map(f =>
    `<div class="flag-item">
       <span class="flag-dot ${isBully ? "bully" : "safe"}"></span>
       <span>${f}</span>
     </div>`
  ).join("");

  // Meta
  document.getElementById("metaModel").textContent   = r.classifier;
  document.getElementById("metaLatency").textContent = `${r.latency_ms}ms`;
  document.getElementById("metaId").textContent      = r.saved_id ? `#${r.saved_id}` : "mock";

  // DB saved indicator
  if (r.saved_id) {
    const ds = document.getElementById("dbSaved");
    document.getElementById("dbSavedText").textContent = `Saved to MySQL (ID #${r.saved_id})`;
    ds.classList.add("show");
    setTimeout(() => ds.classList.remove("show"), 4000);
  }

  // Alert banner for critical
  if (r.severity === "CRITICAL") {
    document.getElementById("alertBanner").style.display = "flex";
  }

  // Enable report button
  document.getElementById("reportBtn").disabled = false;

  showToast(
    isBully ? `⚠ Cyberbullying detected — ${r.severity} severity` : "✓ Message appears safe",
    isBully ? "error" : "success"
  );
}

// ── MOCK LOCAL STORE ──────────────────────────────────
const mockStore = [];
let mockId = 1;

function saveMockDetection(msg, result, platform) {
  mockStore.unshift({
    id: mockId++,
    message_text: msg,
    label: result.label,
    confidence: result.confidence,
    flags: JSON.stringify(result.flags),
    classifier: result.classifier,
    latency_ms: result.latency_ms,
    platform: platform,
    severity: result.severity,
    created_at: new Date().toISOString()
  });
  result.saved_id = mockStore[0].id;
}

// ── LOAD STATS ────────────────────────────────────────
async function loadStats() {
  let total = 0, bullying = 0, safe = 0;

  if (USE_MOCK) {
    total    = mockStore.length;
    bullying = mockStore.filter(d => d.label === "CYBERBULLYING").length;
    safe     = mockStore.filter(d => d.label === "SAFE").length;
  } else {
    try {
      const res  = await fetch(`${API_BASE}/api/stats`);
      const data = await res.json();
      total    = data.total;
      bullying = data.bullying;
      safe     = data.safe;
    } catch { return; }
  }

  document.getElementById("statTotal").textContent  = total;
  document.getElementById("statBully").textContent  = bullying;
  document.getElementById("statSafe").textContent   = safe;
  document.getElementById("statRate").textContent   = total ? `${Math.round(bullying/total*100)}%` : "0%";
  document.getElementById("miniTotal").textContent  = total;
  document.getElementById("miniBully").textContent  = bullying;
  document.getElementById("miniSafe").textContent   = safe;
}

// ── LOAD DETECTIONS ───────────────────────────────────
async function loadDetections() {
  const tbody = document.getElementById("detectionsBody");
  let dets = [];

  if (USE_MOCK) {
    dets = mockStore.slice(0, 100);
  } else {
    try {
      const res = await fetch(`${API_BASE}/api/detections?limit=100`);
      dets = await res.json();
    } catch {
      tbody.innerHTML = '<tr><td colspan="9" class="db-empty">⚠ Could not connect to backend.</td></tr>';
      return;
    }
  }

  if (!dets.length) {
    tbody.innerHTML = '<tr><td colspan="9" class="db-empty">No detections yet — analyze a message above!</td></tr>';
    return;
  }

  document.getElementById("reportBtn").disabled = false;

  tbody.innerHTML = dets.map((d, i) => {
    const isBully = d.label === "CYBERBULLYING";
    const preview = d.message_text.length > 50 ? d.message_text.slice(0, 50) + "…" : d.message_text;
    const date    = d.created_at ? d.created_at.slice(0, 16).replace("T", " ") : "—";
    const sev     = d.severity || "NONE";
    return `<tr>
      <td style="color:var(--text-muted);font-family:var(--font-mono)">${i+1}</td>
      <td><span class="db-lbl ${isBully ? 'bully' : 'safe'}">${d.label}</span></td>
      <td><span class="severity-badge severity-${sev}" style="font-size:10px">${sev}</span></td>
      <td style="font-family:var(--font-mono)">${Math.round(d.confidence*100)}%</td>
      <td style="color:var(--text-muted);font-size:12px">${d.classifier}</td>
      <td style="color:var(--text-muted);font-size:12px">${d.platform || "General"}</td>
      <td><div class="review-preview" title="${escHtml(d.message_text)}">${escHtml(preview)}</div></td>
      <td style="color:var(--text-muted);font-size:12px;white-space:nowrap">${date}</td>
      <td><button class="btn-delete" onclick="deleteDetection(${d.id})" title="Delete">✕</button></td>
    </tr>`;
  }).join("");
}

function escHtml(s) {
  return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
}

// ── DELETE ────────────────────────────────────────────
async function deleteDetection(id) {
  if (USE_MOCK) {
    const idx = mockStore.findIndex(d => d.id === id);
    if (idx !== -1) mockStore.splice(idx, 1);
    loadDetections(); loadStats();
    showToast("Detection deleted.", "success");
    return;
  }
  try {
    await fetch(`${API_BASE}/api/detections/${id}`, { method: "DELETE", headers: getHeaders() });
    loadDetections(); loadStats();
    showToast("Detection deleted.", "success");
  } catch { showToast("Failed to delete.", "error"); }
}

async function clearAll() {
  if (!confirm("Clear ALL detections from the database?")) return;
  if (USE_MOCK) {
    mockStore.length = 0;
    loadDetections(); loadStats();
    showToast("All detections cleared.", "success");
    return;
  }
  try {
    await fetch(`${API_BASE}/api/detections`, { method: "DELETE", headers: getHeaders() });
    loadDetections(); loadStats();
    showToast("All detections cleared.", "success");
  } catch { showToast("Failed to clear.", "error"); }
}

// ── BULK ANALYSIS ─────────────────────────────────────
async function bulkAnalyze() {
  const ta    = document.getElementById("bulkArea");
  const lines = ta.value.split("\n").map(l => l.trim()).filter(l => l.length > 2);
  if (!lines.length) { showToast("Enter at least one message.", "error"); return; }

  const btn  = document.getElementById("bulkBtnText");
  const spin = document.getElementById("bulkSpinner");
  btn.style.display  = "none";
  spin.style.display = "block";

  const results = document.getElementById("bulkResults");
  results.innerHTML = "";

  for (const line of lines) {
    await delay(80);
    const r       = mockPredict(line, selectedClassifier);
    const isBully = r.label === "CYBERBULLYING";
    if (USE_MOCK) saveMockDetection(line, r, selectedPlatform);
    const div = document.createElement("div");
    div.className = "bulk-item";
    div.innerHTML = `
      <span class="db-lbl ${isBully ? 'bully' : 'safe'}" style="flex-shrink:0">${r.label}</span>
      <span class="severity-badge severity-${r.severity}" style="font-size:10px;flex-shrink:0">${r.severity}</span>
      <span style="font-family:var(--font-mono);font-size:12px;flex-shrink:0">${Math.round(r.confidence*100)}%</span>
      <span class="bulk-item-text" title="${escHtml(line)}">${escHtml(line)}</span>`;
    results.appendChild(div);
  }

  loadStats(); loadDetections();
  btn.style.display  = "inline";
  spin.style.display = "none";
  showToast(`Analyzed ${lines.length} messages.`, "success");
}

function clearBulk() {
  document.getElementById("bulkArea").value = "";
  document.getElementById("bulkResults").innerHTML = "";
}

// ── LOAD CLASSIFIERS ──────────────────────────────────
async function loadClassifiers() {
  let clfs;
  const defaults = [
    { name: "Logistic Regression", accuracy: 94.1, precision: 93.2, recall: 95.0, f1_score: 94.1, loaded: false },
    { name: "Naive Bayes",         accuracy: 90.5, precision: 89.1, recall: 92.2, f1_score: 90.6, loaded: false },
    { name: "Random Forest",       accuracy: 92.8, precision: 91.5, recall: 94.1, f1_score: 92.8, loaded: false },
  ];
  if (USE_MOCK) {
    clfs = defaults;
  } else {
    try {
      const res = await fetch(`${API_BASE}/api/classifiers`);
      clfs = await res.json();
    } catch { clfs = defaults; }
  }

  const colors = {
    "Logistic Regression": "var(--grad-a)",
    "Naive Bayes":         "var(--grad-b)",
    "Random Forest":       "var(--grad-c)"
  };

  document.getElementById("clfGrid").innerHTML = clfs.map(c => `
    <div class="clf-card">
      <div class="clf-card-name">
        ${c.name}
        ${c.loaded ? '<span class="loaded-badge">LOADED</span>' : ''}
      </div>
      ${["accuracy","precision","recall","f1_score"].map(m => `
        <div class="clf-metric">
          <span class="clf-metric-label">${m.replace("_"," ").replace(/\b\w/g,l=>l.toUpperCase())}</span>
          <span class="clf-metric-val" style="color:${colors[c.name]||'var(--grad-a)'}">${c[m]}%</span>
        </div>
        <div class="clf-bar"><div class="clf-bar-fill" data-val="${c[m]}"
          style="background:${colors[c.name]||'var(--grad-a)'}"></div></div>
      `).join("")}
    </div>
  `).join("");

  // Animate bars
  setTimeout(() => {
    document.querySelectorAll(".clf-bar-fill").forEach(b => {
      b.style.width = b.dataset.val + "%";
    });
  }, 200);
}

// ── CHART MODAL ───────────────────────────────────────
function openChartModal() {
  document.getElementById("chartModal").classList.add("open");
  if (!chartsInitialized) { initCharts(); chartsInitialized = true; }
}
function closeChartModal() {
  document.getElementById("chartModal").classList.remove("open");
}
document.addEventListener("keydown", e => { if (e.key === "Escape") closeChartModal(); });

function switchChartTab(id, btn) {
  document.querySelectorAll(".clf-chart-tab").forEach(t => t.classList.remove("active"));
  document.querySelectorAll(".chart-panel").forEach(p => p.classList.remove("active-panel"));
  btn.classList.add("active");
  document.getElementById(`panel-${id}`).classList.add("active-panel");
}

function makeRadarChart(canvasId, label, data, color) {
  const ctx = document.getElementById(canvasId).getContext("2d");
  if (chartInstances[canvasId]) chartInstances[canvasId].destroy();
  chartInstances[canvasId] = new Chart(ctx, {
    type: "radar",
    data: {
      labels: ["Accuracy", "Precision", "Recall", "F1 Score"],
      datasets: [{
        label,
        data,
        borderColor: color,
        backgroundColor: color.replace("1)", "0.12)").replace(")", ",0.12)"),
        pointBackgroundColor: color,
        borderWidth: 2,
        pointRadius: 5
      }]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      scales: {
        r: {
          min: 85, max: 100, ticks: { stepSize: 3, color: "#6e8caa", font: { size: 11 } },
          grid: { color: "rgba(6,182,212,0.15)" },
          pointLabels: { color: "#e2f0ff", font: { size: 13, family: "Syne" } },
          angleLines: { color: "rgba(6,182,212,0.1)" }
        }
      },
      plugins: { legend: { labels: { color: "#e2f0ff", font: { family: "Syne" } } } }
    }
  });
}

function initCharts() {
  makeRadarChart("chartLR", "Logistic Regression", [94.1, 93.2, 95.0, 94.1], "rgba(6,182,212,1)");
  makeRadarChart("chartNB", "Naive Bayes",         [90.5, 89.1, 92.2, 90.6], "rgba(139,92,246,1)");
  makeRadarChart("chartRF", "Random Forest",       [92.8, 91.5, 94.1, 92.8], "rgba(244,63,94,1)");

  // Comparison bar chart
  const ctx = document.getElementById("chartAll").getContext("2d");
  if (chartInstances["chartAll"]) chartInstances["chartAll"].destroy();
  chartInstances["chartAll"] = new Chart(ctx, {
    type: "bar",
    data: {
      labels: ["Logistic Regression", "Naive Bayes", "Random Forest"],
      datasets: [
        { label: "Accuracy", data: [94.1, 90.5, 92.8], backgroundColor: "rgba(6,182,212,0.8)" },
        { label: "F1 Score", data: [94.1, 90.6, 92.8], backgroundColor: "rgba(139,92,246,0.8)" },
        { label: "Precision",data: [93.2, 89.1, 91.5], backgroundColor: "rgba(244,63,94,0.7)" },
        { label: "Recall",   data: [95.0, 92.2, 94.1], backgroundColor: "rgba(245,158,11,0.8)" },
      ]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      scales: {
        x: { ticks: { color: "#e2f0ff", font: { family: "Syne" } }, grid: { color: "rgba(6,182,212,0.1)" } },
        y: { min: 85, ticks: { color: "#6e8caa" }, grid: { color: "rgba(6,182,212,0.1)" } }
      },
      plugins: { legend: { labels: { color: "#e2f0ff", font: { family: "Syne" } } } }
    }
  });
}

// ── PDF REPORT ────────────────────────────────────────
async function downloadReport() {
  if (USE_MOCK) {
    showToast("PDF reports require the backend to be running.", "warning");
    return;
  }
  const btn = document.getElementById("reportBtn");
  btn.disabled = true;
  btn.textContent = "⏳ Generating…";
  try {
    const res = await fetch(`${API_BASE}/api/report/pdf`, { headers: getHeaders() });
    if (!res.ok) throw new Error();
    const blob = await res.blob();
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement("a");
    a.href     = url;
    a.download = `cybershield_report_${new Date().toISOString().slice(0,10)}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
    showToast("✅ PDF report downloaded!", "success");
  } catch {
    showToast("Failed to generate report.", "error");
  } finally {
    btn.disabled = false;
    btn.innerHTML = "📄 PDF Report";
  }
}

// ── HELPERS ───────────────────────────────────────────
function setLoading(on) {
  const btn  = document.getElementById("analyzeBtn");
  const spin = document.getElementById("spinner");
  const txt  = document.getElementById("analyzeBtnText");
  btn.disabled       = on;
  spin.style.display = on ? "block" : "none";
  txt.style.display  = on ? "none" : "inline";
}

function delay(ms) { return new Promise(r => setTimeout(r, ms)); }

let toastTimer;
function showToast(msg, type = "success") {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className   = `toast ${type} show`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("show"), 3400);
}

const API = "";
let OPERATOR = "operator";

// ---------------------------------------------------------------- helpers
async function api(path, opts = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json();
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function toast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(t._timer);
  t._timer = setTimeout(() => t.classList.remove("show"), 3500);
}

function timeAgo(ts) {
  if (!ts) return "–";
  const s = Math.max(0, Math.floor(Date.now() / 1000 - ts));
  if (s < 60) return `${s}s ago`;
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  return `${Math.floor(s / 3600)}h ago`;
}

const BEAST_EMOJI = { Wolf: "🐺", Tiger: "🐅", Demon: "👹", Dragon: "🐉", God: "🌌" };
function beast(level) {
  return `<span class="beast ${esc(level)}">${BEAST_EMOJI[level] || ""} ${esc(level || "?")}</span>`;
}

// ---------------------------------------------------------------- tabs
document.querySelectorAll("#tabs button").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#tabs button").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    if (btn.dataset.tab === "incidents") loadIncidents();
    if (btn.dataset.tab === "approvals") loadApprovals();
    if (btn.dataset.tab === "audit") loadAudit();
    if (btn.dataset.tab === "notifications") loadNotifications();
    if (btn.dataset.tab === "knowledge") searchKb();
    if (btn.dataset.tab === "eval") loadEval();
  });
});

// ---------------------------------------------------------------- overview
async function loadOverview() {
  try {
    const o = await api("/api/overview");
    const m = o.metrics || {};
    const locked = o.lockdown?.locked;
    document.getElementById("lockdown-banner").classList.toggle("hidden", !locked);

    const card = (label, value, cls = "") =>
      `<div class="card"><div class="label">${label}</div><div class="value ${cls}">${value}</div></div>`;
    document.getElementById("health-cards").innerHTML = [
      card("Service", m.service_up ? "UP" : "DOWN", m.service_up ? "ok" : "bad"),
      card("CPU", `${m.cpu_pct ?? "–"}%`, (m.cpu_pct ?? 0) > 80 ? "bad" : "ok"),
      card("Memory", `${m.mem_mb ?? "–"} MB`),
      card("Latency", `${m.latency_ms ?? "–"} ms`),
      card("Error rate", `${m.error_rate ?? "–"}%`, (m.error_rate ?? 0) > 5 ? "bad" : "ok"),
      card("Disk", `${m.disk_pct ?? "–"}%`),
      card("System", locked ? "LOCKED" : "NORMAL", locked ? "bad" : "ok"),
      card("Pending approvals", o.counts?.pending_approvals ?? 0),
    ].join("");

    document.getElementById("beast-legend").innerHTML =
      "<tr><th>Level</th><th>Approval</th></tr>" +
      (o.beast_legend || []).map((b) =>
        `<tr><td>${beast(b.level)}</td><td class="muted">${esc(b.approval)}</td></tr>`).join("");

    const badge = document.getElementById("badge-approvals");
    badge.textContent = o.counts?.pending_approvals ?? 0;
    badge.classList.toggle("hidden", !(o.counts?.pending_approvals > 0));

    document.getElementById("active-incidents").innerHTML = (o.active_incidents || []).length
      ? o.active_incidents.map((i) => `
        <div class="item click" onclick="openIncident(${i.id})">
          <div class="title">#${i.id} ${esc(i.title)} ${beast(i.beast_level)}</div>
          <div class="meta">${esc(i.status)} · ${esc(i.severity)} · ${timeAgo(i.detected_at)}</div>
        </div>`).join("")
      : `<div class="muted">No active incidents. The system is quiet. 🎯</div>`;
  } catch (e) {
    console.error(e);
  }
}
setInterval(loadOverview, 3000);

// ---------------------------------------------------------------- demo controls
async function fault(kind) {
  try {
    const r = await api(`/api/demo/fault/${kind}?seconds=45&mb=300`, { method: "POST" });
    toast(`Fault injected: ${kind} → ${JSON.stringify(r).slice(0, 80)}`);
  } catch (e) { toast(`Failed: ${e.message}`); }
}
async function resetDemo() {
  await api("/api/demo/reset", { method: "POST" });
  toast("Demo app reset.");
}
async function simulateGod() {
  if (!confirm("This locks the whole system (quarantine mode). Continue?")) return;
  const r = await api("/api/lockdown/engage", {
    method: "POST", body: JSON.stringify({ reason: "simulated secret exposure", by: OPERATOR }),
  });
  toast("God-level lockdown engaged.");
  loadOverview();
}
async function unlock() {
  const code = document.getElementById("unlock-code").value;
  const by = document.getElementById("unlock-by").value || OPERATOR;
  const r = await api("/api/lockdown/unlock", {
    method: "POST", body: JSON.stringify({ code, by }),
  });
  if (r.ok) { toast("System unlocked."); loadOverview(); }
  else toast(`Unlock failed: ${r.error}`);
}

// ---------------------------------------------------------------- incidents
async function loadIncidents() {
  const list = await api("/api/incidents");
  document.getElementById("incidents-list").innerHTML = list.length
    ? list.map((i) => `
      <div class="item click" onclick="openIncident(${i.id})">
        <div class="title">#${i.id} ${esc(i.title)} ${beast(i.beast_level)}
          <span class="badge">${esc(i.status)}</span></div>
        <div class="meta">${esc(i.severity)} · ${timeAgo(i.detected_at)} · rule: ${esc(i.rule || "–")}
          ${i.confidence != null ? `· confidence ${Math.round((i.confidence || 0) * 100)}%` : ""}</div>
      </div>`).join("")
    : `<div class="muted">No incidents yet. Inject a fault from the Overview tab.</div>`;
}

async function openIncident(id) {
  document.querySelectorAll("#tabs button").forEach((b) => b.classList.remove("active"));
  document.querySelector('#tabs button[data-tab="incidents"]').classList.add("active");
  document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
  document.getElementById("tab-incidents").classList.add("active");
  await loadIncidents();

  const d = await api(`/api/incidents/${id}`);
  const inc = d.incident;
  const actions = d.actions.map((a) => {
    const ap = a.approval;
    const pending = ap && ap.decision === "pending";
    return `<div class="item">
      <div class="title">${esc(a.action_id)} ${beast(a.beast_level)}
        <span class="badge">${esc(a.status)}</span></div>
      <div class="meta">${esc(a.command_preview)} · ${esc(a.risk_reason)}</div>
      ${a.output ? `<div class="evidence">${esc(a.output)}</div>` : ""}
      ${pending ? `<div class="buttons">
        <button class="approve" onclick="decide(${ap.id}, 'approve')">Approve</button>
        <button class="deny" onclick="decide(${ap.id}, 'deny')">Deny</button>
      </div>` : ""}
    </div>`;
  }).join("");

  const checks = d.verifications.map((v) =>
    `<div class="warn ${v.passed ? "good" : "bad"}">${v.passed ? "✓" : "✗"}
      ${esc(v.metric)}: ${esc(v.before)} → ${esc(v.after)} (target ${esc(v.threshold)})</div>`).join("");

  document.getElementById("incident-detail").innerHTML = `
    <div class="title" style="font-size:18px">#${inc.id} ${esc(inc.title)} ${beast(inc.beast_level)}
      <span class="badge">${esc(inc.status)}</span></div>
    <p class="muted">Detected ${timeAgo(inc.detected_at)} · severity ${esc(inc.severity)} · rule ${esc(inc.rule || "–")}</p>

    <h3>AI diagnosis <span class="badge">${esc(inc.diagnosis_source || "pending")}</span></h3>
    <p>${esc(inc.root_cause || "…")}</p>
    <p class="conf">Confidence: ${Math.round((inc.confidence || 0) * 100)}% ·
      matched playbooks: ${esc(inc.matched_playbooks || "[]")}</p>

    <h3>Evidence</h3>
    ${d.evidence.map((e) => `<div class="evidence">${esc(e.content)}</div>`).join("") || `<p class="muted">none</p>`}

    <h3>Proposed actions</h3>
    ${actions || `<p class="muted">none</p>`}

    <h3>Verification</h3>
    ${checks || `<p class="muted">Not run yet.</p>`}

    <h3>Timeline</h3>
    <div class="timeline">
      ${d.timeline.map((t) => `<div class="tl"><b>${esc(t.event)}</b>
        <span class="muted">· ${esc(t.actor)} · ${timeAgo(t.ts)}</span></div>`).join("") || `<div class="muted">no events</div>`}
    </div>

    <div class="buttons" style="margin-top:14px">
      <button onclick="downloadPostmortem(${inc.id})">⬇ Export postmortem (.md)</button>
    </div>`;
}

async function downloadPostmortem(id) {
  const d = await api(`/api/incidents/${id}/postmortem`);
  const blob = new Blob([d.markdown], { type: "text/markdown" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `incident-${id}-postmortem.md`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(a.href);
  toast("Postmortem exported");
}

async function decide(approvalId, decision) {
  const by = prompt("Your name (approver)", OPERATOR) || OPERATOR;
  OPERATOR = by;
  const r = await api(`/api/approvals/${approvalId}/decide`, {
    method: "POST", body: JSON.stringify({ decision, by }),
  });
  toast(r.waiting_for ? `Waiting for ${r.waiting_for}` :
    r.denied ? "Action denied." : "Action approved and executed.");
  const openId = document.querySelector("#incident-detail .title")?.textContent.match(/#(\d+)/)?.[1];
  if (openId) openIncident(Number(openId));
  loadOverview();
}

// ---------------------------------------------------------------- approvals
async function loadApprovals() {
  const rows = await api("/api/approvals");
  document.getElementById("approvals-list").innerHTML = rows.length
    ? rows.map((r) => `
      <div class="item">
        <div class="title">${esc(r.action?.action_id)} ${beast(r.action?.beast_level)}
          <span class="badge">approval #${r.id}</span></div>
        <div class="meta">incident #${r.incident?.id} ${esc(r.incident?.title || "")} ·
          requested ${timeAgo(r.requested_at)}</div>
        <div class="meta">${esc(r.action?.risk_reason || "")}</div>
        <div class="buttons">
          <button class="approve" onclick="decide(${r.id}, 'approve')">Approve</button>
          <button class="deny" onclick="decide(${r.id}, 'deny')">Deny</button>
        </div>
      </div>`).join("")
    : `<div class="muted">Nothing waiting for approval.</div>`;
}

// ---------------------------------------------------------------- audit
async function loadAudit() {
  const entries = await api("/api/audit?limit=100");
  document.getElementById("audit-table").innerHTML =
    "<tr><th>#</th><th>Event</th><th>Actor</th><th>When</th><th>Hash</th></tr>" +
    entries.map((e) => `<tr>
      <td>${e.id}</td><td>${esc(e.event)}</td><td>${esc(e.actor)}</td>
      <td>${timeAgo(e.ts)}</td><td class="muted" style="font-family:monospace">${esc((e.hash || "").slice(0, 14))}…</td>
    </tr>`).join("");
}
async function verifyChain() {
  const r = await api("/api/audit/verify");
  const el = document.getElementById("chain-status");
  el.textContent = r.ok ? `✅ chain verified (${r.checked} entries)` : `❌ broken at #${r.broken_at}`;
  el.className = `pill ${r.ok ? "ok" : "bad"}`;
}

// ---------------------------------------------------------------- change guard
async function checkChange() {
  const target = document.getElementById("guard-target").value;
  const text = document.getElementById("guard-text").value;
  const v = await api("/api/change-guard", { method: "POST", body: JSON.stringify({ target, text }) });
  document.getElementById("guard-verdict").innerHTML = `
    <div class="verdict">
      <div class="big">${beast(v.level)} · ${esc(v.verdict)}</div>
      <p class="muted">Approval: ${esc(v.approval)}</p>
      ${v.warnings.map((w) => `<div class="warn">${beast(w.level)} <b>${esc(w.check)}</b>: ${esc(w.message)}</div>`).join("")}
      ${v.safer_alternative ? `<p class="good">💡 Safer alternative: ${esc(v.safer_alternative)}</p>` : ""}
    </div>`;
}
async function applyChange() {
  let cfg;
  try { cfg = JSON.parse(document.getElementById("guard-text").value); }
  catch { return toast("Not valid JSON - cannot apply."); }
  const r = await api("/api/change-guard/apply", { method: "POST", body: JSON.stringify({ config: cfg }) });
  toast(r.ok ? "Change applied to the demo app - watch the incident appear." : `Failed: ${JSON.stringify(r)}`);
  loadOverview();
}

// ---------------------------------------------------------------- notifications
async function loadNotifications() {
  const d = await api("/api/notifications");
  document.getElementById("notifications-list").innerHTML = d.items.length
    ? d.items.map((n) => `
      <div class="item">
        <div class="title">${beast(n.level)} ${esc(n.title)}</div>
        <div class="meta">${esc(n.body)} · ${timeAgo(n.created_at)}</div>
      </div>`).join("")
    : `<div class="muted">No notifications.</div>`;
  document.getElementById("pending-list").innerHTML = d.pending.length
    ? d.pending.map((p) => `
      <div class="item">
        <div class="title">${beast(p.level)} ${esc(p.title)}</div>
        <div class="meta">${esc(p.kind)} #${p.id} · ${esc(p.status)}</div>
      </div>`).join("")
    : `<div class="muted">Nothing pending. All patched. ✅</div>`;
}

// ---------------------------------------------------------------- knowledge
async function searchKb() {
  const q = document.getElementById("kb-query")?.value || "";
  const rows = await api(`/api/playbooks?q=${encodeURIComponent(q)}`);
  document.getElementById("kb-results").innerHTML = rows.length
    ? rows.map((p) => `
      <div class="item">
        <div class="title">${esc(p.code)} · ${esc(p.name)} ${p.score != null ? `<span class="badge">score ${p.score}</span>` : ""}</div>
        <div class="meta">${esc(p.topic)} · ${esc(p.severity)} · action: ${esc(p.action)}</div>
        <div class="meta">Cause: ${esc(p.cause)}</div>
        <div class="meta">Fix: ${esc(p.solution)}</div>
      </div>`).join("")
    : `<div class="muted">No matches.</div>`;
}

// ---------------------------------------------------------------- eval
async function runEval() {
  const btn = document.getElementById("eval-btn");
  btn.disabled = true;
  btn.textContent = "Running… (~1 min)";
  try {
    const d = await api("/api/eval/run", { method: "POST" });
    renderEval(d);
  } finally {
    btn.disabled = false;
    btn.textContent = "Run evaluation";
  }
}
async function loadEval() {
  const d = await api("/api/eval");
  if (d.rows?.length) renderEval(d);
}
function renderEval(d) {
  const keys = ["detected", "rca", "evidence", "action", "recovered"];
  const totals = d.totals || {};
  document.getElementById("eval-results").innerHTML = `
    <p class="good" style="font-size:15px">${keys.map((k) => `${k} ${totals[k]?.[0] ?? 0}/${totals[k]?.[1] ?? 0}`).join(" · ")}</p>
    <table class="table">
      <tr><th>Scenario</th>${keys.map((k) => `<th>${k}</th>`).join("")}<th>Notes</th></tr>
      ${d.rows.map((r) => `<tr><td>${esc(r.scenario)}</td>
        ${keys.map((k) => `<td>${r[k] ? "✅" : "❌"}</td>`).join("")}
        <td class="muted">${esc(r.note)}</td></tr>`).join("")}
    </table>`;
}

// ---------------------------------------------------------------- boot
loadOverview();

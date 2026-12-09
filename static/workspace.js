// static/workspace.js
function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

let cachedEvents = [];

function renderEvents() {
  const filter = document.getElementById("impact-filter").value;
  const container = document.getElementById("calendar-list");
  const filtered = filter === "ALL" ? cachedEvents : cachedEvents.filter(e => e.impact === filter);

  if (!filtered.length) {
    container.innerHTML = `<p class="muted">Tiada acara untuk tapisan ini.</p>`;
    return;
  }

  container.innerHTML = filtered.map(ev => `
    <div class="item-row">
      <strong>${escapeHtml(ev.time_myt)} · ${escapeHtml(ev.event)}</strong>
      <div class="muted">Impak: ${escapeHtml(ev.impact)} | Actual: ${escapeHtml(ev.actual ?? "-")} | Forecast: ${escapeHtml(ev.forecast ?? "-")} | Prev: ${escapeHtml(ev.previous ?? "-")}</div>
      <div><small><strong>${escapeHtml(ev.analysis.phase)}:</strong> ${escapeHtml(ev.analysis.bias)} — ${escapeHtml(ev.analysis.reason)}</small></div>
    </div>
  `).join("");
}

async function loadOverview() {
  try {
    const res = await fetch("/api/workspace/overview");
    const data = await res.json();
    cachedEvents = data.events || [];
    renderEvents();

    const newsBox = document.getElementById("news-list");
    const items = data.news?.items || [];
    document.getElementById("news-source-tag").textContent = `${data.news?.source || "GDELT"} · Skor Volatiliti ${data.volatility_score}/100`;

    newsBox.innerHTML = items.length
      ? items.map(n => `
          <div class="item-row">
            <div class="muted">${escapeHtml(n.seen_myt)} · ${escapeHtml(n.category_bm)} (${escapeHtml(n.domain)})</div>
            <div><a href="${escapeHtml(n.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(n.title)}</a></div>
          </div>
        `).join("")
      : `<p class="muted">Suapan berita tidak tersedia buat sementara waktu.</p>`;
  } catch (err) {
    document.getElementById("calendar-list").innerHTML = `<p class="muted">Gagal memuatkan data pasaran.</p>`;
  }
}

function updateCalc() {
  const lot = parseFloat(document.getElementById("calc-lot").value) || 0;
  const spread = parseFloat(document.getElementById("calc-spread").value) || 0;
  const comm = parseFloat(document.getElementById("calc-comm").value) || 0;
  // 1 pip XAUUSD (0.10) untuk 1.00 lot = $10
  const spreadCost = lot * spread * 1.0;
  const commCost = lot * comm;
  const total = spreadCost + commCost;
  const breakEvenPips = lot > 0 ? total / (lot * 1.0) : 0;
  document.getElementById("calc-output").textContent =
    `Kos Anggaran: $${total.toFixed(2)} | Break-Even: ${breakEvenPips.toFixed(1)} pips`;
}

async function askThysmy() {
  const q = document.getElementById("ai-question").value.trim();
  const out = document.getElementById("ai-answer");
  if (!q) return;
  out.textContent = "Menganalisis snapshot...";
  try {
    const res = await fetch("/api/pro/ask", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Requested-With": "THYSMY-Workspace"
      },
      body: JSON.stringify({ question: q })
    });
    const data = await res.json();
    out.textContent = data.answer || "Tiada jawapan diterima.";
  } catch {
    out.textContent = "Ralat sambungan pelayan.";
  }
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("impact-filter").addEventListener("change", renderEvents);
  ["calc-lot", "calc-spread", "calc-comm"].forEach(id =>
    document.getElementById(id).addEventListener("input", updateCalc)
  );
  document.getElementById("btn-ask-ai").addEventListener("click", askThysmy);
  updateCalc();
  loadOverview();
});

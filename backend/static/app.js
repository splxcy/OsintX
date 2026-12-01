const form = document.getElementById("recon-form");
const moduleSelect = document.getElementById("module-select");
const targetInput = document.getElementById("target-input");
const forceRefresh = document.getElementById("force-refresh");
const detectedType = document.getElementById("detected-type");
const resultBox = document.getElementById("result-box");
const historyList = document.getElementById("history-list");
const historyCount = document.getElementById("history-count");
const btnRefreshHistory = document.getElementById("btn-refresh-history");
const aiBox = document.getElementById("ai-box");
const aiContent = document.getElementById("ai-content");
const aiModelTag = document.getElementById("ai-model-tag");

const ipv4Regex = /^(?:\d{1,3}\.){3}\d{1,3}$/;
const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const urlOrDomainRegex = /^(https?:\/\/|www\.)|[a-zA-Z0-9-]+\.[a-zA-Z]{2,}/;

let currentResultPayload = null;

function suggestBadge(value) {
  const trimmed = value.trim();
  if (!trimmed) {
    detectedType.textContent = `MODO: ${moduleSelect.value.toUpperCase()}`;
    return;
  }
  if (emailRegex.test(trimmed)) {
    detectedType.textContent = "PISTA: CORREO";
  } else if (ipv4Regex.test(trimmed)) {
    detectedType.textContent = "PISTA: IPV4";
  } else if (urlOrDomainRegex.test(trimmed)) {
    detectedType.textContent = "PISTA: WEB / DOMINIO";
  } else {
    detectedType.textContent = "PISTA: USER / HANDLE";
  }
}

targetInput.addEventListener("input", (e) => suggestBadge(e.target.value));
moduleSelect.addEventListener("change", () => suggestBadge(targetInput.value));

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    moduleSelect.value = chip.dataset.module;
    targetInput.value = chip.dataset.target;
    suggestBadge(chip.dataset.target);
  });
});

function buildEndpoint(mod, target, refresh) {
  const enc = encodeURIComponent(target);
  switch (mod) {
    case "username":
      return `/api/username/${enc}`;
    case "github":
      return `/api/github/${enc}`;
    case "breaches":
      return `/api/breaches?email=${enc}`;
    case "ip":
      return `/api/ip/${enc}?force_refresh=${refresh}`;
    case "web":
      return `/api/web/inspect?url=${enc}&force_refresh=${refresh}`;
    default:
      return `/api/username/${enc}`;
  }
}

function renderUsernameButtons(data) {
  const list = Array.isArray(data.results) ? data.results : [];
  if (!list.length) {
    return `<pre class="json-dump">${JSON.stringify(data, null, 2)}</pre>`;
  }

  const buttonsHtml = list
    .map((entry) => {
      const platform = entry.platform || "Plataforma";
      const url = entry.url || "#";
      const code = entry.http_status ?? entry.state ?? "";

      if (entry.state === "found") {
        return `
          <a class="platform-btn platform-btn-found" href="${url}" target="_blank" rel="noopener noreferrer" title="Abrir ${platform}">
            <span>${platform}</span>
            <span class="platform-code">IR →</span>
          </a>
        `;
      }

      if (entry.state === "not_found") {
        return `
          <button type="button" class="platform-btn platform-btn-missing" disabled title="No encontrado (${code})">
            <span>${platform}</span>
            <span class="platform-code">NO EXISTE</span>
          </button>
        `;
      }

      return `
        <a class="platform-btn platform-btn-manual" href="${url}" target="_blank" rel="noopener noreferrer" title="Revisar manualmente (${code})">
          <span>${platform}</span>
          <span class="platform-code">${code || "VER"}</span>
        </a>
      `;
    })
    .join("");

  return `
    <div class="history-meta" style="margin-bottom:8px;">
      VERDE = ENCONTRADO (CLIC PARA ABRIR) · ROJO = NO EXISTE · AMBAR = REVISAR MANUAL
    </div>
    <div class="platform-grid">${buttonsHtml}</div>
  `;
}

function renderPayload(payload, scanId = null) {
  currentResultPayload = payload;
  aiBox.style.display = "none";
  aiContent.textContent = "";

  const status = payload.status || (payload.error ? "error" : "found");
  const statusClass = status === "error" ? "status-error" : "status-found";
  const summaryText =
    payload.summary ||
    payload.message ||
    `Consulta completada para ${payload.indicator || payload.username || payload.email || targetInput.value.trim()}`;

  const exportButtons = scanId
    ? `
      <a class="btn btn-ghost btn-sm" href="/api/history/${scanId}/export?fmt=json" download>JSON</a>
      <a class="btn btn-ghost btn-sm" href="/api/history/${scanId}/export?fmt=md" download>MARKDOWN</a>
    `
    : "";

  const aiButton = `<button type="button" class="btn btn-primary btn-sm" id="btn-analyze-ai">ANALIZAR CON IA</button>`;

  const detailData = payload.data !== undefined ? payload.data : payload;
  const isUsernameResult =
    payload.source === "username_osint" ||
    moduleSelect.value === "username" ||
    Array.isArray(detailData.results);

  const bodyContent = isUsernameResult
    ? renderUsernameButtons(detailData)
    : `<pre class="json-dump">${JSON.stringify(detailData, null, 2)}</pre>`;

  resultBox.innerHTML = `
    <div class="result-top">
      <div>
        <span class="status-tag ${statusClass}">${status}</span>
        <span class="history-meta">MODULO: ${payload.source || moduleSelect.value}</span>
      </div>
      <div class="history-actions">${aiButton}${exportButtons}</div>
    </div>
    <p class="summary-line">${summaryText}</p>
    ${bodyContent}
  `;

  const btnAi = document.getElementById("btn-analyze-ai");
  if (btnAi) {
    btnAi.addEventListener("click", () => analyzeCurrentWithAI(btnAi));
  }
}

function formatErrorDetail(detail) {
  if (!detail) return "Error en la consulta";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d) => `${(d.loc || []).join(".")}: ${d.msg || JSON.stringify(d)}`)
      .join(" | ");
  }
  return JSON.stringify(detail, null, 2);
}

async function analyzeCurrentWithAI(btnElement) {
  if (!currentResultPayload) return;

  aiBox.style.display = "block";
  aiContent.textContent = "Analizando hallazgos con IA...";
  if (btnElement) btnElement.disabled = true;

  const indicator = String(
    currentResultPayload.indicator ||
      currentResultPayload.username ||
      currentResultPayload.email ||
      targetInput.value.trim() ||
      "objetivo"
  );

  const detailObj = currentResultPayload.data ?? currentResultPayload;
  const summaryText = `Modulo: ${currentResultPayload.source || moduleSelect.value} | Objetivo: ${indicator} | Resumen: ${currentResultPayload.summary || ""} | Datos: ${JSON.stringify(detailObj)}`;

  try {
    const res = await fetch("/api/ai/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        target: indicator,
        query: indicator,
        module: currentResultPayload.source || moduleSelect.value,
        prompt: summaryText,
        context: summaryText,
        data: detailObj,
      }),
    });

    const data = await res.json();
    if (!res.ok) {
      aiContent.textContent = `Error ${res.status}: ${formatErrorDetail(data.detail || data.error)}`;
      return;
    }

    if (data.model) {
      aiModelTag.textContent = data.model;
    }

    const answer =
      data.analysis ||
      data.response ||
      data.result ||
      data.summary ||
      data.content ||
      JSON.stringify(data, null, 2);

    aiContent.textContent = typeof answer === "string" ? answer : JSON.stringify(answer, null, 2);
  } catch (err) {
    aiContent.textContent = `Error de red al consultar /api/ai/analyze: ${err.message}`;
  } finally {
    if (btnElement) btnElement.disabled = false;
  }
}

async function loadHistory() {
  try {
    const res = await fetch("/api/history?limit=25");
    if (!res.ok) throw new Error("No se pudo cargar el historial");
    const payload = await res.json();
    const items = payload.items || [];
    historyCount.textContent = String(items.length);

    if (!items.length) {
      historyList.innerHTML = `<div class="empty-mini">Aun no hay registros en osintx.db.</div>`;
      return;
    }

    historyList.innerHTML = items
      .map(
        (item) => `
          <div class="history-item">
            <div class="history-head">
              <span class="history-target">${item.indicator}</span>
              <span class="history-meta">#${item.id} · ${item.module}</span>
            </div>
            <div class="history-meta">${item.summary || ""}</div>
            <div class="history-actions">
              <button type="button" class="btn btn-ghost btn-sm" onclick="openHistoryItem(${item.id})">VER</button>
              <a class="btn btn-ghost btn-sm" href="/api/history/${item.id}/export?fmt=json" download>JSON</a>
              <a class="btn btn-ghost btn-sm" href="/api/history/${item.id}/export?fmt=md" download>MD</a>
              <button type="button" class="btn btn-ghost btn-sm" onclick="deleteHistoryItem(${item.id})">BORRAR</button>
            </div>
          </div>
        `
      )
      .join("");
  } catch (err) {
    historyList.innerHTML = `<div class="empty-mini">Error al leer historial: ${err.message}</div>`;
  }
}

window.openHistoryItem = async function (id) {
  const res = await fetch(`/api/history/${id}`);
  if (!res.ok) return;
  const data = await res.json();
  renderPayload(data.result || data, data.id);
};

window.deleteHistoryItem = async function (id) {
  const res = await fetch(`/api/history/${id}`, { method: "DELETE" });
  if (res.ok) loadHistory();
};

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const target = targetInput.value.trim();
  if (!target) return;

  const mod = moduleSelect.value;
  const refresh = forceRefresh.checked ? "true" : "false";
  resultBox.innerHTML = `<div class="empty-code">[ SCANNING // EJECUTANDO ${mod.toUpperCase()}... ]</div>`;
  aiBox.style.display = "none";

  const endpoint = buildEndpoint(mod, target, refresh);

  try {
    const res = await fetch(endpoint);
    const data = await res.json();
    if (!res.ok) {
      resultBox.innerHTML = `
        <span class="status-tag status-error">ERROR ${res.status}</span>
        <p class="summary-line" style="margin-top:10px;">${formatErrorDetail(data.detail)}</p>
      `;
      return;
    }
    renderPayload(data);
    await loadHistory();
  } catch (err) {
    resultBox.innerHTML = `
      <span class="status-tag status-error">RED</span>
      <p class="summary-line" style="margin-top:10px;">${err.message}</p>
    `;
  }
});

btnRefreshHistory.addEventListener("click", loadHistory);
loadHistory();

"use strict";

const catalog = {
  domain: { label: "Domain Intelligence", code: "DNS", description: "Organiza una revisión de registros de tus dominios.", steps: ["Confirma que el dominio es tuyo o que tienes permiso explícito.", "Utiliza únicamente registros obtenidos de tu proveedor o panel autorizado.", "Comprueba que los registros coincidan con el inventario de tu organización."] },
  ip: { label: "IP & ASN", code: "IP", description: "Revisa la documentación de direcciones en tu inventario.", steps: ["Comprueba si la dirección pertenece a tu inventario autorizado.", "Contrasta la documentación de asignación con tu proveedor.", "Evita registrar la ubicación o los datos personales de otras personas."] },
  web: { label: "Seguridad web", code: "HTTP", description: "Revisa cabeceras de tu aplicación a partir de información que ya tienes.", steps: ["Abre exclusivamente tu aplicación o un entorno autorizado.", "Consulta las cabeceras desde las herramientas de desarrollo de tu navegador.", "No copies valores de cookies, autorización ni tokens al informe."] },
  breach: { label: "Exposición de cuentas", code: "PRIV", description: "Gestiona una revisión de seguridad de tus propias cuentas.", steps: ["Revisa las alertas de seguridad del proveedor de tu propia cuenta.", "Si existe una exposición, cambia la contraseña directamente en el servicio.", "Activa la verificación en dos pasos y evita reutilizar contraseñas."] },
  profile: { label: "Privacidad de perfiles", code: "ID", description: "Revisa la información que compartes en tus cuentas.", steps: ["Utiliza la configuración de privacidad de tus propias cuentas.", "Revisa quién puede ver tu perfil y tus publicaciones.", "Elimina datos personales innecesarios y registra solo el resultado de la revisión."] },
  github: { label: "GitHub", code: "GIT", description: "Organiza una revisión de tus repositorios y documentación.", steps: ["Selecciona un repositorio propio o autorizado.", "Comprueba que la documentación, la licencia y los permisos estén actualizados.", "No incluyas secretos ni datos personales en el informe."] },
};

const byId = (id) => document.getElementById(id);
const make = (tag, text, className) => {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
};

let selectedModule = null;
let saving = false;

function showReview(key) {
  const module = catalog[key];
  if (!module) return;
  selectedModule = key;
  byId("review-title").textContent = module.label;
  byId("review-description").textContent = module.description;
  byId("review-checklist").replaceChildren(...module.steps.map((step) => make("li", step)));
  byId("review-panel").hidden = false;
  byId("review-feedback").textContent = "Solo se guarda la categoría, el estado y la fecha.";
  byId("review-panel").scrollIntoView({ block: "nearest" });
}

function renderModules() {
  for (const [key, module] of Object.entries(catalog)) {
    const card = make("button", undefined, "module-card");
    card.type = "button";
    card.append(make("span", module.code, "module-icon"), make("strong", module.label),
      make("span", module.description, "module-description"), make("span", "Revisar →", "module-link"));
    card.addEventListener("click", () => showReview(key));
    byId("module-grid").append(card);
  }
}

byId("classify-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const result = classify(byId("indicator").value);
  byId("indicator").value = "";
  const box = byId("classification");
  if (!result) {
    box.replaceChildren(make("span", "SIN CLASIFICAR", "tag"), make("p", "Formato no reconocido. Selecciona una categoría manualmente o utiliza un ejemplo de dominio, IP, URL o alias con @."));
    return;
  }
  const button = make("button", "Abrir revisión →", "button subtle");
  button.type = "button";
  button.addEventListener("click", () => showReview(result.module));
  box.replaceChildren(make("span", result.label, "tag confirmed"), make("p", "Formato reconocido localmente. No confirma la existencia ni la identidad del dato."), button);
});

byId("close-review").addEventListener("click", () => {
  byId("review-panel").hidden = true;
  selectedModule = null;
});

async function api(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) {
    let message = `Error ${response.status}.`;
    try { message = (await response.json()).detail || message; } catch { /* no details */ }
    throw new Error(message);
  }
  return response.status === 204 ? null : response.json();
}

async function saveReview(outcome) {
  if (!selectedModule || saving) return;
  saving = true;
  byId("save-reviewed").disabled = true;
  byId("save-follow-up").disabled = true;
  byId("review-feedback").textContent = "Guardando revisión…";
  try {
    await api("/api/reviews", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ module: selectedModule, outcome }) });
    byId("review-feedback").textContent = "Revisión guardada sin datos personales.";
    await loadHistory();
  } catch (error) {
    byId("review-feedback").textContent = `No se pudo guardar: ${error.message}`;
  } finally {
    saving = false;
    byId("save-reviewed").disabled = false;
    byId("save-follow-up").disabled = false;
  }
}

byId("save-reviewed").addEventListener("click", () => saveReview("reviewed"));
byId("save-follow-up").addEventListener("click", () => saveReview("follow_up"));

async function loadHistory() {
  const container = byId("history-list");
  container.setAttribute("aria-busy", "true");
  byId("refresh-history").disabled = true;
  try {
    const data = await api("/api/reviews");
    byId("history-count").textContent = `${data.items.length} / ${data.limit}`;
    if (!data.items.length) {
      container.replaceChildren(make("p", "Todavía no hay revisiones registradas.", "empty-state"));
      return;
    }
    container.replaceChildren(...data.items.map((item) => {
      const row = make("div", undefined, "history-row");
      const title = make("div", undefined, "history-label");
      title.append(make("strong", catalog[item.module]?.label || "Revisión"), make("small", new Date(item.created_at).toLocaleString("es-CL"), "muted"));
      const status = make("span", item.outcome === "reviewed" ? "Revisado" : "Seguimiento", "tag");
      const remove = make("button", "Eliminar", "button subtle");
      remove.type = "button";
      remove.setAttribute("aria-label", `Eliminar revisión ${item.id}`);
      remove.addEventListener("click", async () => {
        remove.disabled = true;
        try { await api(`/api/reviews/${item.id}`, { method: "DELETE" }); await loadHistory(); }
        catch (error) { remove.disabled = false; status.textContent = error.message; }
      });
      row.append(title, status, remove);
      return row;
    }));
  } catch (error) {
    container.replaceChildren(make("p", `No se pudo cargar el historial: ${error.message}`, "error"));
  } finally {
    container.removeAttribute("aria-busy");
    byId("refresh-history").disabled = false;
  }
}

byId("refresh-history").addEventListener("click", loadHistory);
document.querySelectorAll(".nav-item").forEach((link) => link.addEventListener("click", () => {
  document.querySelectorAll(".nav-item").forEach((item) => item.classList.toggle("active", item === link));
}));

renderModules();
loadHistory();
api("/api/status").then((data) => {
  byId("service-status").textContent = `Local · ${data.version}`;
}).catch(() => { byId("service-status").textContent = "Servicio no disponible"; });

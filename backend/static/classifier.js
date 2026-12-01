"use strict";

// Clasificación sintáctica exclusivamente local: no confirma identidad, propiedad ni existencia.
function classify(raw) {
  const value = raw.trim();
  if (!value || /\s/.test(value)) return null;
  if (/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) return { module: "breach", label: "Formato de correo" };
  if (/^\d+(?:\.\d+){3}$/.test(value)) {
    const valid = value.split(".").every((part) => /^(0|[1-9]\d{0,2})$/.test(part) && Number(part) <= 255);
    return valid ? { module: "ip", label: "Formato IPv4" } : null;
  }
  if (value.includes(":") && /^[\da-f:.]+$/i.test(value)) {
    try {
      if (new URL(`http://[${value}]/`).hostname) return { module: "ip", label: "Formato IPv6" };
    } catch { return null; }
  }
  if (/^https?:\/\//i.test(value)) {
    try {
      const url = new URL(value);
      if (!url.hostname || url.username || url.password) return null;
      if (url.hostname.toLowerCase() === "github.com" && /^\/[^/]+\/[^/]+\/?$/.test(url.pathname)) {
        return { module: "github", label: "Formato de repositorio" };
      }
      return { module: "web", label: "Formato de URL" };
    } catch { return null; }
  }
  if (/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}\.?$/i.test(value)) {
    return { module: "domain", label: "Formato de dominio" };
  }
  if (/^@[a-z0-9_.-]{1,50}$/i.test(value)) return { module: "profile", label: "Formato de alias" };
  return null;
}

if (typeof module !== "undefined" && module.exports) module.exports = { classify };

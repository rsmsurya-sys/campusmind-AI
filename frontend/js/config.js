/**
 * CampusMind AI — Mahendra College of Engineering (MCE)
 * Frontend API Configuration
 *
 * Smart Origin Detection:
 * - Local single-server (http://127.0.0.1:8000 or localhost:8000): uses same origin.
 * - Cloudflare Pages / CloudFront / remote hosting: uses DEPLOYED_API_URL below.
 *
 * SECURITY: Never put passwords, API keys, OpenAI/Gemini keys, or AWS credentials here.
 */
const DEPLOYED_API_URL = "https://campusmind-ai-backend-g0zt.onrender.com";

function resolveApiBaseUrl() {
  const host = window.location.hostname;
  if (
    window.location.protocol.startsWith("http") &&
    (host === "127.0.0.1" || host === "localhost") &&
    window.location.port === "8000"
  ) {
    return window.location.origin;
  }
  return DEPLOYED_API_URL.replace(/\/$/, "");
}

window.CAMPUSMIND_CONFIG = {
  API_BASE_URL: resolveApiBaseUrl(),
  MAX_UPLOAD_SIZE_MB: 10,
};

window.CampusMindHelpers = {
  escapeHtml(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  },

  getAdminToken() {
    return sessionStorage.getItem("campusmind_admin_token") || "";
  },

  getAdminUsername() {
    return sessionStorage.getItem("campusmind_admin_user") || "";
  },

  setAdminSession(token, username) {
    if (token) {
      sessionStorage.setItem("campusmind_admin_token", token.trim());
      sessionStorage.setItem("campusmind_admin_user", (username || "admin").trim());
    } else {
      sessionStorage.removeItem("campusmind_admin_token");
      sessionStorage.removeItem("campusmind_admin_user");
    }
  },

  adminAuthHeaders(extra = {}) {
    const token = window.CampusMindHelpers.getAdminToken();
    return token ? { ...extra, Authorization: `Bearer ${token}` } : { ...extra };
  },

  formatDate(iso) {
    if (!iso) return "-";
    try {
      return new Date(iso).toLocaleString();
    } catch {
      return iso;
    }
  },

  formatBytes(bytes) {
    if (!bytes && bytes !== 0) return "-";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  },

  statusBadgeClass(status) {
    const s = (status || "").toLowerCase();
    if (s === "open") return "badge-open";
    if (s === "in progress") return "badge-progress";
    if (s === "resolved") return "badge-resolved";
    return "badge-closed";
  },
};

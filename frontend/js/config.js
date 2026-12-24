/**
 * CampusMind AI — Mahendra College of Engineering (MCE)
 * Frontend API Configuration
 *
 * Smart Origin Detection:
 * - When served directly by FastAPI (http://127.0.0.1:8000), uses same origin.
 * - When opened via Live Server / file:// / CloudFront, points to API_OVERRIDE
 *   or defaults to http://127.0.0.1:8000 for local development.
 *
 * AWS Deployment:
 *   Set API_OVERRIDE to your EC2 HTTPS endpoint (e.g. "https://api.your-domain.edu.in").
 *
 * SECURITY: Never put passwords, API keys, OpenAI/Gemini keys, or AWS credentials here.
 */
const API_OVERRIDE = ""; // e.g. "https://api.mce-helpdesk.edu.in" on AWS CloudFront

function resolveApiBaseUrl() {
  if (API_OVERRIDE) return API_OVERRIDE.replace(/\/$/, "");
  if (window.location.protocol.startsWith("http") && window.location.port === "8000") {
    return window.location.origin;
  }
  return "http://127.0.0.1:8000";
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

(() => {
  const { API_BASE_URL, MAX_UPLOAD_SIZE_MB } = window.CAMPUSMIND_CONFIG;
  const {
    escapeHtml,
    getAdminToken,
    getAdminUsername,
    setAdminSession,
    adminAuthHeaders,
    formatDate,
    formatBytes,
  } = window.CampusMindHelpers;

  const adminAlert = document.getElementById("adminAlert");
  const adminLoginCard = document.getElementById("adminLoginCard");
  const adminLoginForm = document.getElementById("adminLoginForm");
  const adminUsernameInput = document.getElementById("adminUsername");
  const adminPasswordInput = document.getElementById("adminPassword");
  const loginBtn = document.getElementById("loginBtn");
  const adminPanel = document.getElementById("adminPanel");
  const signedInUser = document.getElementById("signedInUser");
  const logoutBtn = document.getElementById("logoutBtn");

  const kpiDocs = document.getElementById("kpiDocs");
  const kpiChunks = document.getElementById("kpiChunks");
  const kpiPages = document.getElementById("kpiPages");
  const kpiSize = document.getElementById("kpiSize");

  const analyticsTotalBadge = document.getElementById("analyticsTotalBadge");
  const analyticsCategoryBars = document.getElementById("analyticsCategoryBars");
  const anResolutionRate = document.getElementById("anResolutionRate");
  const anAvgScore = document.getElementById("anAvgScore");
  const analyticsLangBars = document.getElementById("analyticsLangBars");

  const uploadForm = document.getElementById("uploadForm");
  const pdfFileInput = document.getElementById("pdfFile");
  const dropzone = document.getElementById("dropzone");
  const selectedFileInfo = document.getElementById("selectedFileInfo");
  const docCategory = document.getElementById("docCategory");
  const uploadBtn = document.getElementById("uploadBtn");
  const refreshDocsBtn = document.getElementById("refreshDocsBtn");
  const docsTableBody = document.getElementById("docsTableBody");

  function showAlert(message, type = "info") {
    adminAlert.className = `alert alert-${type}`;
    adminAlert.textContent = message;
  }

  function clearAlert() {
    adminAlert.className = "hidden";
    adminAlert.textContent = "";
  }

  function setLoggedInUI(loggedIn) {
    adminLoginCard.classList.toggle("hidden", loggedIn);
    adminPanel.classList.toggle("hidden", !loggedIn);
    if (loggedIn) {
      signedInUser.textContent = getAdminUsername() || "admin";
    }
  }

  // Show/hide password toggle
  document.querySelectorAll("[data-toggle-pw]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const input = document.getElementById(btn.dataset.togglePw);
      if (!input) return;
      const showing = input.type === "text";
      input.type = showing ? "password" : "text";
      btn.textContent = showing ? "Show" : "Hide";
    });
  });

  function updateFileInfo() {
    const file = pdfFileInput.files && pdfFileInput.files[0];
    if (!file) {
      selectedFileInfo.className = "hidden";
      selectedFileInfo.textContent = "";
      return;
    }
    selectedFileInfo.className = "file-pill";
    selectedFileInfo.textContent = `Selected: ${file.name} (${formatBytes(file.size)})`;
  }

  function updateKPIs(docs) {
    const totalChunks = docs.reduce((s, d) => s + Number(d.chunks_indexed || 0), 0);
    const totalPages = docs.reduce((s, d) => s + Number(d.pages_extracted || 0), 0);
    const totalBytes = docs.reduce((s, d) => s + Number(d.file_size_bytes || 0), 0);
    if (kpiDocs) kpiDocs.textContent = docs.length;
    if (kpiChunks) kpiChunks.textContent = totalChunks;
    if (kpiPages) kpiPages.textContent = totalPages;
    if (kpiSize) kpiSize.textContent = formatBytes(totalBytes);
  }

  async function loadAnalytics() {
    if (!getAdminToken()) return;
    try {
      const res = await fetch(`${API_BASE_URL}/admin/analytics`, {
        headers: adminAuthHeaders(),
      });
      if (!res.ok) return;
      const a = await res.json();

      if (analyticsTotalBadge) {
        analyticsTotalBadge.textContent = `${a.total_queries} ${a.total_queries === 1 ? "query" : "queries"}`;
      }
      if (anResolutionRate) anResolutionRate.textContent = `${a.resolution_rate_pct}%`;
      if (anAvgScore) anAvgScore.textContent = `${Math.round((a.avg_relevance_score || 0) * 100)}%`;

      const catEntries = Object.entries(a.queries_by_category || {});
      if (analyticsCategoryBars) {
        if (catEntries.length === 0) {
          analyticsCategoryBars.innerHTML = `<div class="muted">No chat queries recorded yet. Ask a question in Student Chat to populate analytics.</div>`;
        } else {
          const maxCount = Math.max(...catEntries.map(([, c]) => c), 1);
          analyticsCategoryBars.innerHTML = catEntries
            .map(
              ([cat, count]) => `
              <div class="bar-row">
                <div class="bar-meta"><span>${escapeHtml(cat)}</span><span>${count}</span></div>
                <div class="bar-track"><div class="bar-fill" style="width:${Math.round((count / maxCount) * 100)}%"></div></div>
              </div>
            `
            )
            .join("");
        }
      }

      const langMap = a.queries_by_language || {};
      const enCount = langMap.en || 0;
      const taCount = langMap.ta || 0;
      const totalLang = enCount + taCount;
      if (analyticsLangBars) {
        if (totalLang === 0) {
          analyticsLangBars.innerHTML = `<div class="muted">Language breakdown will appear after queries.</div>`;
        } else {
          analyticsLangBars.innerHTML = `
            <div class="bar-row">
              <div class="bar-meta"><span>English</span><span>${enCount} (${Math.round((enCount / totalLang) * 100)}%)</span></div>
              <div class="bar-track"><div class="bar-fill" style="width:${Math.round((enCount / totalLang) * 100)}%"></div></div>
            </div>
            <div class="bar-row">
              <div class="bar-meta"><span>தமிழ் (Tamil)</span><span>${taCount} (${Math.round((taCount / totalLang) * 100)}%)</span></div>
              <div class="bar-track"><div class="bar-fill alt" style="width:${Math.round((taCount / totalLang) * 100)}%"></div></div>
            </div>
          `;
        }
      }
    } catch {
      // Non-blocking analytics failure
    }
  }

  async function loadDocuments() {
    if (!getAdminToken()) {
      setLoggedInUI(false);
      return;
    }

    try {
      const res = await fetch(`${API_BASE_URL}/documents`, {
        headers: adminAuthHeaders(),
      });
      if (res.status === 401) {
        setAdminSession("", "");
        setLoggedInUI(false);
        showAlert("Your admin session expired. Please sign in again.", "warning");
        return;
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);

      const docs = await res.json();
      setLoggedInUI(true);
      updateKPIs(docs);
      loadAnalytics();

      if (docs.length === 0) {
        docsTableBody.innerHTML = `<tr><td colspan="8" class="muted" style="padding:1.25rem;">No documents indexed yet. Upload your first Mahendra College of Engineering PDF above.</td></tr>`;
        return;
      }

      docsTableBody.innerHTML = docs
        .map(
          (doc) => `
          <tr>
            <td>
              <div class="doc-cell">
                <span class="pdf-badge">PDF</span>
                <div>
                  <strong style="color:var(--navy-950);">${escapeHtml(doc.filename)}</strong>
                  <div class="muted">ID: ${escapeHtml(doc.doc_id)}</div>
                </div>
              </div>
            </td>
            <td><span class="chip">${escapeHtml(doc.category)}</span></td>
            <td><strong>${escapeHtml(doc.pages_extracted)}</strong></td>
            <td><strong>${escapeHtml(doc.chunks_indexed)}</strong></td>
            <td>${escapeHtml(formatBytes(doc.file_size_bytes))}</td>
            <td><span class="chip chip-neutral">${escapeHtml(doc.storage_backend)}</span></td>
            <td class="muted">${escapeHtml(formatDate(doc.uploaded_at))}</td>
            <td>
              <button type="button" class="btn btn-danger" data-delete-id="${escapeHtml(doc.doc_id)}" data-delete-name="${escapeHtml(doc.filename)}">
                Delete
              </button>
            </td>
          </tr>
        `
        )
        .join("");

      docsTableBody.querySelectorAll("[data-delete-id]").forEach((btn) => {
        btn.addEventListener("click", () => handleDelete(btn.dataset.deleteId, btn.dataset.deleteName));
      });
    } catch (err) {
      console.error("Load documents error:", err);
      showAlert(`Could not load documents (${err?.message || "backend unreachable at " + API_BASE_URL}).`, "error");
    }
  }

  adminLoginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    loginBtn.disabled = true;
    loginBtn.textContent = "Signing in...";
    clearAlert();

    try {
      const res = await fetch(`${API_BASE_URL}/admin/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: adminUsernameInput.value.trim(),
          password: adminPasswordInput.value,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        showAlert(data.detail || "Invalid Admin ID or Password.", "error");
        return;
      }
      setAdminSession(data.access_token, data.username);
      adminLoginForm.reset();
      showAlert("Signed in successfully to Admin Portal.", "success");
      await loadDocuments();
    } catch (err) {
      console.error("Admin login error:", err);
      const hint = window.location.protocol === "file:" ? " Open http://127.0.0.1:8000 instead of double-clicking the HTML file." : "";
      showAlert(`Login failed: ${err?.message || "Could not connect to backend at " + API_BASE_URL}.${hint}`, "error");
    } finally {
      loginBtn.disabled = false;
      loginBtn.textContent = "Sign In to Dashboard";
    }
  });

  logoutBtn.addEventListener("click", async () => {
    try {
      await fetch(`${API_BASE_URL}/admin/logout`, {
        method: "POST",
        headers: adminAuthHeaders(),
      });
    } catch {
      // Clear local session regardless of network errors
    }
    setAdminSession("", "");
    setLoggedInUI(false);
    showAlert("Logged out successfully.", "info");
  });

  async function handleDelete(docId, filename) {
    if (!getAdminToken()) {
      setLoggedInUI(false);
      showAlert("Please log in first.", "warning");
      return;
    }
    if (!confirm(`Delete "${filename}" and remove all its embeddings from ChromaDB?`)) return;

    try {
      const res = await fetch(`${API_BASE_URL}/documents/${encodeURIComponent(docId)}`, {
        method: "DELETE",
        headers: adminAuthHeaders(),
      });
      const data = await res.json();
      if (res.status === 401) {
        setAdminSession("", "");
        setLoggedInUI(false);
        showAlert("Session expired. Please log in again.", "warning");
        return;
      }
      if (!res.ok) {
        showAlert(data.detail || "Failed to delete document.", "error");
        return;
      }
      showAlert(data.message || "Document deleted.", "success");
      loadDocuments();
    } catch {
      showAlert("Network error while deleting document.", "error");
    }
  }

  uploadForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!getAdminToken()) {
      setLoggedInUI(false);
      showAlert("Please sign in before uploading.", "warning");
      return;
    }

    const file = pdfFileInput.files && pdfFileInput.files[0];
    if (!file) {
      showAlert("Please select a PDF file to upload.", "warning");
      return;
    }
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      showAlert("Only .pdf files are supported.", "error");
      return;
    }
    if (file.size > MAX_UPLOAD_SIZE_MB * 1024 * 1024) {
      showAlert(`File exceeds maximum size limit of ${MAX_UPLOAD_SIZE_MB} MB.`, "error");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);
    formData.append("category", docCategory.value);

    uploadBtn.disabled = true;
    uploadBtn.textContent = "Indexing PDF...";
    showAlert("Extracting text, chunking, generating embeddings, and saving to ChromaDB...", "info");

    try {
      const res = await fetch(`${API_BASE_URL}/upload`, {
        method: "POST",
        headers: adminAuthHeaders(),
        body: formData,
      });
      const data = await res.json();
      if (res.status === 401) {
        setAdminSession("", "");
        setLoggedInUI(false);
        showAlert("Session expired. Please log in again.", "warning");
        return;
      }
      if (!res.ok) {
        showAlert(data.detail || `Upload failed (HTTP ${res.status}).`, "error");
        return;
      }
      showAlert(data.message, "success");
      uploadForm.reset();
      updateFileInfo();
      loadDocuments();
    } catch {
      showAlert(`Failed to reach backend at ${API_BASE_URL}.`, "error");
    } finally {
      uploadBtn.disabled = false;
      uploadBtn.textContent = "Upload & Index PDF";
    }
  });

  refreshDocsBtn.addEventListener("click", loadDocuments);
  pdfFileInput.addEventListener("change", updateFileInfo);

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      pdfFileInput.files = e.dataTransfer.files;
      updateFileInfo();
    }
  });

  if (getAdminToken()) {
    loadDocuments();
  }
})();

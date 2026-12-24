(() => {
  const { API_BASE_URL } = window.CAMPUSMIND_CONFIG;
  const {
    escapeHtml,
    getAdminToken,
    getAdminUsername,
    setAdminSession,
    adminAuthHeaders,
    formatDate,
    statusBadgeClass,
  } = window.CampusMindHelpers;

  const ticketAlert = document.getElementById("ticketAlert");
  const ticketForm = document.getElementById("ticketForm");
  const submitTicketBtn = document.getElementById("submitTicketBtn");
  const createdTicketCard = document.getElementById("createdTicketCard");
  const lookupForm = document.getElementById("lookupForm");
  const lookupIdInput = document.getElementById("lookupIdInput");
  const lookupResult = document.getElementById("lookupResult");

  const ticketLoginCard = document.getElementById("ticketLoginCard");
  const ticketAdminLoginForm = document.getElementById("ticketAdminLoginForm");
  const ticketAdminUsername = document.getElementById("ticketAdminUsername");
  const ticketAdminPassword = document.getElementById("ticketAdminPassword");
  const ticketLoginBtn = document.getElementById("ticketLoginBtn");
  const ticketAdminPanel = document.getElementById("ticketAdminPanel");
  const ticketAdminUser = document.getElementById("ticketAdminUser");
  const ticketLogoutBtn = document.getElementById("ticketLogoutBtn");
  const filterStatus = document.getElementById("filterStatus");
  const filterCategory = document.getElementById("filterCategory");
  const refreshTicketsBtn = document.getElementById("refreshTicketsBtn");
  const adminTicketsBody = document.getElementById("adminTicketsBody");

  const tkTotal = document.getElementById("tkTotal");
  const tkOpen = document.getElementById("tkOpen");
  const tkProgress = document.getElementById("tkProgress");
  const tkResolved = document.getElementById("tkResolved");

  function showAlert(msg, type = "info") {
    ticketAlert.className = `alert alert-${type}`;
    ticketAlert.textContent = msg;
  }

  function setTicketAdminUI(loggedIn) {
    ticketLoginCard.classList.toggle("hidden", loggedIn);
    ticketAdminPanel.classList.toggle("hidden", !loggedIn);
    if (loggedIn) {
      ticketAdminUser.textContent = getAdminUsername() || "admin";
    }
  }

  function renderStatusStepper(status) {
    const order = ["Open", "In Progress", "Resolved", "Closed"];
    const idx = Math.max(0, order.indexOf(status));
    return `
      <div class="status-stepper">
        ${order
          .map(
            (label, i) => `
          <div class="step-item ${i <= idx ? "done" : ""}">
            <div class="step-bar"></div>
            <span>${label}</span>
          </div>`
          )
          .join("")}
      </div>
    `;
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

  // Tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const target = btn.dataset.tab;
      document.getElementById("studentTab").classList.toggle("hidden", target !== "studentTab");
      document.getElementById("adminTab").classList.toggle("hidden", target !== "adminTab");
      if (target === "adminTab") {
        if (getAdminToken()) {
          loadAdminTickets();
        } else {
          setTicketAdminUI(false);
        }
      }
    });
  });

  // Pre-fill form from Chat redirect query string
  const params = new URLSearchParams(window.location.search);
  if (params.get("question")) {
    document.getElementById("ticketQuestion").value = params.get("question");
  }
  if (params.get("category")) {
    const catSelect = document.getElementById("ticketCategory");
    if ([...catSelect.options].some((o) => o.value === params.get("category"))) {
      catSelect.value = params.get("category");
    }
  }
  if (params.get("language") === "ta" || params.get("language") === "en") {
    document.getElementById("ticketLanguage").value = params.get("language");
  }

  // Submit new ticket
  ticketForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    submitTicketBtn.disabled = true;
    createdTicketCard.classList.add("hidden");

    const payload = {
      student_name: document.getElementById("studentName").value.trim(),
      student_email: document.getElementById("studentEmail").value.trim(),
      department: document.getElementById("department").value.trim(),
      category: document.getElementById("ticketCategory").value,
      language: document.getElementById("ticketLanguage").value,
      question: document.getElementById("ticketQuestion").value.trim(),
    };

    try {
      const res = await fetch(`${API_BASE_URL}/tickets`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        showAlert(data.detail || "Could not create support ticket.", "error");
        return;
      }
      createdTicketCard.classList.remove("hidden");
      createdTicketCard.innerHTML = `
        <strong>Support Ticket Created!</strong><br />
        Your Ticket ID: <code style="font-size:1rem; font-weight:800;">${escapeHtml(data.ticket_id)}</code><br />
        Status: <span class="badge ${statusBadgeClass(data.status)}">${escapeHtml(data.status)}</span><br />
        <span class="muted">Save this ID to track updates from Mahendra College of Engineering staff.</span>
      `;
      lookupIdInput.value = data.ticket_id;
      ticketForm.reset();
      document.getElementById("department").value = "B.Tech AI & DS";
      showAlert(`Ticket ${data.ticket_id} submitted successfully.`, "success");
    } catch (err) {
      console.error("Submit ticket error:", err);
      showAlert(`Could not submit ticket: ${err?.message || "Could not connect to backend at " + API_BASE_URL}.`, "error");
    } finally {
      submitTicketBtn.disabled = false;
    }
  });

  // Lookup ticket by ID
  lookupForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = lookupIdInput.value.trim();
    if (!id) return;

    lookupResult.innerHTML = `<span class="muted">Looking up ticket status...</span>`;
    try {
      const res = await fetch(`${API_BASE_URL}/tickets/${encodeURIComponent(id)}`);
      const data = await res.json();
      if (!res.ok) {
        lookupResult.innerHTML = `<div class="alert alert-error" style="margin:0;">${escapeHtml(data.detail || "Ticket not found.")}</div>`;
        return;
      }
      lookupResult.innerHTML = `
        <div class="card" style="box-shadow:none; background:var(--slate-50); border-radius:var(--radius);">
          <div class="card-body" style="padding:1rem;">
            <div style="display:flex; justify-content:space-between; gap:0.5rem; flex-wrap:wrap; align-items:center;">
              <strong style="font-size:1rem; color:var(--navy-950);">${escapeHtml(data.ticket_id)}</strong>
              <span class="badge ${statusBadgeClass(data.status)}">${escapeHtml(data.status)}</span>
            </div>
            ${renderStatusStepper(data.status)}
            <div style="margin-bottom:0.3rem;"><span class="chip">${escapeHtml(data.category)}</span> <span class="muted" style="margin-left:0.35rem;">${escapeHtml(formatDate(data.created_at))}</span></div>
            <div style="font-size:0.88rem; margin:0.5rem 0; color:var(--slate-700);"><strong>Question:</strong> ${escapeHtml(data.question)}</div>
            <div style="padding:0.65rem 0.8rem; background:var(--white); border:1px solid var(--slate-200); border-radius:var(--radius-sm); font-size:0.86rem;">
              <strong style="color:var(--navy-900);">Staff Response:</strong><br />
              <span style="color:var(--slate-700);">${escapeHtml(data.admin_response || "Awaiting review by college helpdesk staff.")}</span>
            </div>
          </div>
        </div>
      `;
    } catch {
      lookupResult.innerHTML = `<div class="alert alert-error" style="margin:0;">Could not connect to backend at ${API_BASE_URL}.</div>`;
    }
  });

  // Admin Login
  ticketAdminLoginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    ticketLoginBtn.disabled = true;
    ticketLoginBtn.textContent = "Signing in...";

    try {
      const res = await fetch(`${API_BASE_URL}/admin/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: ticketAdminUsername.value.trim(),
          password: ticketAdminPassword.value,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        showAlert(data.detail || "Invalid Admin ID or Password.", "error");
        return;
      }
      setAdminSession(data.access_token, data.username);
      ticketAdminLoginForm.reset();
      showAlert("Signed in to Admin Ticket Viewer.", "success");
      loadAdminTickets();
    } catch (err) {
      console.error("Ticket login error:", err);
      showAlert(`Login failed: ${err?.message || "Could not connect to backend at " + API_BASE_URL}.`, "error");
    } finally {
      ticketLoginBtn.disabled = false;
      ticketLoginBtn.textContent = "Login & View Tickets";
    }
  });

  ticketLogoutBtn.addEventListener("click", async () => {
    try {
      await fetch(`${API_BASE_URL}/admin/logout`, {
        method: "POST",
        headers: adminAuthHeaders(),
      });
    } catch {
      // ignore network error on logout
    }
    setAdminSession("", "");
    setTicketAdminUI(false);
    showAlert("Logged out successfully.", "info");
  });

  function updateTicketKPIs(tickets) {
    if (tkTotal) tkTotal.textContent = tickets.length;
    if (tkOpen) tkOpen.textContent = tickets.filter((t) => t.status === "Open").length;
    if (tkProgress) tkProgress.textContent = tickets.filter((t) => t.status === "In Progress").length;
    if (tkResolved) tkResolved.textContent = tickets.filter((t) => t.status === "Resolved").length;
  }

  // Admin tickets list
  async function loadAdminTickets() {
    if (!getAdminToken()) {
      setTicketAdminUI(false);
      return;
    }

    const qs = new URLSearchParams();
    if (filterStatus.value) qs.set("status", filterStatus.value);
    if (filterCategory.value) qs.set("category", filterCategory.value);

    try {
      const url = `${API_BASE_URL}/tickets${qs.toString() ? `?${qs.toString()}` : ""}`;
      const res = await fetch(url, { headers: adminAuthHeaders() });
      if (res.status === 401) {
        setAdminSession("", "");
        setTicketAdminUI(false);
        showAlert("Your admin session expired. Please sign in again.", "warning");
        return;
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);

      setTicketAdminUI(true);

      const tickets = await res.json();
      updateTicketKPIs(tickets);

      if (tickets.length === 0) {
        adminTicketsBody.innerHTML = `<tr><td colspan="6" class="muted" style="padding:1.25rem;">No tickets match the selected filters.</td></tr>`;
        return;
      }

      adminTicketsBody.innerHTML = tickets
        .map(
          (t) => `
          <tr>
            <td><strong style="color:var(--navy-950);">${escapeHtml(t.ticket_id)}</strong><div class="muted">${escapeHtml(formatDate(t.created_at))}</div></td>
            <td><strong>${escapeHtml(t.student_name)}</strong><div class="muted">${escapeHtml(t.student_email)}<br/>${escapeHtml(t.department)}</div></td>
            <td><span class="chip">${escapeHtml(t.category)}</span><div class="muted" style="margin-top:0.2rem;">${t.language === "ta" ? "தமிழ்" : "English"}</div></td>
            <td style="max-width:260px;">${escapeHtml(t.question)}</td>
            <td><span class="badge ${statusBadgeClass(t.status)}">${escapeHtml(t.status)}</span></td>
            <td style="min-width:240px;">
              <select class="form-control" style="margin-bottom:0.4rem; padding:0.38rem;" data-status-for="${escapeHtml(t.ticket_id)}">
                ${["Open", "In Progress", "Resolved", "Closed"]
                  .map((s) => `<option value="${s}" ${s === t.status ? "selected" : ""}>${s}</option>`)
                  .join("")}
              </select>
              <textarea class="form-control" style="min-height:58px; margin-bottom:0.4rem; font-size:0.82rem;" placeholder="Add staff response..." data-resp-for="${escapeHtml(t.ticket_id)}">${escapeHtml(t.admin_response || "")}</textarea>
              <button type="button" class="btn btn-primary btn-sm" data-save-ticket="${escapeHtml(t.ticket_id)}">Save Update</button>
            </td>
          </tr>
        `
        )
        .join("");

      adminTicketsBody.querySelectorAll("[data-save-ticket]").forEach((btn) => {
        btn.addEventListener("click", () => saveTicketUpdate(btn.dataset.saveTicket));
      });
    } catch (err) {
      console.error("Load admin tickets error:", err);
      showAlert(`Could not load tickets (${err?.message || "backend unreachable at " + API_BASE_URL}).`, "error");
    }
  }

  async function saveTicketUpdate(ticketId) {
    const statusEl = adminTicketsBody.querySelector(`[data-status-for="${ticketId}"]`);
    const respEl = adminTicketsBody.querySelector(`[data-resp-for="${ticketId}"]`);

    try {
      const res = await fetch(`${API_BASE_URL}/tickets/${encodeURIComponent(ticketId)}`, {
        method: "PATCH",
        headers: adminAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({
          status: statusEl.value,
          admin_response: respEl.value.trim(),
        }),
      });
      const data = await res.json();
      if (res.status === 401) {
        setAdminSession("", "");
        setTicketAdminUI(false);
        showAlert("Session expired. Please log in again.", "warning");
        return;
      }
      if (!res.ok) {
        showAlert(data.detail || "Failed to update ticket.", "error");
        return;
      }
      showAlert(`Updated ticket ${ticketId} to "${data.status}".`, "success");
      loadAdminTickets();
    } catch {
      showAlert("Network error while updating ticket.", "error");
    }
  }

  filterStatus.addEventListener("change", loadAdminTickets);
  filterCategory.addEventListener("change", loadAdminTickets);
  refreshTicketsBtn.addEventListener("click", loadAdminTickets);
})();

(() => {
  const { API_BASE_URL } = window.CAMPUSMIND_CONFIG;
  const { escapeHtml } = window.CampusMindHelpers;

  const chatMessages = document.getElementById("chatMessages");
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const sendBtn = document.getElementById("sendBtn");
  const languageSelect = document.getElementById("languageSelect");
  const clearChatBtn = document.getElementById("clearChatBtn");
  const healthStatus = document.getElementById("healthStatus");
  const navStatusPill = document.getElementById("navStatusPill");
  const statDocs = document.getElementById("statDocs");
  const statChunks = document.getElementById("statChunks");
  const statTickets = document.getElementById("statTickets");

  const initialHeroHTML = chatMessages.innerHTML;

  function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  function formatAnswerHTML(rawText) {
    const lines = String(rawText || "").split(/\r?\n/);
    let html = "";
    let inList = false;

    const closeList = () => {
      if (inList) {
        html += "</ul>";
        inList = false;
      }
    };

    for (const rawLine of lines) {
      const line = rawLine.trim();
      if (!line) {
        closeList();
        continue;
      }
      if (/^[-•]\s+/.test(line)) {
        if (!inList) {
          html += `<ul class="answer-list">`;
          inList = true;
        }
        html += `<li>${escapeHtml(line.replace(/^[-•]\s+/, ""))}</li>`;
      } else if (/^(Note:|குறிப்பு:)/i.test(line)) {
        closeList();
        html += `<div class="answer-note">${escapeHtml(line)}</div>`;
      } else {
        closeList();
        html += `<p>${escapeHtml(line)}</p>`;
      }
    }
    closeList();
    return `<div class="answer-body">${html}</div>`;
  }

  async function checkHealth() {
    try {
      const res = await fetch(`${API_BASE_URL}/health`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      healthStatus.innerHTML = `<span class="status-dot online"></span><span>Online &middot; ${escapeHtml(data.llm_provider)}</span>`;
      if (navStatusPill) {
        navStatusPill.innerHTML = `<span class="status-dot online"></span>System Online`;
      }
      if (statDocs) statDocs.textContent = data.documents_indexed;
      if (statChunks) statChunks.textContent = data.chunks_indexed;
      if (statTickets) statTickets.textContent = data.open_tickets;
    } catch {
      healthStatus.innerHTML = `<span class="status-dot offline"></span><span>Backend unreachable</span>`;
      if (navStatusPill) {
        navStatusPill.innerHTML = `<span class="status-dot offline"></span>Offline`;
      }
    }
  }

  function appendUserMessage(text) {
    const row = document.createElement("div");
    row.className = "msg-row user";
    row.innerHTML = `
      <div class="message user">${escapeHtml(text)}</div>
      <span class="msg-avatar user" aria-hidden="true">ST</span>
    `;
    chatMessages.appendChild(row);
    scrollToBottom();
  }

  function appendLoadingMessage() {
    const row = document.createElement("div");
    row.className = "msg-row";
    row.id = "loadingBubble";
    row.innerHTML = `
      <span class="msg-avatar bot" aria-hidden="true">CM</span>
      <div class="message bot">
        <div class="typing-indicator">
          <span class="typing-dot"></span>
          <span class="typing-dot"></span>
          <span class="typing-dot"></span>
          <span style="margin-left:0.25rem;">Routing query, running hybrid search &amp; reranking...</span>
        </div>
      </div>
    `;
    chatMessages.appendChild(row);
    scrollToBottom();
    return row;
  }

  function appendBotMessage(data, originalQuery) {
    const row = document.createElement("div");
    row.className = "msg-row";

    const langLabel = data.language === "ta" ? "தமிழ்" : "English";
    const statusBadge = data.found
      ? `<span class="badge badge-resolved">Grounded Answer</span>`
      : `<span class="badge badge-open">Not Found in Docs</span>`;

    let html = `
      <span class="msg-avatar bot" aria-hidden="true">CM</span>
      <div class="message bot">
        <div class="message-meta">
          <span class="chip">${escapeHtml(data.category)}</span>
          <span class="chip chip-neutral">${escapeHtml(langLabel)}</span>
          ${statusBadge}
        </div>
        ${formatAnswerHTML(data.answer)}
    `;

    if (data.sources && data.sources.length > 0) {
      html += `
        <div class="sources-box">
          <div class="sources-title">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
            Source References (${data.sources.length})
          </div>
          <div class="sources-grid">
      `;
      for (const src of data.sources) {
        const pct = Math.min(100, Math.max(0, Math.round((src.relevance_score || 0) * 100)));
        html += `
          <div class="source-item">
            <div class="source-item-head">
              <span>${escapeHtml(src.document_name)}</span>
              <span class="muted">p.${escapeHtml(src.page_number)}</span>
            </div>
            <div class="score-bar-wrap">
              <div class="score-bar"><div class="score-bar-fill" style="width:${pct}%"></div></div>
              <span class="score-text">${pct}% match</span>
            </div>
            <div class="source-excerpt">${escapeHtml(src.excerpt)}</div>
          </div>
        `;
      }
      html += `</div></div>`;
    }

    if (data.suggest_ticket) {
      const ticketParams = new URLSearchParams({
        question: originalQuery,
        category: data.category || "General enquiry",
        language: data.language || "en",
      });
      html += `
        <div class="ticket-cta">
          <span>Information was not found in uploaded MCE documents. Raise a support ticket for staff assistance.</span>
          <a class="btn btn-primary btn-sm" href="tickets.html?${ticketParams.toString()}">Create Support Ticket</a>
        </div>
      `;
    }

    if (data.trace) {
      const t = data.trace;
      html += `
        <details class="trace-details">
          <summary>View RAG pipeline trace</summary>
          <div class="trace-steps">
            <span class="trace-pill">Lang: <strong>${escapeHtml(t.detected_language)}</strong></span>
            <span>&rarr;</span>
            <span class="trace-pill">Route: <strong>${escapeHtml(t.routed_category)}</strong> (${Math.round(t.category_confidence * 100)}%)</span>
            <span>&rarr;</span>
            <span class="trace-pill">Hybrid: <strong>${t.vector_candidates}</strong> vec + <strong>${t.bm25_candidates}</strong> BM25${t.used_fallback_search ? " (fallback)" : ""}</span>
            <span>&rarr;</span>
            <span class="trace-pill">Rerank: <strong>${t.reranked_count}</strong> (top ${t.top_score})</span>
            <span>&rarr;</span>
            <span class="trace-pill">Gen: <strong>${escapeHtml(t.llm_provider)}</strong></span>
          </div>
        </details>
      `;
    }

    const escalateParams = new URLSearchParams({
      question: originalQuery,
      category: data.category || "General enquiry",
      language: data.language || "en",
    });

    html += `
        <div class="msg-actions">
          <button type="button" class="msg-action-btn copy-btn">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
            Copy answer
          </button>
          <button type="button" class="msg-action-btn helpful-btn">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3H14z"/></svg>
            Helpful
          </button>
          <a class="msg-action-btn" href="tickets.html?${escalateParams.toString()}">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 9a3 3 0 0 1 0 6v2a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-2a3 3 0 0 1 0-6V7a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2z"/></svg>
            Need staff help
          </a>
        </div>
      </div>
    `;
    row.innerHTML = html;

    const copyBtn = row.querySelector(".copy-btn");
    if (copyBtn) {
      copyBtn.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(data.answer || "");
          copyBtn.classList.add("done");
          copyBtn.textContent = "Copied!";
          setTimeout(() => {
            copyBtn.classList.remove("done");
            copyBtn.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg> Copy answer`;
          }, 1800);
        } catch {
          copyBtn.textContent = "Copy unavailable";
        }
      });
    }
    const helpfulBtn = row.querySelector(".helpful-btn");
    if (helpfulBtn) {
      helpfulBtn.addEventListener("click", () => {
        helpfulBtn.classList.add("done");
        helpfulBtn.textContent = "Thanks for feedback";
        helpfulBtn.disabled = true;
      });
    }

    chatMessages.appendChild(row);
    scrollToBottom();
  }

  function appendErrorMessage(errText) {
    const row = document.createElement("div");
    row.className = "msg-row";
    row.innerHTML = `
      <span class="msg-avatar bot" aria-hidden="true">CM</span>
      <div class="message bot">
        <div class="alert alert-error" style="margin:0;">${escapeHtml(errText)}</div>
      </div>
    `;
    chatMessages.appendChild(row);
    scrollToBottom();
  }

  async function submitQuery(query) {
    const trimmed = query.trim();
    if (!trimmed) return;

    appendUserMessage(trimmed);
    chatInput.value = "";
    sendBtn.disabled = true;
    const loading = appendLoadingMessage();

    try {
      const res = await fetch(`${API_BASE_URL}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: trimmed,
          language: languageSelect.value,
        }),
      });
      const data = await res.json();
      loading.remove();

      if (!res.ok) {
        appendErrorMessage(data.detail || `Request failed with status ${res.status}.`);
        return;
      }
      appendBotMessage(data, trimmed);
    } catch {
      loading.remove();
      appendErrorMessage(
        `Could not connect to the CampusMind AI backend at ${API_BASE_URL}. Please ensure FastAPI is running.`
      );
    } finally {
      sendBtn.disabled = false;
      chatInput.focus();
    }
  }

  function bindPromptButtons(root = document) {
    root.querySelectorAll(".prompt-btn, .quick-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        submitQuery(btn.dataset.query || btn.textContent);
      });
    });
  }

  // Segmented language control sync
  document.querySelectorAll(".seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      languageSelect.value = btn.dataset.lang;
    });
  });

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    submitQuery(chatInput.value);
  });

  clearChatBtn.addEventListener("click", () => {
    chatMessages.innerHTML = initialHeroHTML;
    bindPromptButtons(chatMessages);
  });

  bindPromptButtons(document);
  checkHealth();
})();

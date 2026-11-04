// src/ui_app/static/app.js
// SPIDY Holographic Command Center UI Controller

(() => {
  // DOM Elements
  const canvas = document.getElementById("arc-reactor-canvas");
  const ctx = canvas.getContext("2d");
  const reactorSubtitle = document.getElementById("reactor-subtitle");
  const reactorStatusChip = document.getElementById("reactor-status-chip");
  const liveClock = document.getElementById("live-clock");
  const liveDate = document.getElementById("live-date");
  const activityFeed = document.getElementById("activity-log-feed");
  const chatFeed = document.getElementById("chat-stream-feed");
  const chatForm = document.getElementById("hud-chat-form");
  const userInput = document.getElementById("hud-user-input");
  const cpuText = document.getElementById("cpu-load-text");
  const cpuProgress = document.getElementById("cpu-progress-fill");
  const gridCpu = document.getElementById("grid-cpu");
  const gridRam = document.getElementById("grid-ram");
  const gridDisk = document.getElementById("grid-disk");
  const gridTools = document.getElementById("grid-tools");
  const btnMic = document.getElementById("btn-mic");
  const btnConvo = document.getElementById("btn-convo");
  const btnAudioToggle = document.getElementById("btn-audio-toggle");
  const btnVisionScreen = document.getElementById("btn-vision-screen");

  // Modal Elements
  const modal = document.getElementById("confirmation-modal");
  const modalToolName = document.getElementById("modal-tool-name");
  const modalRiskLevel = document.getElementById("modal-risk-level");
  const modalPromptText = document.getElementById("modal-prompt-text");
  const modalBtnApprove = document.getElementById("modal-btn-approve");
  const modalBtnDeny = document.getElementById("modal-btn-deny");

  // State
  let ws = null;
  let currentState = "idle";
  let voiceMuted = false;
  let animFrame = 0;
  let currentConfirmationId = null;
  let convoMode = false;
  let speechRecognizer = null;
  let isSpeakingAssistant = false;
  let isListeningSpeech = false;

  // Arc Reactor Palette
  const PALETTES = {
    idle: { core: "#00E5FF", glow: "#00B0FF", ring: "#01579B", text: "Standing by for voice directive..." },
    listening: { core: "#18FFFF", glow: "#00E5FF", ring: "#00B0FF", text: "Listening for directive..." },
    thinking: { core: "#FFB300", glow: "#FFE082", ring: "#FF6F00", text: "SPIDY reasoning cortex active..." },
    speaking: { core: "#00E676", glow: "#69F0AE", ring: "#00C853", text: "SPIDY audio output active..." },
    confirm: { core: "#FF1744", glow: "#FF5252", ring: "#D50000", text: "SECURITY CONFIRMATION REQUIRED" }
  };

  // --- Clock & Date Updater ---
  function updateClock() {
    const now = new Date();
    liveClock.textContent = now.toLocaleTimeString("en-US", { hour12: true });
    liveDate.textContent = now.toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" }).toUpperCase();
  }
  setInterval(updateClock, 1000);
  updateClock();

  // --- WebSocket Connection ---
  function connectWebSocket() {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${protocol}//${window.location.host}/ws`;

    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      addActivityRow("12:00:00", "Neural link established with local SPIDY server", "success");
      setState("idle");
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        handleServerEvent(data);
      } catch (err) {
        console.error("WS Parse Error", err);
      }
    };

    ws.onclose = () => {
      addActivityRow("WARN", "Server connection dropped - Reconnecting...", "warning");
      setState("idle");
      setTimeout(connectWebSocket, 2000);
    };
  }

  function handleServerEvent(data) {
    switch (data.type) {
      case "init":
        if (data.ram_pct !== undefined) updateTelemetry(data.ram_pct, data.disk_pct, data.cpu_pct);
        if (data.activity && Array.isArray(data.activity)) {
          activityFeed.innerHTML = "";
          data.activity.forEach(a => addActivityRow(a.time, a.text, a.level));
        }
        if (data.history && Array.isArray(data.history)) {
          chatFeed.innerHTML = "";
          data.history.forEach(h => {
            appendChatMessage("user", h.user);
            appendChatMessage("assistant", h.assistant, h.tool);
          });
        }
        break;

      case "status":
        if (data.state) {
          setState(data.state);
          if (data.state === "speaking") {
            isSpeakingAssistant = true;
          } else if (data.state === "idle" || data.state === "listening") {
            isSpeakingAssistant = false;
          }
        }
        if (data.speech_ended) {
          isSpeakingAssistant = false;
        }
        if (data.subtitle) reactorSubtitle.textContent = data.subtitle;
        if (data.ram_pct !== undefined) updateTelemetry(data.ram_pct, data.disk_pct, data.cpu_pct);

        if (convoMode && (data.speech_ended || data.state === "listening" || (data.state === "idle" && !isSpeakingAssistant))) {
          setState("listening");
          reactorSubtitle.textContent = "Listening via hardware mic...";
        }
        break;

      case "activity":
        if (data.item) {
          addActivityRow(data.item.time, data.item.text, data.item.level);
        }
        break;

      case "user_message":
        appendChatMessage("user", data.text);
        break;

      case "assistant_message":
        appendChatMessage("assistant", data.text, data.tool);
        break;

      case "confirmation_request":
        openConfirmationModal(data);
        break;

      case "telemetry":
        updateTelemetry(data.ram_pct, data.disk_pct, data.cpu_pct);
        break;

      case "proactive_alert":
        addActivityRow(data.timestamp || new Date().toLocaleTimeString(), `[PROACTIVE ${data.level}] ${data.message}`, data.level === "CRITICAL" ? "error" : "warning");
        break;

      default:
        break;
    }
  }

  function setState(state) {
    if (PALETTES[state]) {
      currentState = state;
      reactorSubtitle.textContent = PALETTES[state].text;
      reactorStatusChip.textContent = state.toUpperCase();
    }
  }

  function updateTelemetry(ram, disk, cpu = 14) {
    if (ram !== undefined) {
      gridRam.textContent = `${ram}%`;
    }
    if (disk !== undefined) {
      gridDisk.textContent = `${disk}%`;
    }
    if (cpu !== undefined) {
      cpuText.textContent = `${cpu}%`;
      gridCpu.textContent = `${cpu}%`;
      cpuProgress.style.width = `${cpu}%`;
    }
  }

  // --- Terminal Activity Log ---
  function addActivityRow(timeStr, text, level = "info") {
    const row = document.createElement("div");
    row.className = `activity-row ${level}`;
    row.innerHTML = `<span class="act-time">[${timeStr}]</span> <span class="act-text">${text}</span>`;
    activityFeed.appendChild(row);
    activityFeed.scrollTop = activityFeed.scrollHeight;
  }

  // --- Clipboard Helper & Visual Feedback ---
  function copyTextToClipboard(text, btnElement) {
    if (!text) return;
    const onSuccess = () => {
      if (btnElement) {
        const orig = btnElement.innerHTML;
        btnElement.classList.add("copied");
        btnElement.innerHTML = "✓ Copied!";
        setTimeout(() => {
          btnElement.classList.remove("copied");
          btnElement.innerHTML = orig;
        }, 1600);
      }
    };

    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(onSuccess).catch(() => {
        fallbackCopyText(text, onSuccess);
      });
    } else {
      fallbackCopyText(text, onSuccess);
    }
  }

  function fallbackCopyText(text, callback) {
    try {
      const textArea = document.createElement("textarea");
      textArea.value = text;
      textArea.style.position = "fixed";
      textArea.style.left = "-9999px";
      textArea.style.top = "-9999px";
      document.body.appendChild(textArea);
      textArea.focus();
      textArea.select();
      document.execCommand("copy");
      textArea.remove();
      if (callback) callback();
    } catch (err) {
      console.error("Clipboard copy failed:", err);
    }
  }

  window.copyCodeBlock = function(btn) {
    const codeEl = btn.closest(".chat-code-container").querySelector("pre code");
    if (codeEl) {
      copyTextToClipboard(codeEl.innerText, btn);
    }
  };

  // --- Lightweight Gemini Markdown Renderer ---
  function renderMarkdownToHtml(raw) {
    if (!raw) return "";

    // 1. Separate code blocks to protect them from inline parsing
    const codeBlocks = [];
    let processed = raw.replace(/```(\w*)\n([\s\S]*?)```/g, (match, lang, code) => {
      const idx = codeBlocks.length;
      const safeLang = lang || "code";
      const escapedCode = code
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");

      const blockHtml = `
        <div class="chat-code-container">
          <div class="chat-code-header">
            <span>${safeLang}</span>
            <button class="chat-code-copy-btn" onclick="copyCodeBlock(this)">Copy Code</button>
          </div>
          <pre><code>${escapedCode}</code></pre>
        </div>
      `;
      codeBlocks.push(blockHtml);
      return `__CODE_BLOCK_${idx}__`;
    });

    // 2. Escape HTML on text outside code blocks
    processed = processed
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

    // 3. Inline formatting
    // Inline code `code`
    processed = processed.replace(/`([^`]+)`/g, '<code class="inline-code">$1</code>');
    // Bold **text**
    processed = processed.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    // Headers ### Title
    processed = processed.replace(/^### (.*)$/gm, '<strong style="color: #00E5FF; display: block; margin: 6px 0 2px 0;">$1</strong>');
    processed = processed.replace(/^## (.*)$/gm, '<strong style="color: #00E5FF; font-size: 13.5px; display: block; margin: 8px 0 3px 0;">$1</strong>');
    // Bullet points
    processed = processed.replace(/^\s*[-*•]\s+(.*)$/gm, '<div style="padding-left: 10px; margin: 2px 0;">• $1</div>');
    // Line breaks
    processed = processed.replace(/\n\n+/g, '<div style="margin: 8px 0;"></div>');
    processed = processed.replace(/\n/g, '<br>');

    // 4. Reinsert code blocks
    codeBlocks.forEach((blockHtml, idx) => {
      processed = processed.replace(`__CODE_BLOCK_${idx}__`, blockHtml);
    });

    return processed;
  }

  // --- Chat Stream ---
  function appendChatMessage(role, text, tool = null) {
    if (!text) return;

    const placeholder = chatFeed.querySelector(".chat-placeholder");
    if (placeholder) placeholder.remove();

    const bubble = document.createElement("div");
    bubble.className = `chat-bubble ${role}`;

    // Header with role title and Copy button
    const header = document.createElement("div");
    header.className = "chat-bubble-header";

    const sender = document.createElement("span");
    sender.className = "chat-bubble-sender";
    sender.textContent = role === "assistant" ? "SPIDY" : "YOU";
    header.appendChild(sender);

    const copyBtn = document.createElement("button");
    copyBtn.className = "chat-copy-btn";
    copyBtn.innerHTML = "📋 Copy";
    copyBtn.title = "Copy message text";
    copyBtn.onclick = (e) => {
      e.stopPropagation();
      copyTextToClipboard(text, copyBtn);
    };
    header.appendChild(copyBtn);

    bubble.appendChild(header);

    // Body content (with markdown / code formatting)
    const contentDiv = document.createElement("div");
    contentDiv.className = "chat-bubble-content";
    contentDiv.innerHTML = renderMarkdownToHtml(text);
    bubble.appendChild(contentDiv);

    if (role === "assistant" && tool && tool !== "conversation") {
      const badge = document.createElement("div");
      badge.style.fontSize = "10px";
      badge.style.color = "#00E5FF";
      badge.style.marginTop = "6px";
      badge.style.fontFamily = "Consolas, monospace";
      badge.textContent = `[TOOL: ${tool}]`;
      bubble.appendChild(badge);
    }

    chatFeed.appendChild(bubble);
    chatFeed.scrollTop = chatFeed.scrollHeight;
  }

  // --- Speech Barge-In Interruption ---
  function interruptAssistant() {
    isSpeakingAssistant = false;
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({
        type: "interrupt",
        convo_mode: convoMode
      }));
    }
    setState("listening");
    reactorSubtitle.textContent = "Listening...";
    addActivityRow(new Date().toLocaleTimeString(), "Vocal Barge-In: Audio interrupted", "info");
  }

  function sendUserDirective(text, speak = true, isConvo = false) {
    const clean = text.trim();
    if (!clean || !ws || ws.readyState !== WebSocket.OPEN) return;

    // If assistant is talking, user sending a directive immediately interrupts
    if (isSpeakingAssistant || currentState === "speaking") {
      interruptAssistant();
    }

    ws.send(JSON.stringify({
      type: "user_message",
      text: clean,
      speak: voiceMuted ? false : speak,
      convo_mode: isConvo || convoMode
    }));

    userInput.value = "";
  }

  // --- Hardware Voice Listening (Driven by Python Speech Recognition) ---
  // Push-to-Talk Mic & Continuous Convo Mode send WebSocket directives to backend
  // which streams live audio from real physical microphone without WebView2 browser errors.
  // --- Confirmation Modal Handlers ---
  function openConfirmationModal(req) {
    currentConfirmationId = req.request_id;
    modalToolName.textContent = req.tool_name.toUpperCase().replace(/_/g, " ");
    modalRiskLevel.textContent = req.permission_level.toUpperCase();
    modalPromptText.textContent = req.message || "Do you authorize SPIDY to execute this directive?";

    setState("confirm");
    modal.classList.remove("hidden");
  }

  function closeConfirmationModal(approved) {
    modal.classList.add("hidden");
    setState("idle");

    if (currentConfirmationId && ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({
        type: "confirmation_response",
        request_id: currentConfirmationId,
        approved: approved
      }));
    }
    currentConfirmationId = null;
  }

  modalBtnApprove.addEventListener("click", () => closeConfirmationModal(true));
  modalBtnDeny.addEventListener("click", () => closeConfirmationModal(false));

  // --- Form & Action Buttons ---
  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    sendUserDirective(userInput.value);
  });

  // Push-to-Talk Mic Button (Hardware Mic via Python Backend)
  btnMic.addEventListener("click", () => {
    if (convoMode) {
      btnConvo.click();
      return;
    }
    const isActive = btnMic.classList.toggle("active");
    if (isActive) {
      setState("listening");
      reactorSubtitle.textContent = "Listening for directive...";
      addActivityRow(new Date().toLocaleTimeString(), "Push-to-Talk microphone active", "info");
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: "start_voice_listening", convo: false }));
      }
    } else {
      setState("idle");
      addActivityRow(new Date().toLocaleTimeString(), "Microphone standby", "info");
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: "stop_voice_listening" }));
      }
    }
  });

  // Continuous Conversation Mode Button (ChatGPT Voice Style via Hardware Mic)
  btnConvo.addEventListener("click", () => {
    convoMode = !convoMode;
    btnConvo.classList.toggle("active", convoMode);

    if (convoMode) {
      addActivityRow(new Date().toLocaleTimeString(), "Continuous Conversation Mode ACTIVATED (Microphone Linked & Interruptible)", "success");
      setState("listening");
      reactorSubtitle.textContent = "Conversation mode active - Speak naturally...";
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: "start_voice_listening", convo: true }));
      }
      // Greet user in voice if not already speaking
      if (!isSpeakingAssistant) {
        sendUserDirective("hello spidy, let's chat", true, true);
      }
    } else {
      addActivityRow(new Date().toLocaleTimeString(), "Conversation Mode DEACTIVATED", "info");
      setState("idle");
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: "stop_voice_listening" }));
      }
    }
  });

  // Audio Mute Toggle
  btnAudioToggle.addEventListener("click", () => {
    voiceMuted = !voiceMuted;
    btnAudioToggle.classList.toggle("active", voiceMuted);
    addActivityRow(new Date().toLocaleTimeString(), `Voice Audio ${voiceMuted ? "MUTED" : "UNMUTED"}`, "info");
  });

  // Vision Screen Inspect
  btnVisionScreen.addEventListener("click", () => {
    sendUserDirective("look at my screen and tell me what is open");
  });

  // Keyboard shortcut: Escape key immediately interrupts SPIDY
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (isSpeakingAssistant || currentState === "speaking") {
        interruptAssistant();
      }
    }
  });

  // Helper: HTML entity escaping
  function escapeHtml(str) {
    if (!str) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  // --- Live Weather & Environment Telemetry ---
  async function fetchLiveWeather() {
    try {
      const res = await fetch("/api/weather");
      if (!res.ok) return;
      const w = await res.json();

      const topTemp = document.getElementById("topbar-temp");
      const topCity = document.getElementById("topbar-city");
      const topIcon = document.getElementById("topbar-icon");
      const envTemp = document.getElementById("env-temp");
      const envCond = document.getElementById("env-condition");
      const envHumid = document.getElementById("env-humid");
      const envWind = document.getElementById("env-wind");
      const envFeels = document.getElementById("env-feels");

      if (topTemp) topTemp.textContent = `${w.temp_c}°C`;
      if (topCity) topCity.textContent = w.city;
      if (topIcon) topIcon.textContent = w.icon || "☁";
      if (envTemp) envTemp.textContent = `${w.temp_c}°C`;
      if (envCond) envCond.textContent = w.condition.toUpperCase();
      if (envHumid) envHumid.textContent = `${w.humidity}%`;
      if (envWind) envWind.textContent = `${w.wind_speed} m/s`;
      if (envFeels) envFeels.textContent = `${w.feels_like}°C`;
    } catch (err) {
      console.warn("[Weather Warning]:", err);
    }
  }

  const btnRefreshWeather = document.getElementById("btn-refresh-weather");
  if (btnRefreshWeather) {
    btnRefreshWeather.addEventListener("click", fetchLiveWeather);
  }

  // --- 1. Memory Cortex Inspector ---
  const modalMemory = document.getElementById("modal-memory");
  const memCardsFeed = document.getElementById("memory-cards-feed");
  const memCountBadge = document.getElementById("mem-count-badge");
  const formAddMemory = document.getElementById("form-add-memory");
  const inputMemText = document.getElementById("input-mem-text");
  const selectMemCat = document.getElementById("select-mem-cat");
  const inputSearchMem = document.getElementById("input-search-memory");
  let cachedMemories = [];

  async function openMemoryModal() {
    if (!modalMemory) return;
    modalMemory.classList.remove("hidden");
    await loadMemories();
  }

  async function loadMemories() {
    try {
      const res = await fetch("/api/memory");
      if (!res.ok) return;
      const data = await res.json();
      cachedMemories = data.memories || [];
      renderMemories(cachedMemories);
    } catch (err) {
      console.error("Failed to load memories", err);
    }
  }

  function renderMemories(memories) {
    if (!memCardsFeed) return;
    memCardsFeed.innerHTML = "";
    if (memCountBadge) memCountBadge.textContent = `${memories.length} FACT${memories.length === 1 ? '' : 'S'}`;

    if (!memories.length) {
      memCardsFeed.innerHTML = '<div class="feed-placeholder">No memories recorded yet. Teach SPIDY above!</div>';
      return;
    }

    memories.forEach(m => {
      const card = document.createElement("div");
      card.className = "memory-card";
      card.innerHTML = `
        <div class="card-main">
          <div class="card-header-row">
            <span class="mem-cat-badge">${(m.category || "GENERAL").toUpperCase()}</span>
            <span class="card-meta">ID: ${m.id || "MEM"}</span>
          </div>
          <div class="card-text">${escapeHtml(m.text)}</div>
        </div>
        <button class="card-delete-btn" data-del-mem="${m.id}" title="Purge Memory">&times;</button>
      `;
      memCardsFeed.appendChild(card);
    });

    memCardsFeed.querySelectorAll("[data-del-mem]").forEach(btn => {
      btn.addEventListener("click", async () => {
        const id = btn.getAttribute("data-del-mem");
        btn.disabled = true;
        try {
          const res = await fetch(`/api/memory/${id}`, { method: "DELETE" });
          if (res.ok) {
            addActivityRow(new Date().toLocaleTimeString(), `Purged memory fact [${id}]`, "info");
            await loadMemories();
          }
        } catch (err) {
          console.error("Failed to delete memory", err);
        }
      });
    });
  }

  if (formAddMemory) {
    formAddMemory.addEventListener("submit", async (e) => {
      e.preventDefault();
      const text = inputMemText.value.trim();
      const category = selectMemCat.value;
      if (!text) return;

      try {
        const res = await fetch("/api/memory", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text, category })
        });
        if (res.ok) {
          inputMemText.value = "";
          addActivityRow(new Date().toLocaleTimeString(), `Learned fact: "${text.slice(0, 24)}..."`, "success");
          await loadMemories();
        }
      } catch (err) {
        console.error("Failed to save memory", err);
      }
    });
  }

  if (inputSearchMem) {
    inputSearchMem.addEventListener("input", () => {
      const q = inputSearchMem.value.toLowerCase().trim();
      if (!q) {
        renderMemories(cachedMemories);
      } else {
        const filtered = cachedMemories.filter(m => 
          (m.text && m.text.toLowerCase().includes(q)) ||
          (m.category && m.category.toLowerCase().includes(q))
        );
        renderMemories(filtered);
      }
    });
  }

  // --- 2. Scheduler & Reminders Manager ---
  const modalSchedule = document.getElementById("modal-schedule");
  const schedCardsFeed = document.getElementById("schedule-cards-feed");
  const schedCountBadge = document.getElementById("sched-count-badge");
  const formAddSchedule = document.getElementById("form-add-schedule");
  const inputSchedText = document.getElementById("input-sched-text");
  const inputSchedDue = document.getElementById("input-sched-due");
  const selectSchedRecur = document.getElementById("select-sched-recur");
  let cachedReminders = [];

  async function openScheduleModal() {
    if (!modalSchedule) return;
    modalSchedule.classList.remove("hidden");
    await loadSchedule();
  }

  async function loadSchedule() {
    try {
      const res = await fetch("/api/schedule");
      if (!res.ok) return;
      const data = await res.json();
      cachedReminders = data.reminders || [];
      renderSchedule(cachedReminders);
    } catch (err) {
      console.error("Failed to load schedule", err);
    }
  }

  function renderSchedule(reminders) {
    if (!schedCardsFeed) return;
    schedCardsFeed.innerHTML = "";
    if (schedCountBadge) schedCountBadge.textContent = `${reminders.length} ACTIVE`;

    if (!reminders.length) {
      schedCardsFeed.innerHTML = '<div class="feed-placeholder">No active reminders. Add one above!</div>';
      return;
    }

    reminders.forEach(r => {
      const card = document.createElement("div");
      card.className = "schedule-card";
      const dueStr = r.due_str || (r.due_timestamp ? new Date(r.due_timestamp * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : "Soon");
      const recurBadge = r.recurring ? `<span class="mem-cat-badge">${r.recurring.toUpperCase()}</span>` : "";

      card.innerHTML = `
        <div class="card-main">
          <div class="card-header-row">
            <span class="sched-due-badge">${dueStr}</span>
            ${recurBadge}
            <span class="card-meta">ID: ${r.id}</span>
          </div>
          <div class="card-text">${escapeHtml(r.text)}</div>
        </div>
        <button class="card-delete-btn" data-del-sched="${r.id}" title="Cancel Reminder">&times;</button>
      `;
      schedCardsFeed.appendChild(card);
    });

    schedCardsFeed.querySelectorAll("[data-del-sched]").forEach(btn => {
      btn.addEventListener("click", async () => {
        const id = btn.getAttribute("data-del-sched");
        btn.disabled = true;
        try {
          const res = await fetch(`/api/schedule/${id}`, { method: "DELETE" });
          if (res.ok) {
            addActivityRow(new Date().toLocaleTimeString(), `Cancelled reminder [${id}]`, "info");
            await loadSchedule();
          }
        } catch (err) {
          console.error("Failed to delete reminder", err);
        }
      });
    });
  }

  if (formAddSchedule) {
    formAddSchedule.addEventListener("submit", async (e) => {
      e.preventDefault();
      const text = inputSchedText.value.trim();
      const due = inputSchedDue.value.trim();
      const recurring = selectSchedRecur.value || null;
      if (!text || !due) return;

      try {
        const res = await fetch("/api/schedule", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text, due, recurring })
        });
        if (res.ok) {
          inputSchedText.value = "";
          inputSchedDue.value = "";
          addActivityRow(new Date().toLocaleTimeString(), `Scheduled: "${text.slice(0, 24)}" for ${due}`, "success");
          await loadSchedule();
        }
      } catch (err) {
        console.error("Failed to add reminder", err);
      }
    });
  }

  // --- 3. Audit Log Explorer ---
  const modalAudit = document.getElementById("modal-audit");
  const auditCardsFeed = document.getElementById("audit-cards-feed");
  const auditCountBadge = document.getElementById("audit-count-badge");
  const inputSearchAudit = document.getElementById("input-search-audit");
  const btnRefreshAudit = document.getElementById("btn-refresh-audit");
  let cachedAuditEntries = [];

  async function openAuditModal() {
    if (!modalAudit) return;
    modalAudit.classList.remove("hidden");
    await loadAudit();
  }

  async function loadAudit() {
    try {
      const res = await fetch("/api/audit/full?limit=80");
      if (!res.ok) return;
      const data = await res.json();
      cachedAuditEntries = data.entries || [];
      renderAudit(cachedAuditEntries);
    } catch (err) {
      console.error("Failed to load audit logs", err);
    }
  }

  function renderAudit(entries) {
    if (!auditCardsFeed) return;
    auditCardsFeed.innerHTML = "";
    if (auditCountBadge) auditCountBadge.textContent = `${entries.length} EVENTS`;

    if (!entries.length) {
      auditCardsFeed.innerHTML = '<div class="feed-placeholder">No audit log entries recorded yet.</div>';
      return;
    }

    entries.forEach(e => {
      const card = document.createElement("div");
      card.className = "audit-card";
      const perm = (e.permission || "SAFE").toUpperCase();
      const permClass = perm.includes("HIGH") ? "HIGH_RISK" : (perm.includes("CONFIRM") ? "CONFIRM" : "SAFE");

      card.innerHTML = `
        <div class="card-main">
          <div class="card-header-row">
            <span class="audit-perm ${permClass}">${perm}</span>
            <span class="mem-cat-badge">${(e.tool || "SYSTEM").toUpperCase()}</span>
            <span class="card-meta">${e.timestamp || "RECENT"}</span>
          </div>
          <div class="card-text"><strong>${escapeHtml(e.command || "")}</strong></div>
          ${e.result ? `<div class="card-meta" style="color: #90A4AE;">Result: ${escapeHtml(e.result.slice(0, 110))}</div>` : ""}
        </div>
      `;
      auditCardsFeed.appendChild(card);
    });
  }

  if (inputSearchAudit) {
    inputSearchAudit.addEventListener("input", () => {
      const q = inputSearchAudit.value.toLowerCase().trim();
      if (!q) {
        renderAudit(cachedAuditEntries);
      } else {
        const filtered = cachedAuditEntries.filter(e => 
          (e.command && e.command.toLowerCase().includes(q)) ||
          (e.tool && e.tool.toLowerCase().includes(q)) ||
          (e.permission && e.permission.toLowerCase().includes(q))
        );
        renderAudit(filtered);
      }
    });
  }

  if (btnRefreshAudit) {
    btnRefreshAudit.addEventListener("click", loadAudit);
  }

  // --- 4. Settings & Voice Studio ---
  const modalSettings = document.getElementById("modal-settings");
  const sliderVoiceRate = document.getElementById("slider-voice-rate");
  const settingsRateVal = document.getElementById("settings-rate-val");
  const checkAutoStart = document.getElementById("check-auto-start");
  const btnSaveSettings = document.getElementById("btn-save-settings");
  const btnTopbarSettings = document.getElementById("btn-topbar-settings");
  let selectedPersonality = "spidy";

  async function openSettingsModal() {
    if (!modalSettings) return;
    modalSettings.classList.remove("hidden");
    await loadSettings();
  }

  async function loadSettings() {
    try {
      const res = await fetch("/api/settings");
      if (!res.ok) return;
      const s = await res.json();

      selectedPersonality = s.personality || "spidy";
      document.querySelectorAll(".p-card").forEach(card => {
        card.classList.toggle("active", card.getAttribute("data-personality") === selectedPersonality);
      });

      const rateNum = parseInt((s.rate || "+16%").replace(/[^0-9]/g, ""), 10) || 16;
      if (sliderVoiceRate) sliderVoiceRate.value = rateNum;
      if (settingsRateVal) settingsRateVal.textContent = `+${rateNum}%`;

      if (checkAutoStart) {
        checkAutoStart.checked = !!s.auto_start;
      }
    } catch (err) {
      console.error("Failed to load settings", err);
    }
  }

  document.querySelectorAll(".p-card").forEach(card => {
    card.addEventListener("click", () => {
      document.querySelectorAll(".p-card").forEach(c => c.classList.remove("active"));
      card.classList.add("active");
      selectedPersonality = card.getAttribute("data-personality");
    });
  });

  if (sliderVoiceRate) {
    sliderVoiceRate.addEventListener("input", () => {
      if (settingsRateVal) settingsRateVal.textContent = `+${sliderVoiceRate.value}%`;
    });
  }

  if (btnSaveSettings) {
    btnSaveSettings.addEventListener("click", async () => {
      btnSaveSettings.disabled = true;
      try {
        const rate = `+${sliderVoiceRate.value}%`;
        const auto_start = checkAutoStart ? checkAutoStart.checked : false;
        const res = await fetch("/api/settings", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ personality: selectedPersonality, rate, auto_start })
        });
        if (res.ok) {
          addActivityRow(new Date().toLocaleTimeString(), `Settings applied: Profile ${selectedPersonality.toUpperCase()} (${rate})`, "success");
          modalSettings.classList.add("hidden");
        }
      } catch (err) {
        console.error("Failed to save settings", err);
      } finally {
        btnSaveSettings.disabled = false;
      }
    });
  }

  if (btnTopbarSettings) {
    btnTopbarSettings.addEventListener("click", openSettingsModal);
  }

  // --- Modal Close Triggers ---
  document.querySelectorAll("[data-close]").forEach(btn => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-close");
      const targetModal = document.getElementById(targetId);
      if (targetModal) targetModal.classList.add("hidden");
    });
  });

  document.querySelectorAll(".modal-backdrop").forEach(backdrop => {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) {
        backdrop.classList.add("hidden");
      }
    });
  });

  // Dock Tabs
  document.querySelectorAll(".dock-tab").forEach(tab => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".dock-tab").forEach(t => t.classList.remove("active"));
      tab.classList.add("active");

      const action = tab.getAttribute("data-action");
      if (action === "briefing") sendUserDirective("good morning");
      else if (action === "weather") { fetchLiveWeather(); sendUserDirective("what's the weather"); }
      else if (action === "vision") sendUserDirective("look at my screen");
      else if (action === "uptime") sendUserDirective("system telemetry and uptime status");
      else if (action === "news") sendUserDirective("what is the latest tech news");
      else if (action === "notes" || action === "memory") openMemoryModal();
      else if (action === "schedule") openScheduleModal();
      else if (action === "focus") sendUserDirective("focus mode 25 minutes on Deep Work");
      else if (action === "telegram" || action === "inbox") sendUserDirective("check my email and messages");
      else if (action === "armor") sendUserDirective("lock workstation");
      else if (action === "logs") openAuditModal();
      else if (action === "settings") openSettingsModal();
      else if (action === "chat") { userInput.focus(); }
      else if (action === "system") sendUserDirective("system info");
    });
  });

  const btnLockArmor = document.getElementById("btn-lock-armor");
  if (btnLockArmor) {
    btnLockArmor.addEventListener("click", () => {
      sendUserDirective("lock workstation");
    });
  }

  document.getElementById("clear-activity-btn").addEventListener("click", () => {
    activityFeed.innerHTML = "";
    addActivityRow(new Date().toLocaleTimeString(), "Activity log buffer cleared", "info");
  });

  // --- Multi-Ring Arc Reactor Canvas Renderer ---
  function drawHologramReactor() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const cx = canvas.width / 2;
    const cy = canvas.height / 2;
    const t = animFrame * 0.05;

    const p = PALETTES[currentState] || PALETTES.idle;

    // Dynamic pulse
    let pulse = 0;
    if (currentState === "listening") pulse = Math.sin(t * 3.5) * 6;
    else if (currentState === "thinking") pulse = Math.sin(t * 2.2) * 4;
    else if (currentState === "speaking") pulse = Math.abs(Math.sin(t * 4.0)) * 7;
    else pulse = Math.sin(t * 1.0) * 2.5;

    // 1. Outer Hologram Guide Circle
    ctx.beginPath();
    ctx.arc(cx, cy, 160 + pulse * 0.5, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(0, 229, 255, 0.12)";
    ctx.lineWidth = 1;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(cx, cy, 175, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(0, 229, 255, 0.08)";
    ctx.lineWidth = 1;
    ctx.stroke();

    // Telemetry percentage labels on outer ring (from screenshot: 30% left, 21% right)
    ctx.font = "9px Consolas, monospace";
    ctx.fillStyle = "rgba(0, 229, 255, 0.65)";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("30%", cx - 146, cy);
    ctx.fillText("21%", cx + 146, cy);

    // Dotted intermediate orbital circle
    ctx.beginPath();
    ctx.setLineDash([3, 6]);
    ctx.arc(cx, cy, 112, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(0, 229, 255, 0.2)";
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.setLineDash([]);

    // 2. Outer Rotating Ticks Ring
    const numTicks = 36;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(t * 0.15);
    for (let i = 0; i < numTicks; i++) {
      ctx.beginPath();
      ctx.rotate((2 * Math.PI) / numTicks);
      ctx.moveTo(148, 0);
      ctx.lineTo(i % 3 === 0 ? 156 : 152, 0);
      ctx.strokeStyle = i % 3 === 0 ? p.glow : "rgba(0, 229, 255, 0.25)";
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }
    ctx.restore();

    // 3. Middle Segmented Reactor Ring
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(-t * 0.3);
    const numSegments = 6;
    for (let i = 0; i < numSegments; i++) {
      ctx.beginPath();
      const a = i * ((2 * Math.PI) / numSegments);
      ctx.arc(0, 0, 126, a, a + 0.6);
      ctx.strokeStyle = p.ring;
      ctx.lineWidth = 3;
      ctx.stroke();
    }
    ctx.restore();

    // 4. Inner Concentric Energy Ring
    ctx.beginPath();
    ctx.arc(cx, cy, 96 + pulse, 0, Math.PI * 2);
    ctx.strokeStyle = p.glow;
    ctx.lineWidth = 2;
    ctx.shadowBlur = 16;
    ctx.shadowColor = p.glow;
    ctx.stroke();
    ctx.shadowBlur = 0;

    // 5. Radar Sweep Line (Holographic scanner)
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(t * 0.8);
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(96 + pulse, 0);
    ctx.strokeStyle = "rgba(0, 229, 255, 0.4)";
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.restore();

    // 6. Glowing Reactor Core
    const coreR = Math.max(12, 38 + pulse);
    const grad = ctx.createRadialGradient(cx, cy, 4, cx, cy, coreR);
    grad.addColorStop(0, p.core);
    grad.addColorStop(0.6, p.glow);
    grad.addColorStop(1, "transparent");

    ctx.beginPath();
    ctx.arc(cx, cy, coreR, 0, Math.PI * 2);
    ctx.fillStyle = grad;
    ctx.fill();

    animFrame++;
    requestAnimationFrame(drawHologramReactor);
  }

  // Init
  drawHologramReactor();
  connectWebSocket();
  fetchLiveWeather();
  setInterval(fetchLiveWeather, 60000);
})();

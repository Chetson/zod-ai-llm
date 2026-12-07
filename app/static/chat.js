(() => {
  "use strict";

  const els = {
    chatScroll: document.getElementById("chat-scroll"),
    messages: document.getElementById("messages"),
    welcome: document.getElementById("welcome"),
    input: document.getElementById("input"),
    composer: document.getElementById("composer"),
    send: document.getElementById("send-button"),
    stop: document.getElementById("stop-button"),
    trace: document.getElementById("trace"),
    traceEmpty: document.getElementById("trace-empty"),
    traceStatus: document.getElementById("trace-status"),
    liveThought: document.getElementById("live-thought"),
    liveThoughtLabel: document.getElementById("live-thought-label"),
    liveThoughtText: document.getElementById("live-thought-text"),
    sessionTitle: document.getElementById("session-title"),
    newChat: document.getElementById("new-chat"),
    banner: document.getElementById("banner"),
    chips: document.getElementById("model-chips"),
    settingsButton: document.getElementById("settings-button"),
    settingsDialog: document.getElementById("settings-dialog"),
    apiKeyInput: document.getElementById("api-key-input"),
    saveKey: document.getElementById("save-key"),
  };

  const state = {
    messages: [],
    streaming: false,
    controller: null,
    configured: true,
    chunks: 0,
    assistantText: "",
    sources: [],
    evaluation: null,
    liveThoughtPhase: "",
    liveThoughtText: "",
    sessionTitle: "Новый диалог",
  };

  const STORAGE_KEY = "zod-kb-api-key";
  const SESSION_KEY = "zod-kb-session-id";

  const newSessionId = () =>
    window.crypto?.randomUUID?.() ||
    `session-${Date.now()}-${Math.random().toString(16).slice(2)}`;

  if (!state.sessionId) {
    const fromUrl = new URLSearchParams(window.location.search).get("session");
    const stored = localStorage.getItem(SESSION_KEY);
    state.sessionId = fromUrl || stored || null;
    if (state.sessionId) localStorage.setItem(SESSION_KEY, state.sessionId);
  }

  const authHeader = () => {
    const key = localStorage.getItem(STORAGE_KEY);
    return key ? { "X-API-Key": key } : {};
  };

  const escapeHtml = (value) =>
    String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");

  function renderMarkdownFallback(text) {
    const escaped = escapeHtml(text);
    return escaped
      .replace(/```(\w*)\n([\s\S]*?)```/g, (_m, lang, code) => {
        return `<pre><code class="language-${escapeHtml(lang)}">${code}</code></pre>`;
      })
      .replace(/`([^`\n]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/^### (.+)$/gm, "<h3>$1</h3>")
      .replace(/^## (.+)$/gm, "<h2>$1</h2>")
      .replace(/^# (.+)$/gm, "<h1>$1</h1>")
      .replace(/^> (.+)$/gm, "<blockquote>$1</blockquote>")
      .replace(/\n/g, "<br />");
  }

  function renderMarkdown(text) {
    if (window.marked && window.DOMPurify) {
      window.marked.setOptions({ gfm: true, breaks: true });
      return window.DOMPurify.sanitize(window.marked.parse(text), {
        ADD_ATTR: ["target", "rel"],
      });
    }
    return renderMarkdownFallback(text);
  }

  function highlightCode(root) {
    if (!window.hljs || !root) return;
    root.querySelectorAll("pre code").forEach((block) => {
      if (block.dataset.highlighted === "yes") return;
      const languageClass = Array.from(block.classList).find((className) =>
        className.startsWith("language-"),
      );
      if (!languageClass) return;
      const language = languageClass.slice("language-".length);
      try {
        window.hljs.highlightElement(block);
        const pre = block.closest("pre");
        if (pre && language) pre.dataset.language = language;
      } catch {
        // если язык не поддерживается — оставляем блок как есть
      }
    });
  }

  function nearBottom(element) {
    return element.scrollHeight - element.scrollTop - element.clientHeight < 120;
  }

  function scrollChat() {
    els.chatScroll.scrollTop = els.chatScroll.scrollHeight;
  }

  function scrollTrace() {
    els.trace.scrollTop = els.trace.scrollHeight;
  }

  function setStatus(text, kind = "idle") {
    els.traceStatus.textContent = text;
    els.traceStatus.className = `status-pill ${kind}`;
  }

  function showBanner(text) {
    els.banner.textContent = text;
    els.banner.classList.toggle("hidden", !text);
  }

  function addMessage(role, text = "", scroll = true) {
    const wrapper = document.createElement("div");
    wrapper.className = `msg ${role}`;

    const avatar = document.createElement("div");
    avatar.className = "msg-avatar";
    avatar.textContent = role === "user" ? "Я" : "Z";

    const body = document.createElement("div");
    body.className = "msg-body";

    const label = document.createElement("p");
    label.className = "msg-role";
    label.textContent = role === "user" ? "Вы" : "Zod Assistant";

    const bubble = document.createElement("div");
    bubble.className = "bubble";

    if (role === "assistant" && text) {
      bubble.classList.add("markdown", "answer");
      bubble.innerHTML = renderMarkdown(text);
    } else if (role === "user") {
      bubble.textContent = text;
    }

    body.append(label, bubble);
    wrapper.append(avatar, body);
    els.messages.append(wrapper);
    if (scroll) scrollChat();
    return bubble;
  }

  function renderStoredSources(bubble, sources) {
    if (!Array.isArray(sources) || !sources.length) return;
    const body = bubble.closest(".msg-body");
    if (!body || body.querySelector(".msg-sources")) return;
    const wrap = document.createElement("div");
    wrap.className = "msg-sources";
    sources.slice(0, 4).forEach((source) => {
      const link = document.createElement("a");
      link.href = source.source || "#";
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = source.title || "Источник";
      link.title = source.section || source.document_path || "";
      wrap.append(link);
    });
    body.append(wrap);
  }

  function updateSessionUi() {
    if (els.sessionTitle) {
      els.sessionTitle.textContent = state.sessionTitle || "Новый диалог";
      els.sessionTitle.title = state.sessionId || "";
    }
  }

  function saveSession(sessionId, title) {
    if (sessionId) state.sessionId = sessionId;
    if (title) state.sessionTitle = title;
    localStorage.setItem(SESSION_KEY, state.sessionId);
    updateSessionUi();
    try {
      const url = new URL(window.location.href);
      url.searchParams.set("session", state.sessionId);
      window.history.replaceState({}, "", url);
    } catch {
      // ignore
    }
  }

  async function loadSession() {
    if (!state.sessionId) return;
    try {
      const response = await fetch(
        `/api/chat/session/${encodeURIComponent(state.sessionId)}`,
        { headers: authHeader() },
      );
      if (response.status === 404) {
        const stale = state.sessionId;
        state.sessionId = null;
        localStorage.removeItem(SESSION_KEY);
        try {
          const url = new URL(window.location.href);
          if (url.searchParams.get("session") === stale) {
            url.searchParams.delete("session");
            window.history.replaceState({}, "", url);
          }
        } catch {
          // ignore
        }
        return;
      }
      if (response.status === 401) {
        showBanner("API требует ключ. Откройте настройки и укажите X-API-Key.");
        return;
      }
      if (!response.ok) return;
      const session = await response.json();
      saveSession(session.session_id, session.title);
      if (!session.messages?.length) return;

      els.welcome?.classList.add("hidden");
      els.messages.innerHTML = "";
      state.messages = [];
      session.messages.forEach((message) => {
        if (message.role === "user") {
          addMessage("user", message.content, false);
        } else {
          const bubble = addMessage("assistant", "", false);
          bubble.classList.add("markdown", "answer");
          bubble.innerHTML = renderMarkdown(message.content || "");
          if (message.evaluation) renderEval(bubble, message.evaluation);
          renderStoredSources(bubble, message.sources || []);
          highlightCode(bubble);
        }
        state.messages.push(message);
      });
      scrollChat();
    } catch (error) {
      console.warn("session restore failed", error);
    }
  }

  function resetChat() {
    if (state.streaming) state.controller?.abort();
    const oldSession = state.sessionId;
    if (oldSession) {
      fetch(`/api/chat/session/${encodeURIComponent(oldSession)}`, {
        method: "DELETE",
        headers: authHeader(),
      }).catch(() => {});
    }
    state.sessionId = newSessionId();
    state.sessionTitle = "Новый диалог";
    state.messages = [];
    state.assistantText = "";
    state.sources = [];
    state.evaluation = null;
    saveSession(state.sessionId, state.sessionTitle);
    els.messages.innerHTML = "";
    els.welcome?.classList.remove("hidden");
    els.trace.innerHTML =
      '<div class="trace-empty">Здесь появятся шаги агента, размышления моделей и найденные источники.</div>';
    resetLiveThought();
    setStatus("ожидание", "idle");
    els.input.value = "";
    els.input.focus();
  }

  function setTyping(bubble) {
    bubble.innerHTML =
      '<span class="typing"><span></span><span></span><span></span></span>';
  }

  function newTurnTrace() {
    els.traceEmpty?.classList.add("hidden");
    const turn = document.createElement("div");
    turn.className = "trace-turn";
    els.trace.append(turn);
    scrollTrace();
    return turn;
  }

  function traceItem(turn, kind, label, title, bodyText) {
    const item = document.createElement("div");
    item.className = `trace-item ${kind}`;

    const upper = document.createElement("span");
    upper.className = "trace-label";
    upper.textContent = label;
    item.append(upper);

    if (title) {
      const strong = document.createElement("div");
      strong.className = "trace-title";
      strong.textContent = title;
      item.append(strong);
    }
    if (bodyText) {
      const body = document.createElement("p");
      body.className = "trace-body";
      body.textContent = bodyText;
      item.append(body);
    }

    turn.append(item);
    scrollTrace();
    return item;
  }

  function updateLiveThought(phase, delta) {
    if (!els.liveThought || !els.liveThoughtText) return;
    if (phase !== state.liveThoughtPhase) {
      state.liveThoughtPhase = phase;
      state.liveThoughtText = "";
      els.liveThoughtLabel.textContent =
        phase === "editor"
          ? "Размышления редактора"
          : "Размышления ведущей модели";
    }
    state.liveThoughtText += delta || "";
    els.liveThought.classList.remove("hidden");
    els.liveThoughtText.textContent = state.liveThoughtText;
    els.liveThought.scrollTop = els.liveThought.scrollHeight;
  }

  function resetLiveThought() {
    state.liveThoughtPhase = "";
    state.liveThoughtText = "";
    if (els.liveThoughtText) els.liveThoughtText.textContent = "";
    if (els.liveThought) els.liveThought.classList.add("hidden");
  }

  function draftBlock(turn) {
    const item = traceItem(
      turn,
      "status",
      "Черновик исследования",
      "Что нашла ведущая модель",
    );
    const pre = document.createElement("pre");
    pre.className = "trace-draft-text";
    item.append(pre);
    return pre;
  }

  function addSourceList(turn, sources) {
    if (!sources.length) return;
    const shown = sources.slice(0, 8);
    const item = traceItem(
      turn,
      "result",
      "Источники",
      `${sources.length} фрагмент(ов)` + (sources.length > shown.length ? " · показаны первые 8" : ""),
    );
    const list = document.createElement("div");
    list.className = "source-list";
    shown.forEach((source, index) => {
      const link = document.createElement("a");
      link.className = "source-link";
      link.href = source.source || "#";
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.innerHTML = `${index + 1}. ${escapeHtml(source.title || "Документ")} · ${escapeHtml(
        source.section || "",
      )}<small>${escapeHtml(source.document_path || "")}${
        source.similarity != null ? ` · ${Number(source.similarity).toFixed(3)}` : ""
      }</small>`;
      list.append(link);
    });
    item.append(list);
    scrollTrace();
  }

  function renderEval(bubble, evaluation) {
    if (!evaluation) return;
    const body = bubble.closest(".msg-body");
    if (!body) return;

    body.querySelector(".eval-note")?.remove();
    const note = document.createElement("div");
    const checked = evaluation.checked !== false;
    const passed = evaluation.passed === true;
    note.className = `eval-note ${checked ? (passed ? "pass" : "fail") : "skip"}`;

    const head = document.createElement("div");
    head.className = "eval-head";
    let title;
    if (!checked) title = "Проверка недоступна";
    else if (passed) title = "Проверено по базе знаний";
    else title = "Проверка не пройдена";
    const confidence =
      evaluation.confidence != null
        ? ` · ${Math.round(Number(evaluation.confidence) * 100)}%`
        : "";
    head.textContent = `${checked ? (passed ? "✓" : "⚠") : "?"} ${title}${confidence}`;
    note.append(head);

    const claims = Array.isArray(evaluation.unsupported_claims)
      ? evaluation.unsupported_claims
      : [];
    if (evaluation.reason || claims.length || evaluation.error) {
      const details = document.createElement("details");
      const summary = document.createElement("summary");
      summary.textContent = "Подробнее";
      details.append(summary);

      if (evaluation.reason) {
        const p = document.createElement("p");
        p.textContent = evaluation.reason;
        details.append(p);
      }
      if (evaluation.error) {
        const p = document.createElement("p");
        p.textContent = evaluation.error;
        details.append(p);
      }
      if (claims.length) {
        const list = document.createElement("ul");
        claims.forEach((claim) => {
          const li = document.createElement("li");
          li.textContent = claim;
          list.append(li);
        });
        details.append(list);
      }
      note.append(details);
    }
    body.append(note);
  }

  async function consumeSse(stream, turn, bubble) {
    const reader = stream.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";
    let draftEl = null;
    let answerStarted = false;
    let answerRaf = 0;

    const flushAnswer = () => {
      answerRaf = 0;
      bubble.classList.add("markdown", "answer");
      bubble.innerHTML = renderMarkdown(state.assistantText);
      if (nearBottom(els.chatScroll)) scrollChat();
    };

    const handle = (name, data) => {
      switch (name) {
        case "session": {
          saveSession(data.session_id, data.title);
          break;
        }
        case "status": {
          setStatus(data.message || "работаю", "working");
          traceItem(turn, "status", "Шаг", data.message || "");
          break;
        }
        case "thought": {
          updateLiveThought(data.phase, data.delta || "");
          break;
        }
        case "draft": {
          if (!draftEl) draftEl = draftBlock(turn);
          draftEl.textContent += data.delta || "";
          scrollTrace();
          break;
        }
        case "tool_call": {
          const args = JSON.stringify(data.args || {}, null, 2);
          const item = traceItem(
            turn,
            "tool",
            "Вызов инструмента",
            data.name || "tool",
          );
          const pre = document.createElement("pre");
          pre.textContent = args;
          item.append(pre);
          break;
        }
        case "tool_result": {
          const title = data.ok
            ? `Найдено фрагментов: ${data.count}`
            : `Ошибка: ${data.error || "неизвестно"}`;
          const item = traceItem(turn, data.ok ? "result" : "error", "Результат", title);
          if (data.items?.length) {
            const names = data.items
              .slice(0, 5)
              .map((item) => `${item.title} · ${item.section}`)
              .join("\n");
            const pre = document.createElement("pre");
            pre.textContent = names;
            item.append(pre);
          }
          break;
        }
        case "research": {
          if (!draftEl) draftEl = draftBlock(turn);
          if (data.text) draftEl.textContent = data.text;
          state.sources = data.sources || [];
          break;
        }
        case "sources": {
          state.sources = data.items || [];
          addSourceList(turn, data.items || []);
          break;
        }
        case "answer": {
          if (!answerStarted) {
            answerStarted = true;
            bubble.classList.remove("typing");
          }
          state.assistantText += data.delta || "";
          if (!answerRaf) answerRaf = requestAnimationFrame(flushAnswer);
          break;
        }
        case "eval": {
          state.evaluation = data;
          const checked = data.checked !== false;
          const passed = data.passed === true;
          const title = !checked
            ? "Проверка недоступна"
            : passed
              ? "Ответ подтверждён базой"
              : "Возможны неподтверждённые факты";
          const item = traceItem(
            turn,
            checked && passed ? "result" : "error",
            "Eval",
            title,
            data.reason || data.error || "",
          );
          const claims = Array.isArray(data.unsupported_claims)
            ? data.unsupported_claims
            : [];
          if (claims.length) {
            const pre = document.createElement("pre");
            pre.textContent = claims.map((claim) => `• ${claim}`).join("\n");
            item.append(pre);
          }
          renderEval(bubble, data);
          break;
        }
        case "done": {
          if (answerRaf) {
            cancelAnimationFrame(answerRaf);
            flushAnswer();
          }
          highlightCode(bubble);
          setStatus(
            `готово · ${(Number(data.elapsed_ms || 0) / 1000).toFixed(1)} с`,
            "done",
          );
          if (data.session_id) saveSession(data.session_id);
          const usage = data.usage || {};
          const usageText =
            usage.total_tokens != null
              ? `токенов: ${usage.total_tokens}`
              : `${(Number(data.elapsed_ms || 0) / 1000).toFixed(1)} с`;
          traceItem(turn, "result", "Готово", usageText);
          if (data.evaluation) {
            state.evaluation = data.evaluation;
            renderEval(bubble, data.evaluation);
          }
          if (data.sources?.length) {
            state.sources = data.sources;
            renderStoredSources(bubble, data.sources);
          }
          if (!state.assistantText && data.sources?.length) {
            addSourceList(turn, data.sources);
          }
          break;
        }
        case "error": {
          setStatus("ошибка", "error");
          throw new Error(data.message || "Неизвестная ошибка");
        }
        default:
          break;
      }
    };

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      let boundary = buffer.indexOf("\n\n");
      while (boundary >= 0) {
        const raw = buffer.slice(0, boundary);
        buffer = buffer.slice(boundary + 2);
        boundary = buffer.indexOf("\n\n");

        let eventName = "message";
        const dataLines = [];
        for (const line of raw.split("\n")) {
          if (line.startsWith("event:")) eventName = line.slice(6).trim();
          else if (line.startsWith("data:")) dataLines.push(line.slice(5).trimStart());
        }
        if (!dataLines.length) continue;
        let data;
        try {
          data = JSON.parse(dataLines.join("\n"));
        } catch {
          continue;
        }
        handle(eventName, data);
      }
    }

    if (answerRaf) {
      cancelAnimationFrame(answerRaf);
      flushAnswer();
    }
    highlightCode(bubble);
  }

  function setStreaming(value) {
    state.streaming = value;
    els.stop.classList.toggle("hidden", !value);
    els.send.classList.toggle("hidden", value);
    els.send.disabled = value || !state.configured || state.chunks === 0;
    els.input.disabled = value;
  }

  async function sendMessage(rawText) {
    const text = String(rawText || "").trim();
    if (!text || state.streaming) return;
    if (!state.configured) {
      showBanner("LLM не настроен: добавьте OPENCODE_API_KEY в .env и пересоздайте API.");
      return;
    }
    if (state.chunks === 0) {
      showBanner("База знаний пуста. Выполните make index, затем обновите страницу.");
      return;
    }

    els.welcome?.classList.add("hidden");
    els.input.value = "";
    els.input.style.height = "auto";
    addMessage("user", text);
    state.messages.push({ role: "user", content: text });

    const bubble = addMessage("assistant", "");
    bubble.classList.add("typing");
    setTyping(bubble);

    const turn = newTurnTrace();
    resetLiveThought();
    state.assistantText = "";
    state.sources = [];
    state.evaluation = null;
    state.controller = new AbortController();
    setStreaming(true);
    setStatus("запуск", "working");

    try {
      const sessionId = state.sessionId || newSessionId();
      if (!state.sessionId) saveSession(sessionId);
      const response = await fetch("/api/chat/stream", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...authHeader(),
        },
        body: JSON.stringify({ session_id: sessionId, message: text }),
        signal: state.controller.signal,
      });

      const responseSession = response.headers.get("X-Session-ID");
      if (responseSession) saveSession(responseSession);

      if (!response.ok) {
        let detail = `HTTP ${response.status}`;
        try {
          const payload = await response.json();
          detail = payload.detail || detail;
        } catch {
          // ignore
        }
        throw new Error(detail);
      }

      await consumeSse(response.body, turn, bubble);
      if (!state.assistantText) {
        throw new Error("Модель не вернула текст ответа.");
      }
      state.messages.push({
        role: "assistant",
        content: state.assistantText,
        sources: state.sources,
        evaluation: state.evaluation,
      });
    } catch (error) {
      if (error.name === "AbortError") {
        setStatus("остановлено", "idle");
        highlightCode(bubble);
        if (state.assistantText) {
          state.messages.push({
            role: "assistant",
            content: state.assistantText,
            sources: state.sources,
            evaluation: state.evaluation,
          });
        }
      } else {
        setStatus("ошибка", "error");
        bubble.classList.remove("typing");
        bubble.classList.add("error");
        bubble.textContent = error.message || String(error);
        traceItem(turn, "error", "Ошибка", error.message || String(error));
      }
    } finally {
      state.controller = null;
      setStreaming(false);
      els.input.focus();
    }
  }

  async function loadConfig() {
    try {
      const response = await fetch("/api/chat/config", { headers: authHeader() });
      if (response.status === 401) {
        showBanner("API требует ключ. Откройте настройки и укажите X-API-Key.");
        state.configured = false;
        return;
      }
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const config = await response.json();
      state.configured = !!config.configured;
      state.chunks = Number(config.chunks || 0);

      if (els.chips) {
        els.chips.innerHTML = `
          <span class="chip"><i></i> ведущая: ${escapeHtml(config.lead_model || "—")}</span>
          <span class="chip"><i></i> редактор: ${escapeHtml(config.formatter_model || "—")}</span>
          <span class="chip"><i></i> eval: ${escapeHtml(
            config.eval_enabled ? config.eval_model || "—" : "выкл",
          )}</span>
        `;
      }

      if (!config.configured) {
        showBanner("LLM не настроен: добавьте OPENCODE_API_KEY в .env и пересоздайте API.");
      } else if (!state.chunks) {
        showBanner("База знаний пуста: выполните make index, затем обновите страницу.");
      } else {
        showBanner("");
      }
    } catch (error) {
      showBanner(`Не удалось получить настройки: ${error.message}`);
    } finally {
      els.send.disabled = !state.configured || state.chunks === 0;
    }
  }

  els.composer.addEventListener("submit", (event) => {
    event.preventDefault();
    sendMessage(els.input.value);
  });

  els.stop.addEventListener("click", () => {
    state.controller?.abort();
  });

  els.input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendMessage(els.input.value);
    }
  });

  els.input.addEventListener("input", () => {
    els.input.style.height = "auto";
    els.input.style.height = `${Math.min(els.input.scrollHeight, 160)}px`;
  });

  document.querySelectorAll(".suggestion").forEach((button) => {
    button.addEventListener("click", () => sendMessage(button.dataset.prompt || ""));
  });

  els.settingsButton.addEventListener("click", () => {
    els.apiKeyInput.value = localStorage.getItem(STORAGE_KEY) || "";
    els.settingsDialog.returnValue = "";
    els.settingsDialog.showModal();
  });

  els.newChat.addEventListener("click", resetChat);

  els.settingsDialog.addEventListener("close", () => {
    if (els.settingsDialog.returnValue !== "save") return;
    const key = els.apiKeyInput.value.trim();
    if (key) localStorage.setItem(STORAGE_KEY, key);
    else localStorage.removeItem(STORAGE_KEY);
    loadConfig();
    loadSession();
  });

  updateSessionUi();
  loadConfig();
  loadSession();
})();

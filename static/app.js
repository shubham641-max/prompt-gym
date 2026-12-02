"use strict";

/* Prompt Gym — front-end logic (no build step). */

const STORAGE_KEY = "promptgym.chats.v1";
const ACTIVE_KEY = "promptgym.active.v1";
const MODE_KEY = "promptgym.mode.v1";
const MAX_INPUT = 20000;

const ICONS = {
  chat: '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 6.5h14a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H9l-4 3v-3a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>',
  trash: '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M4 7h16M9 7V5h6v2M7 7l1 13h8l1-13M10 11v6M14 11v6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  copy: '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2" stroke="currentColor" stroke-width="1.6"/><path d="M15 5.5A2.5 2.5 0 0 0 12.5 3H6a2 2 0 0 0-2 2v8.5A2.5 2.5 0 0 0 6.5 16" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>',
  score: '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle cx="12" cy="12" r="8.5" stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="12" r="4.5" stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/></svg>',
  improve: '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 3l1.7 5.3L19 10l-5.3 1.7L12 17l-1.7-5.3L5 10l5.3-1.7L12 3Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15Z" fill="currentColor"/></svg>',
  run: '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M8 5.5v13l10-6.5L8 5.5Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>',
  edit: '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M4 20h4l10.5-10.5a2.1 2.1 0 0 0-3-3L5 17v3Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M13.5 6.5l3 3" stroke="currentColor" stroke-width="1.6"/></svg>',
};

const els = {
  sidebar: document.getElementById("sidebar"),
  scrim: document.getElementById("scrim"),
  menuBtn: document.getElementById("menuBtn"),
  newChatBtn: document.getElementById("newChatBtn"),
  chatList: document.getElementById("chatList"),
  chatCount: document.getElementById("chatCount"),
  chatTitle: document.getElementById("chatTitle"),
  chatSubtitle: document.getElementById("chatSubtitle"),
  modelBadge: document.getElementById("modelBadge"),
  modelBadgeText: document.getElementById("modelBadgeText"),
  modelStatus: document.getElementById("modelStatus"),
  modelText: document.getElementById("modelText"),
  shareBtn: document.getElementById("shareBtn"),
  setupBanner: document.getElementById("setupBanner"),
  conversation: document.getElementById("conversation"),
  emptyState: document.getElementById("emptyState"),
  suggestions: document.getElementById("suggestions"),
  messages: document.getElementById("messages"),
  composer: document.getElementById("composer"),
  input: document.getElementById("promptInput"),
  modeBuildBtn: document.getElementById("modeBuildBtn"),
  modeAnswerBtn: document.getElementById("modeAnswerBtn"),
  runBtn: document.getElementById("runBtn"),
  runLabel: document.querySelector(".run-label"),
  charCount: document.getElementById("charCount"),
  errorStrip: document.getElementById("errorStrip"),
  errorText: document.getElementById("errorText"),
  dismissError: document.getElementById("dismissError"),
  scoreDialog: document.getElementById("scoreDialog"),
  scoreBody: document.getElementById("scoreBody"),
  closeScore: document.getElementById("closeScore"),
  improveDialog: document.getElementById("improveDialog"),
  improveBody: document.getElementById("improveBody"),
  closeImprove: document.getElementById("closeImprove"),
  toast: document.getElementById("toast"),
};

const state = {
  chats: [],
  activeId: null,
  config: { hasKey: false, model: "Gemini", publicUrl: "" },
  mode: storageGet(MODE_KEY, "build") === "answer" ? "answer" : "build",
  busy: false,
  scoreTarget: "",
  improveTarget: "",
  toastTimer: null,
};

/* --------------------------------------------------------------- Utilities */
function uid() {
  if (window.crypto && typeof window.crypto.randomUUID === "function") {
    return window.crypto.randomUUID();
  }
  return "id-" + Date.now() + "-" + Math.random().toString(16).slice(2);
}

function escapeHTML(value) {
  return String(value).replace(/[&<>"']/g, (ch) => {
    switch (ch) {
      case "&": return "&amp;";
      case "<": return "&lt;";
      case ">": return "&gt;";
      case '"': return "&quot;";
      default: return "&#39;";
    }
  });
}

function clampScore(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) return 0;
  return Math.max(0, Math.min(10, Math.round(number)));
}

function formatTime(timestamp) {
  try {
    return new Date(timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  } catch {
    return "";
  }
}

function relativeTime(timestamp) {
  const diff = Date.now() - Number(timestamp || 0);
  if (diff < 60000) return "just now";
  if (diff < 3600000) return Math.floor(diff / 60000) + "m ago";
  if (diff < 86400000) return Math.floor(diff / 3600000) + "h ago";
  try {
    return new Date(timestamp).toLocaleDateString([], { month: "short", day: "numeric" });
  } catch {
    return "";
  }
}

function plural(count, word) {
  return count + " " + word + (count === 1 ? "" : "s");
}

function storageGet(key, fallback) {
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function storageSet(key, value) {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch {
    return false;
  }
}

function activeStorageGet() {
  try {
    return window.localStorage.getItem(ACTIVE_KEY);
  } catch {
    return null;
  }
}

function activeStorageSet(id) {
  try {
    if (id) window.localStorage.setItem(ACTIVE_KEY, id);
    else window.localStorage.removeItem(ACTIVE_KEY);
  } catch {
    /* ignore */
  }
}

/* ------------------------------------------------------------- Chat state */
function normalizeChat(raw) {
  if (!raw || typeof raw !== "object") return null;
  const messages = Array.isArray(raw.messages)
    ? raw.messages
        .filter(
          (m) =>
            m &&
            typeof m === "object" &&
            (m.role === "user" || m.role === "assistant") &&
            typeof m.content === "string" &&
            m.content.trim()
        )
        .map((m) => ({
          id: typeof m.id === "string" && m.id ? m.id : uid(),
          role: m.role,
          content: String(m.content),
          createdAt: Number(m.createdAt) || Date.now(),
        }))
    : [];
  return {
    id: typeof raw.id === "string" && raw.id ? raw.id : uid(),
    title:
      typeof raw.title === "string" && raw.title.trim()
        ? raw.title.trim().slice(0, 120)
        : "New chat",
    createdAt: Number(raw.createdAt) || Date.now(),
    updatedAt: Number(raw.updatedAt) || Date.now(),
    messages,
  };
}

function loadChats() {
  const stored = storageGet(STORAGE_KEY, []);
  const chats = Array.isArray(stored) ? stored.map(normalizeChat).filter(Boolean) : [];
  state.chats = chats.filter((chat) => chat.messages.length > 0);
  const active = activeStorageGet();
  state.activeId = state.chats.some((chat) => chat.id === active)
    ? active
    : state.chats.length
    ? sortedChats()[0].id
    : null;
}

function sortedChats() {
  return [...state.chats].sort((a, b) => b.updatedAt - a.updatedAt);
}

function getActiveChat() {
  return state.chats.find((chat) => chat.id === state.activeId) || null;
}

function ensureChat() {
  const existing = getActiveChat();
  if (existing) return existing;
  const chat = {
    id: uid(),
    title: "New chat",
    createdAt: Date.now(),
    updatedAt: Date.now(),
    messages: [],
  };
  state.chats.unshift(chat);
  state.activeId = chat.id;
  return chat;
}

function saveChats() {
  const ok = storageSet(STORAGE_KEY, state.chats);
  activeStorageSet(state.activeId);
  if (!ok) showToast("Could not save chats in this browser's storage.", "error");
}

function makeTitle(prompt) {
  const clean = prompt.replace(/\s+/g, " ").trim();
  return clean.length > 52 ? clean.slice(0, 52).trimEnd() + "…" : clean;
}

/* --------------------------------------------------------------- Rendering */
function renderSidebar() {
  els.chatCount.textContent = String(state.chats.length);
  els.chatList.replaceChildren();

  if (!state.chats.length) {
    const empty = document.createElement("p");
    empty.className = "chat-empty";
    empty.textContent = "No chats yet. Your first prompt will show up here.";
    els.chatList.appendChild(empty);
    return;
  }

  for (const chat of sortedChats()) {
    const row = document.createElement("div");
    row.className = "chat-row" + (chat.id === state.activeId ? " active" : "");
    row.dataset.chatId = chat.id;

    const open = document.createElement("button");
    open.type = "button";
    open.className = "chat-item";
    open.dataset.action = "open";
    open.dataset.chatId = chat.id;
    open.setAttribute("aria-current", chat.id === state.activeId ? "true" : "false");
    open.innerHTML = ICONS.chat;

    const copy = document.createElement("span");
    copy.className = "chat-item-copy";
    const title = document.createElement("span");
    title.className = "chat-item-title";
    title.textContent = chat.title;
    const meta = document.createElement("span");
    meta.className = "chat-item-meta";
    const promptCount = chat.messages.filter((m) => m.role === "user").length;
    meta.textContent = relativeTime(chat.updatedAt) + " · " + plural(promptCount, "prompt");
    copy.append(title, meta);
    open.appendChild(copy);

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "chat-delete";
    remove.dataset.action = "delete";
    remove.dataset.chatId = chat.id;
    remove.setAttribute("aria-label", "Delete chat: " + chat.title);
    remove.innerHTML = ICONS.trash;

    row.append(open, remove);
    els.chatList.appendChild(row);
  }
}

function renderConversation() {
  const chat = getActiveChat();

  if (chat) {
    els.chatTitle.textContent = chat.title;
    const promptCount = chat.messages.filter((m) => m.role === "user").length;
    els.chatSubtitle.textContent = promptCount
      ? plural(promptCount, "prompt") + " · saved in this browser"
      : "Your local prompt practice space";
  } else {
    els.chatTitle.textContent = "New chat";
    els.chatSubtitle.textContent = "Your local prompt practice space";
  }

  const hasMessages = Boolean(chat && chat.messages.length);
  els.emptyState.hidden = hasMessages;
  els.messages.hidden = !hasMessages;
  els.messages.replaceChildren();

  if (chat && hasMessages) {
    for (const message of chat.messages) {
      els.messages.appendChild(buildMessage(message));
    }
  }
}

function buildMessage(message) {
  const isUser = message.role === "user";
  const isBuilt = !isUser && message.kind === "built";
  const article = document.createElement("article");
  article.className = "message " + (isUser ? "user" : "assistant") + (isBuilt ? " built" : "");
  article.dataset.messageId = message.id;

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.setAttribute("aria-hidden", "true");
  avatar.textContent = isUser ? "Y" : "✦";

  const body = document.createElement("div");
  body.className = "msg-body";

  const meta = document.createElement("div");
  meta.className = "msg-meta";
  const name = document.createElement("span");
  name.className = "msg-name";
  name.textContent = isUser ? "You" : "Prompt Gym";
  const time = document.createElement("time");
  time.dateTime = new Date(message.createdAt).toISOString();
  time.textContent = formatTime(message.createdAt);
  meta.append(name, time);
  if (isBuilt) {
    const tag = document.createElement("span");
    tag.className = "msg-tag";
    tag.textContent = "improved prompt";
    meta.appendChild(tag);
  }

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  const content = document.createElement("div");
  content.className = "msg-content";
  if (isUser) {
    content.textContent = message.content;
  } else {
    content.appendChild(renderRichContent(message.content));
  }
  bubble.appendChild(content);

  const actions = document.createElement("div");
  actions.className = "msg-actions";
  actions.appendChild(
    makeAction("copy", "Copy", async () => {
      const ok = await copyText(message.content);
      showToast(ok ? "Copied to clipboard" : "Copy failed — select the text manually.", ok ? "ok" : "error");
    })
  );

  if (isUser) {
    actions.appendChild(makeAction("score", "Score my prompt", () => openScore(message.content)));
    actions.appendChild(makeAction("improve", "Improve prompt", () => openImprove(message.content)));
  }

  if (isBuilt) {
    actions.appendChild(
      makeAction("run", "Run this prompt", () => {
        setMode("answer");
        setComposerText(message.content);
        sendPrompt(message.content, "answer");
      })
    );
    actions.appendChild(
      makeAction("edit", "Edit in composer", () => {
        setComposerText(message.content);
        els.input.focus();
      })
    );
  }

  body.append(meta, bubble, actions);
  article.append(avatar, body);
  return article;
}

function makeAction(iconName, label, handler) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "action-btn";
  button.innerHTML = ICONS[iconName] || "";
  const span = document.createElement("span");
  span.textContent = label;
  button.appendChild(span);
  button.addEventListener("click", handler);
  return button;
}

function renderRichContent(text) {
  const fragment = document.createDocumentFragment();
  const parts = String(text).split("```");

  parts.forEach((part, index) => {
    if (index % 2 === 1) {
      const pre = document.createElement("pre");
      const code = document.createElement("code");
      let body = part;
      if (body.startsWith("\n")) body = body.slice(1);
      const firstBreak = body.indexOf("\n");
      if (firstBreak >= 0) {
        const language = body.slice(0, firstBreak).trim();
        body = body.slice(firstBreak + 1);
        if (language && /^[a-zA-Z0-9+#._-]{1,20}$/.test(language)) {
          code.dataset.lang = language;
        }
      }
      code.textContent = body.replace(/\n$/, "");
      pre.appendChild(code);
      fragment.appendChild(pre);
    } else {
      const block = document.createElement("div");
      block.className = "text-block";
      block.textContent = part;
      fragment.appendChild(block);
    }
  });

  return fragment;
}

function scrollToBottom() {
  window.requestAnimationFrame(() => {
    els.conversation.scrollTop = els.conversation.scrollHeight;
  });
}

function showTyping(show, label) {
  const existing = document.getElementById("typingIndicator");
  if (!show) {
    if (existing) existing.remove();
    return;
  }
  if (existing) return;

  const article = document.createElement("div");
  article.id = "typingIndicator";
  article.className = "message assistant typing";
  const message = label || "thinking…";
  article.innerHTML =
    '<div class="avatar" aria-hidden="true">✦</div>' +
    '<div class="msg-body">' +
    '<div class="msg-meta"><span class="msg-name">Prompt Gym</span><span>' + escapeHTML(message) + "</span></div>" +
    '<div class="bubble"><div class="typing-dots" role="status" aria-label="Gemini is working"><i></i><i></i><i></i></div></div>' +
    "</div>";
  els.messages.appendChild(article);
  scrollToBottom();
}

function setBusy(busy) {
  state.busy = busy;
  els.runBtn.disabled = busy;
  els.runBtn.classList.toggle("busy", busy);
  els.runLabel.textContent = busy
    ? state.mode === "build" ? "Building" : "Running"
    : state.mode === "build" ? "Build prompt" : "Run";
  els.modeBuildBtn.disabled = busy;
  els.modeAnswerBtn.disabled = busy;
  els.input.setAttribute("aria-busy", busy ? "true" : "false");
  els.runBtn.setAttribute("aria-busy", busy ? "true" : "false");
}

function setMode(mode) {
  state.mode = mode === "answer" ? "answer" : "build";
  storageSet(MODE_KEY, state.mode);
  applyModeUI();
  els.input.focus();
}

function applyModeUI() {
  const isBuild = state.mode === "build";
  els.modeBuildBtn.classList.toggle("active", isBuild);
  els.modeAnswerBtn.classList.toggle("active", !isBuild);
  els.modeBuildBtn.setAttribute("aria-pressed", isBuild ? "true" : "false");
  els.modeAnswerBtn.setAttribute("aria-pressed", isBuild ? "false" : "true");
  els.input.placeholder = isBuild
    ? "Write a simple prompt… I'll turn it into a strong, ready-to-use prompt"
    : "Write a prompt… e.g. Explain quantum computing to a 10-year-old";
  if (!state.busy) {
    els.runLabel.textContent = isBuild ? "Build prompt" : "Run";
  }
}

function showError(message) {
  els.errorText.textContent = message;
  els.errorStrip.hidden = false;
}

function hideError() {
  els.errorStrip.hidden = true;
  els.errorText.textContent = "";
}

function showToast(message, type) {
  els.toast.textContent = message;
  els.toast.dataset.type = type || "ok";
  els.toast.classList.add("show");
  window.clearTimeout(state.toastTimer);
  state.toastTimer = window.setTimeout(() => els.toast.classList.remove("show"), 2600);
}

function setComposerText(text) {
  els.input.value = text;
  resizeInput();
}

function resizeInput() {
  els.input.style.height = "auto";
  els.input.style.height = Math.min(els.input.scrollHeight, 220) + "px";
  updateCharCount();
}

function updateCharCount() {
  els.charCount.textContent = String(els.input.value.length);
}

/* ------------------------------------------------------------- App config */
async function loadConfig() {
  try {
    const data = await fetchJSON("/api/config");
    state.config = {
      hasKey: Boolean(data.hasKey),
      model: String(data.model || "Gemini"),
      publicUrl: String(data.publicUrl || ""),
    };
  } catch {
    state.config = { hasKey: false, model: "Gemini", publicUrl: "" };
  }
  applyConfigUI();
}

function applyConfigUI() {
  const { hasKey, model, publicUrl } = state.config;
  els.modelBadge.classList.toggle("warn", !hasKey);
  els.modelBadgeText.textContent = hasKey ? "Gemini · " + model : "Gemini · setup needed";
  els.modelBadge.title = hasKey
    ? "Model: " + model + " (set with GEMINI_MODEL)"
    : "Add GEMINI_API_KEY to .env and restart the app";
  els.modelStatus.classList.toggle("warn", !hasKey);
  els.modelText.textContent = hasKey ? "Connected · " + model : "API key missing";
  els.setupBanner.hidden = hasKey;
  els.shareBtn.hidden = !publicUrl;
  els.shareBtn.title = publicUrl ? "Copy public link: " + publicUrl : "";
}

/* ---------------------------------------------------------------- API calls */
async function fetchJSON(url, options) {
  const opts = options || {};
  let response;
  try {
    response = await fetch(url, {
      ...opts,
      headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    });
  } catch {
    throw new Error("Could not reach the app server. Make sure it is running, then try again.");
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const message = (data && data.message) || "Request failed (HTTP " + response.status + ").";
    const error = new Error(message);
    error.code = data && data.error;
    error.status = response.status;
    throw error;
  }
  return data || {};
}

async function sendPrompt(raw, modeOverride) {
  const prompt = String(raw == null ? "" : raw).trim();
  if (!prompt) {
    showError("Please enter a prompt first.");
    els.input.focus();
    return;
  }
  if (state.busy) return;

  const mode = modeOverride === "answer" || modeOverride === "build" ? modeOverride : state.mode;
  const isBuild = mode === "build";

  const chat = ensureChat();
  const wasEmpty = chat.messages.length === 0;
  const userMessage = { id: uid(), role: "user", content: prompt, createdAt: Date.now() };
  chat.messages.push(userMessage);
  if (chat.messages.filter((m) => m.role === "user").length === 1) {
    chat.title = makeTitle(prompt);
  }
  chat.updatedAt = Date.now();
  saveChats();

  hideError();
  setComposerText("");
  renderSidebar();
  renderConversation();
  scrollToBottom();

  setBusy(true);
  showTyping(true, isBuild ? "building your prompt…" : "thinking…");

  try {
    let text = "";
    if (isBuild) {
      const data = await fetchJSON("/api/improve", {
        method: "POST",
        body: JSON.stringify({ prompt }),
      });
      text = typeof data.improved === "string" ? data.improved.trim() : "";
      if (!text) throw new Error("Gemini returned an empty prompt. Please try again.");
    } else {
      const history = chat.messages
        .slice(0, -1)
        .filter((m) => m.role === "user" || m.role === "assistant")
        .map((m) => ({ role: m.role, content: m.content }));

      const data = await fetchJSON("/api/run", {
        method: "POST",
        body: JSON.stringify({ prompt, history }),
      });
      text = typeof data.text === "string" ? data.text.trim() : "";
      if (!text) throw new Error("Gemini returned an empty response. Please try again.");
    }

    chat.messages.push({
      id: uid(),
      role: "assistant",
      content: text,
      kind: isBuild ? "built" : "answer",
      createdAt: Date.now(),
    });
    chat.updatedAt = Date.now();
    saveChats();
    renderSidebar();
    renderConversation();
    scrollToBottom();
  } catch (error) {
    // Roll back the failed turn so the history stays clean, then put the
    // prompt back in the composer so it can be retried with one keypress.
    chat.messages = chat.messages.filter((m) => m.id !== userMessage.id);
    if (chat.messages.length === 0) {
      chat.title = "New chat";
      if (wasEmpty) {
        state.chats = state.chats.filter((item) => item.id !== chat.id);
        state.activeId = null;
      }
    }
    chat.updatedAt = Date.now();
    saveChats();
    renderSidebar();
    renderConversation();
    if (!els.input.value.trim()) setComposerText(prompt);
    showError(error.message || "Something went wrong. Please try again.");
  } finally {
    showTyping(false);
    setBusy(false);
    els.input.focus();
  }
}

/* ------------------------------------------------------------------ Dialogs */
function openDialog(dialog) {
  if (typeof dialog.showModal === "function") {
    if (!dialog.open) dialog.showModal();
  } else {
    dialog.setAttribute("open", "");
  }
}

function closeDialog(dialog) {
  if (typeof dialog.close === "function" && dialog.open) {
    dialog.close();
  } else {
    dialog.removeAttribute("open");
  }
}

function loadingMarkup(message) {
  return (
    '<div class="modal-loading">' +
    '<span class="spinner" aria-hidden="true"></span>' +
    "<p>" + escapeHTML(message) + "</p>" +
    '<div class="skeleton-lines" aria-hidden="true"><i></i><i></i><i></i></div>' +
    "</div>"
  );
}

function errorMarkup(message, retryId) {
  return (
    '<div class="modal-error">' +
    '<div class="error-badge" aria-hidden="true">!</div>' +
    "<h3>Couldn't complete that</h3>" +
    "<p>" + escapeHTML(message) + "</p>" +
    '<button class="btn btn-ghost" id="' + retryId + '" type="button">Try again</button>' +
    "</div>"
  );
}

function verdict(score) {
  if (score >= 9) return "Outstanding prompt";
  if (score >= 7) return "Strong prompt";
  if (score >= 5) return "Good foundation";
  if (score >= 3) return "Needs sharpening";
  return "Let's rebuild it";
}

async function openScore(prompt) {
  if (!prompt) return;
  state.scoreTarget = prompt;
  openDialog(els.scoreDialog);
  els.scoreBody.innerHTML = loadingMarkup(
    "Reviewing clarity, context, specificity, output format and constraints…"
  );

  try {
    const data = await fetchJSON("/api/score", {
      method: "POST",
      body: JSON.stringify({ prompt }),
    });
    renderScore(data);
  } catch (error) {
    els.scoreBody.innerHTML = errorMarkup(error.message || "Scoring failed.", "scoreRetry");
    const retry = document.getElementById("scoreRetry");
    if (retry) retry.addEventListener("click", () => openScore(prompt));
  }
}

function renderScore(data) {
  const overall = clampScore(data && data.overall);
  const dimensions = Array.isArray(data && data.dimensions) ? data.dimensions : [];
  const rows = dimensions
    .map((dimension) => {
      const score = clampScore(dimension.score);
      return (
        '<div class="dim">' +
        '<div class="dim-head"><span>' + escapeHTML(dimension.label || "Dimension") + "</span>" +
        "<b>" + score + "/10</b></div>" +
        '<div class="dim-bar"><i style="width:' + score * 10 + '%"></i></div>' +
        "<p>" + escapeHTML(dimension.feedback || "No feedback returned.") + "</p>" +
        "</div>"
      );
    })
    .join("");

  els.scoreBody.innerHTML =
    '<div class="score-top">' +
    '<div class="score-ring" style="--pct:' + overall * 36 + 'deg" role="img" aria-label="Overall prompt score: ' + overall + ' out of 10">' +
    "<div><b>" + overall + "</b><span>/ 10</span></div>" +
    "</div>" +
    '<div class="score-summary">' +
    "<p>" + escapeHTML((data && data.summary) || "Here is how your prompt scored.") + "</p>" +
    '<span class="score-verdict">' + verdict(overall) + "</span>" +
    "</div>" +
    "</div>" +
    '<div class="dim-list">' + rows + "</div>" +
    '<div class="modal-actions">' +
    '<button class="btn btn-primary" id="scoreImproveBtn" type="button">Improve this prompt</button>' +
    '<button class="btn btn-ghost" id="scoreCloseBtn" type="button">Close</button>' +
    "</div>";

  const improve = document.getElementById("scoreImproveBtn");
  if (improve) {
    improve.addEventListener("click", () => {
      closeDialog(els.scoreDialog);
      openImprove(state.scoreTarget);
    });
  }
  const close = document.getElementById("scoreCloseBtn");
  if (close) close.addEventListener("click", () => closeDialog(els.scoreDialog));
}

async function openImprove(prompt) {
  if (!prompt) return;
  state.improveTarget = prompt;
  openDialog(els.improveDialog);
  els.improveBody.innerHTML = loadingMarkup(
    "Rewriting your prompt for clarity, context and control…"
  );

  try {
    const data = await fetchJSON("/api/improve", {
      method: "POST",
      body: JSON.stringify({ prompt }),
    });
    renderImprove(prompt, String(data.improved || ""));
  } catch (error) {
    els.improveBody.innerHTML = errorMarkup(error.message || "Prompt improvement failed.", "improveRetry");
    const retry = document.getElementById("improveRetry");
    if (retry) retry.addEventListener("click", () => openImprove(prompt));
  }
}

function renderImprove(original, improved) {
  els.improveBody.innerHTML =
    '<div class="improve-original"><span>Original prompt</span><p>' + escapeHTML(original) + "</p></div>" +
    '<label class="field-label" for="improvedText">Improved prompt <span>editable</span></label>' +
    '<textarea id="improvedText" class="improve-text" rows="7" spellcheck="true"></textarea>' +
    '<div class="modal-actions">' +
    '<button class="btn btn-primary" id="runImprovedBtn" type="button">Run improved prompt</button>' +
    '<button class="btn btn-ghost" id="copyImprovedBtn" type="button">Copy</button>' +
    '<button class="btn btn-ghost" id="editImprovedBtn" type="button">Edit in composer</button>' +
    "</div>";

  const textarea = document.getElementById("improvedText");
  textarea.value = improved;
  textarea.focus();

  const readValue = () => textarea.value.trim();

  const run = document.getElementById("runImprovedBtn");
  if (run) {
    run.addEventListener("click", () => {
      const text = readValue();
      if (!text) {
        showToast("Write or keep an improved prompt first.", "error");
        textarea.focus();
        return;
      }
      closeDialog(els.improveDialog);
      setMode("answer");
      setComposerText(text);
      sendPrompt(text, "answer");
    });
  }

  const copy = document.getElementById("copyImprovedBtn");
  if (copy) {
    copy.addEventListener("click", async () => {
      const ok = await copyText(readValue());
      showToast(ok ? "Improved prompt copied" : "Copy failed — select the text manually.", ok ? "ok" : "error");
    });
  }

  const edit = document.getElementById("editImprovedBtn");
  if (edit) {
    edit.addEventListener("click", () => {
      closeDialog(els.improveDialog);
      setComposerText(readValue());
      els.input.focus();
    });
  }
}

/* --------------------------------------------------------------- Clipboard */
async function copyText(text) {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {
    /* fall through */
  }

  try {
    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.setAttribute("readonly", "");
    textarea.style.position = "fixed";
    textarea.style.top = "-9999px";
    textarea.style.opacity = "0";
    document.body.appendChild(textarea);
    textarea.select();
    textarea.setSelectionRange(0, textarea.value.length);
    const ok = document.execCommand("copy");
    textarea.remove();
    return ok;
  } catch {
    return false;
  }
}

/* ---------------------------------------------------------- Chat management */
function startNewChat() {
  const active = getActiveChat();
  if (active && active.messages.length === 0) {
    closeSidebar();
    setComposerText("");
    els.input.focus();
    return;
  }

  const chat = {
    id: uid(),
    title: "New chat",
    createdAt: Date.now(),
    updatedAt: Date.now(),
    messages: [],
  };
  state.chats = state.chats.filter((item) => item.messages.length > 0);
  state.chats.unshift(chat);
  state.activeId = chat.id;
  saveChats();
  renderSidebar();
  renderConversation();
  hideError();
  setComposerText("");
  closeSidebar();
  els.input.focus();
}

function setActiveChat(id) {
  if (!state.chats.some((chat) => chat.id === id)) return;
  state.activeId = id;
  saveChats();
  renderSidebar();
  renderConversation();
  hideError();
  closeSidebar();
  els.input.focus();
}

function deleteChat(id) {
  const chat = state.chats.find((item) => item.id === id);
  if (!chat) return;
  const ok = window.confirm('Delete "' + chat.title + '"? This cannot be undone.');
  if (!ok) return;

  state.chats = state.chats.filter((item) => item.id !== id);
  if (state.activeId === id) {
    const next = sortedChats()[0];
    state.activeId = next ? next.id : null;
  }
  saveChats();
  renderSidebar();
  renderConversation();
  hideError();
}

/* --------------------------------------------------------------- Sidebar UI */
function openSidebar() {
  els.sidebar.classList.add("open");
  els.scrim.hidden = false;
  els.menuBtn.setAttribute("aria-expanded", "true");
}

function closeSidebar() {
  els.sidebar.classList.remove("open");
  els.scrim.hidden = true;
  els.menuBtn.setAttribute("aria-expanded", "false");
}

/* ------------------------------------------------------------------- Events */
function bindEvents() {
  els.composer.addEventListener("submit", (event) => {
    event.preventDefault();
    sendPrompt(els.input.value);
  });

  els.modeBuildBtn.addEventListener("click", () => setMode("build"));
  els.modeAnswerBtn.addEventListener("click", () => setMode("answer"));

  els.input.addEventListener("input", resizeInput);
  els.input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      els.composer.requestSubmit();
    }
  });

  els.newChatBtn.addEventListener("click", startNewChat);
  els.menuBtn.addEventListener("click", () => {
    if (els.sidebar.classList.contains("open")) closeSidebar();
    else openSidebar();
  });
  els.scrim.addEventListener("click", closeSidebar);

  els.chatList.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    const id = button.dataset.chatId;
    if (button.dataset.action === "open") setActiveChat(id);
    else if (button.dataset.action === "delete") deleteChat(id);
  });

  els.suggestions.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-prompt]");
    if (!button) return;
    setComposerText(button.dataset.prompt || "");
    els.input.focus();
    const length = els.input.value.length;
    els.input.setSelectionRange(length, length);
  });

  els.dismissError.addEventListener("click", hideError);

  els.shareBtn.addEventListener("click", async () => {
    const url = state.config.publicUrl;
    if (!url) return;
    const ok = await copyText(url);
    showToast(
      ok ? "Public link copied — share it with anyone." : "Copy failed — select the link manually.",
      ok ? "ok" : "error"
    );
    if (!ok) {
      window.prompt("Copy this public link:", url);
    }
  });

  els.closeScore.addEventListener("click", () => closeDialog(els.scoreDialog));
  els.closeImprove.addEventListener("click", () => closeDialog(els.improveDialog));
  [els.scoreDialog, els.improveDialog].forEach((dialog) => {
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) closeDialog(dialog);
    });
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && els.sidebar.classList.contains("open")) {
      if (!document.querySelector("dialog[open]")) closeSidebar();
    }
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      startNewChat();
    }
  });

  window.addEventListener("resize", () => {
    if (window.innerWidth > 900) closeSidebar();
  });
}

/* --------------------------------------------------------------------- Init */
function init() {
  bindEvents();
  loadChats();
  renderSidebar();
  renderConversation();
  resizeInput();
  applyModeUI();
  loadConfig();
  els.input.focus();
}

init();

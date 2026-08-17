let threadId = null;

const messagesEl = document.getElementById("messages");
const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const newChatBtn = document.getElementById("newChatBtn");
const authorizeBtn = document.getElementById("authorizeBtn");
const statusList = document.getElementById("statusList");
const quickActionButtons = document.querySelectorAll(".quick-action");

// Theme toggle elements
const themeToggleBtn = document.getElementById("themeToggleBtn");
const themeIcon = document.getElementById("themeIcon");
const themeText = document.getElementById("themeText");
const mobileThemeToggleBtn = document.getElementById("mobileThemeToggleBtn");
const mobileThemeIcon = document.getElementById("mobileThemeIcon");

// Mobile Drawer elements
const openMobileMenuBtn = document.getElementById("openMobileMenuBtn");
const closeMobileMenuBtn = document.getElementById("closeMobileMenuBtn");
const sidebar = document.getElementById("sidebar");
const mobileOverlay = document.getElementById("mobileOverlay");

/* ---------------- Theme Management ---------------- */
function setTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("theme", theme);
  const isDark = theme === "dark";

  if (themeIcon) themeIcon.textContent = isDark ? "🌙" : "☀️";
  if (themeText) themeText.textContent = isDark ? "Dark" : "Light";
  if (mobileThemeIcon) mobileThemeIcon.textContent = isDark ? "🌙" : "☀️";
}

function initTheme() {
  const savedTheme = localStorage.getItem("theme");
  if (savedTheme) {
    setTheme(savedTheme);
  } else {
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    setTheme(prefersDark ? "dark" : "light");
  }
}

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme");
  setTheme(current === "dark" ? "light" : "dark");
}

if (themeToggleBtn) themeToggleBtn.addEventListener("click", toggleTheme);
if (mobileThemeToggleBtn) mobileThemeToggleBtn.addEventListener("click", toggleTheme);

/* ---------------- Mobile Sidebar Drawer ---------------- */
function openSidebar() {
  sidebar.classList.add("open");
  mobileOverlay.classList.add("active");
}

function closeSidebar() {
  sidebar.classList.remove("open");
  mobileOverlay.classList.remove("active");
}

if (openMobileMenuBtn) openMobileMenuBtn.addEventListener("click", openSidebar);
if (closeMobileMenuBtn) closeMobileMenuBtn.addEventListener("click", closeSidebar);
if (mobileOverlay) mobileOverlay.addEventListener("click", closeSidebar);

/* ---------------- Textarea Auto-resize ---------------- */
messageInput.addEventListener("input", () => {
  messageInput.style.height = "auto";
  messageInput.style.height = Math.min(messageInput.scrollHeight, 160) + "px";
});

/* ---------------- Message & API Handlers ---------------- */
function appendMessage(role, text, toolCalls = []) {
  const wrapper = document.createElement("div");
  wrapper.className = `message ${role}`;

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;

  if (toolCalls.length > 0) {
    const toolBlock = document.createElement("div");
    toolBlock.className = "tool-block";
    toolBlock.innerHTML = toolCalls
      .map(
        (tool) =>
          `<div>
            <span class="tool-tag">🛠️ ${escapeHtml(tool.name)}</span>
            <div class="tool-args">${escapeHtml(JSON.stringify(tool.args))}</div>
          </div>`
      )
      .join("");
    bubble.appendChild(toolBlock);
  }

  wrapper.appendChild(bubble);
  messagesEl.appendChild(wrapper);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function createThread() {
  try {
    const response = await fetch("/api/threads", { method: "POST" });
    const data = await response.json();
    threadId = data.thread_id;
  } catch (err) {
    console.error("Failed to create thread:", err);
  }
}

async function loadStatus() {
  try {
    const response = await fetch("/api/health");
    const status = await response.json();
    const items = [
      ["Gemini AI", status.gemini_configured],
      ["SerpAPI", status.serpapi_configured],
      ["Email", status.email_configured],
      ["Google Workspace", status.google_workspace_configured],
    ];
    statusList.innerHTML = items
      .map(
        ([label, ok]) =>
          `<div class="status-row">
            <span>${label}</span>
            <span class="status-badge ${ok ? "ok" : "fail"}">
              ${ok ? "Ready" : "Missing"}
            </span>
          </div>`
      )
      .join("");
  } catch (err) {
    statusList.innerHTML = `<span class="text-rose-400">Failed to fetch health status</span>`;
  }
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = messageInput.value.trim();
  if (!message) return;

  appendMessage("user", message);
  messageInput.value = "";
  messageInput.style.height = "auto";
  sendBtn.disabled = true;

  const typing = document.createElement("div");
  typing.className = "message assistant";
  typing.innerHTML = `
    <div class="bubble typing">
      <span>Thinking</span>
      <span class="typing-dot"></span>
      <span class="typing-dot"></span>
      <span class="typing-dot"></span>
    </div>`;
  messagesEl.appendChild(typing);
  messagesEl.scrollTop = messagesEl.scrollHeight;

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, thread_id: threadId }),
    });

    typing.remove();

    if (!response.ok) {
      const error = await response.json();
      appendMessage("assistant", `Error: ${error.detail || "Request failed"}`);
      return;
    }

    const data = await response.json();
    threadId = data.thread_id;
    appendMessage("assistant", data.reply, data.tool_calls || []);
  } catch (error) {
    typing.remove();
    appendMessage("assistant", `Network error: ${error.message}`);
  } finally {
    sendBtn.disabled = false;
    messageInput.focus();
  }
});

quickActionButtons.forEach((button) => {
  button.addEventListener("click", () => {
    const prompt = button.dataset.prompt;
    if (!prompt) return;
    messageInput.value = prompt;
    messageInput.focus();
    closeSidebar();
  });
});

newChatBtn.addEventListener("click", async () => {
  await createThread();
  messagesEl.innerHTML = "";
  appendMessage(
    "assistant",
    "New chat started. How can I help you today?"
  );
  closeSidebar();
});

authorizeBtn.addEventListener("click", () => {
  window.location.href = "/api/google/authorize";
});

messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    chatForm.requestSubmit();
  }
});

(async function init() {
  initTheme();
  await createThread();
  await loadStatus();
})();

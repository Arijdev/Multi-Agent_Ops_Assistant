let threadId = null;

const messagesEl = document.getElementById("messages");
const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.querySelector("button[type=submit]");
const newChatBtn = document.getElementById("newChatBtn");
const authorizeBtn = document.getElementById("authorizeBtn");
const statusList = document.getElementById("statusList");
const quickActionButtons = document.querySelectorAll(".quick-action");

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
          `<div><strong>Tool:</strong> <code>${escapeHtml(tool.name)}</code><br>${escapeHtml(
            JSON.stringify(tool.args)
          )}</div>`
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
  const response = await fetch("/api/threads", { method: "POST" });
  const data = await response.json();
  threadId = data.thread_id;
}

async function loadStatus() {
  const response = await fetch("/api/health");
  const status = await response.json();
  const items = [
    ["Gemini", status.gemini_configured],
    ["SerpAPI", status.serpapi_configured],
    ["Email", status.email_configured],
    ["Google Workspace", status.google_workspace_configured],
  ];
  statusList.innerHTML = items
    .map(
      ([label, ok]) =>
        `<span class="inline-flex rounded-full px-3 py-2 text-xs font-medium ${ok ? "bg-emerald-500/15 text-emerald-300" : "bg-rose-500/15 text-rose-300"}">${label}: ${ok ? "ready" : "missing"}</span>`
    )
    .join("");
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = messageInput.value.trim();
  if (!message) return;

  appendMessage("user", message);
  messageInput.value = "";
  sendBtn.disabled = true;

  const typing = document.createElement("div");
  typing.className = "message assistant";
  typing.innerHTML = '<div class="bubble typing">Thinking...</div>';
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
  });
});

newChatBtn.addEventListener("click", async () => {
  await createThread();
  messagesEl.innerHTML = "";
  appendMessage(
    "assistant",
    "New chat started. How can I help you today?"
  );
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
  await createThread();
  await loadStatus();
})();

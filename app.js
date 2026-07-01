const form = document.getElementById("composer");
const textarea = document.getElementById("query");
const sendBtn = document.getElementById("send");
const errorEl = document.getElementById("error");
const scroll = document.getElementById("chat-scroll");
const messages = document.getElementById("chat-messages");

const PARAMS = ["temperature", "top_k", "max_tokens"];

function saveParams() {
  const body = new FormData();
  PARAMS.forEach((name) => body.append(name, document.getElementById(name).value));
  return fetch("/params", { method: "POST", body }).catch(() => {});
}

PARAMS.forEach((name) => {
  const input = document.getElementById(name);
  const out = document.getElementById(`${name}-val`);
  const isFloat = input.step.includes(".");
  const render = () => {
    out.textContent = isFloat ? Number(input.value).toFixed(2) : input.value;
  };
  input.addEventListener("input", render);
  input.addEventListener("change", saveParams);
  render();
});
saveParams();

function renderMarkdown(root) {
  if (typeof marked === "undefined") return;
  root.querySelectorAll("[data-md]").forEach((el) => {
    el.innerHTML = marked.parse(el.textContent);
    el.removeAttribute("data-md");
  });
}

function scrollToBottom() {
  scroll.scrollTop = scroll.scrollHeight;
}

function appendUserMessage(text) {
  document.getElementById("empty-state")?.remove();
  const wrap = document.createElement("div");
  wrap.className = "msg msg-user";
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;
  wrap.appendChild(bubble);
  messages.appendChild(wrap);
}

function appendTyping() {
  const wrap = document.createElement("div");
  wrap.className = "msg msg-assistant";
  wrap.id = "typing-indicator";
  wrap.innerHTML = '<div class="typing"><span></span><span></span><span></span></div>';
  messages.appendChild(wrap);
}

function autoResize() {
  textarea.style.height = "auto";
  textarea.style.height = `${textarea.scrollHeight}px`;
}
textarea.addEventListener("input", autoResize);

textarea.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    form.requestSubmit();
  }
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const query = textarea.value.trim();
  if (!query) return;

  errorEl.hidden = true;
  sendBtn.disabled = true;

  appendUserMessage(query);
  appendTyping();
  textarea.value = "";
  autoResize();
  scrollToBottom();

  const body = new FormData();
  body.append("query", query);

  try {
    const res = await fetch("/query", { method: "POST", body });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.error || `Errore ${res.status}`);
    }
    const html = await res.text();
    const updated = new DOMParser().parseFromString(html, "text/html").getElementById("chat-messages");
    document.getElementById("typing-indicator")?.remove();
    if (updated) {
      messages.innerHTML = updated.innerHTML;
      renderMarkdown(messages);
    }
  } catch (err) {
    document.getElementById("typing-indicator")?.remove();
    errorEl.textContent = err.message;
    errorEl.hidden = false;
  } finally {
    sendBtn.disabled = false;
    scrollToBottom();
    textarea.focus();
  }
});

async function loadChat(row) {
  errorEl.hidden = true;
  try {
    const res = await fetch(`/chats?chat_id=${encodeURIComponent(row.dataset.chatId)}`);
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.error || `Errore ${res.status}`);
    }
    const html = await res.text();
    const updated = new DOMParser().parseFromString(html, "text/html").getElementById("chat-messages");
    if (updated) {
      document.getElementById("empty-state")?.remove();
      messages.innerHTML = updated.innerHTML;
      renderMarkdown(messages);
    }
    document.querySelectorAll(".chat-row.is-active").forEach((r) => r.classList.remove("is-active"));
    row.classList.add("is-active");
  } catch (err) {
    errorEl.textContent = err.message;
    errorEl.hidden = false;
  } finally {
    scrollToBottom();
  }
}

document.querySelectorAll(".chat-row").forEach((row) => {
  row.addEventListener("click", () => loadChat(row));
});

async function deleteChat(btn) {
  errorEl.hidden = true;
  const chatId = btn.dataset.chatId;
  if (!confirm("Eliminare questa chat?")) return;
  btn.disabled = true;
  try {
    const res = await fetch(`/delete_chat?chat_id=${encodeURIComponent(chatId)}`, { method: "POST" });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.error || `Errore ${res.status}`);
    }
    btn.closest(".chat-item")?.remove();
  } catch (err) {
    btn.disabled = false;
    errorEl.textContent = err.message;
    errorEl.hidden = false;
  }
}

document.querySelectorAll(".chat-delete").forEach((btn) => {
  btn.addEventListener("click", (e) => {
    e.stopPropagation();
    deleteChat(btn);
  });
});

document.getElementById("new-chat").addEventListener("click", async () => {
  await fetch("/new_chat", { method: "POST" });
  location.reload();
});

document.getElementById("refresh").addEventListener("click", async () => {
  await fetch("/clear", { method: "POST" });
  location.reload();
});

renderMarkdown(messages);
scrollToBottom();

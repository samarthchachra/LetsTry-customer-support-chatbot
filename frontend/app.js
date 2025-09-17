const loginView = document.getElementById("login-view");
const appOrdersView = document.getElementById("orders-view");
const chatView = document.getElementById("chat-view");

const loginForm = document.getElementById("login-form");
const loginEmail = document.getElementById("login-email");
const loginPassword = document.getElementById("login-password");
const loginError = document.getElementById("login-error");
const demoUsersList = document.getElementById("demo-users-list");

const userBadge = document.getElementById("user-badge");
const logoutBtn = document.getElementById("logout-btn");
const refreshOrdersBtn = document.getElementById("refresh-orders-btn");
const ordersList = document.getElementById("orders-list");
const generalFaqBtn = document.getElementById("general-faq-btn");

const backBtn = document.getElementById("back-btn");
const activeOrderLabel = document.getElementById("active-order-label");
const toggleTicketsBtn = document.getElementById("toggle-tickets-btn");
const orderBanner = document.getElementById("order-banner");
const ticketsDrawer = document.getElementById("tickets-drawer");
const chatMessages = document.getElementById("chat-messages");
const quickOptions = document.getElementById("quick-options");
const agentHandoffBar = document.getElementById("agent-handoff-bar");
const talkAgentBtn = document.getElementById("talk-agent-btn");
const dismissHandoffBtn = document.getElementById("dismiss-handoff-btn");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const sendBtn = document.getElementById("send-btn");

let currentOrders = [];
let selectedOrderId = null;
let threadId = generateThreadId();
let isWaitingConfirm = false;

function generateThreadId() {
  return "thread-" + Math.random().toString(36).substring(2, 10);
}

function getToken() {
  return localStorage.getItem("access_token");
}

function authHeaders() {
  return {
    "Content-Type": "application/json",
    Authorization: "Bearer " + getToken(),
  };
}

function showView(viewEl) {
  [loginView, appOrdersView, chatView].forEach((v) => v.classList.add("hidden"));
  viewEl.classList.remove("hidden");
}

function setChatDisabled(disabled) {
  chatInput.disabled = disabled;
  sendBtn.disabled = disabled;
}

async function loadDemoUsers() {
  const res = await fetch("/api/v1/auth/demo-users");
  if (!res.ok) return;
  const users = await res.json();
  demoUsersList.innerHTML = "";
  users.forEach((u) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "demo-user-pill";
    btn.innerHTML = `<strong>${u.name}</strong><br><span class="muted">${u.email} · ${u.tier}</span>`;
    btn.onclick = () => {
      loginEmail.value = u.email;
      loginPassword.value = "test1234";
    };
    demoUsersList.appendChild(btn);
  });
}

loginForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  loginError.textContent = "";
  const res = await fetch("/api/v1/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      email: loginEmail.value.trim(),
      password: loginPassword.value,
    }),
  });
  if (!res.ok) {
    loginError.textContent = "Invalid email or password.";
    return;
  }
  const data = await res.json();
  localStorage.setItem("access_token", data.access_token);
  localStorage.setItem("user_name", data.user.name);
  localStorage.setItem("user_email", data.user.email);
  enterOrdersScreen();
});

logoutBtn.addEventListener("click", () => {
  localStorage.removeItem("access_token");
  localStorage.removeItem("user_name");
  localStorage.removeItem("user_email");
  showView(loginView);
});

refreshOrdersBtn.addEventListener("click", () => loadOrders());

backBtn.addEventListener("click", async () => {
  selectedOrderId = null;
  isWaitingConfirm = false;
  setChatDisabled(false);
  agentHandoffBar.classList.add("hidden");
  await loadOrders();
  showView(appOrdersView);
});

toggleTicketsBtn.addEventListener("click", () => {
  ticketsDrawer.classList.toggle("hidden");
});

generalFaqBtn.addEventListener("click", () => {
  openGeneralFaqChat();
});

talkAgentBtn.addEventListener("click", () => {
  if (!isWaitingConfirm) return;
  agentHandoffBar.classList.add("hidden");
  sendConfirmation(true);
});

dismissHandoffBtn.addEventListener("click", () => {
  if (!isWaitingConfirm) return;
  agentHandoffBar.classList.add("hidden");
  sendConfirmation(false);
});

async function enterOrdersScreen() {
  userBadge.textContent = localStorage.getItem("user_name") || "";
  showView(appOrdersView);
  await loadOrders();
}

async function loadOrders() {
  const res = await fetch("/api/v1/orders", { headers: authHeaders() });
  if (res.status === 401) {
    logoutBtn.click();
    return;
  }
  const data = await res.json();
  currentOrders = data.orders || [];
  renderOrdersList();
}

function renderOrdersList() {
  ordersList.innerHTML = "";
  if (currentOrders.length === 0) {
    ordersList.innerHTML = '<p class="muted">No orders found.</p>';
    return;
  }
  currentOrders.forEach((o) => {
    const itemSummary = o.items.map((i) => `${i.name} ×${i.quantity}`).join(", ");
    const card = document.createElement("div");
    card.className = "order-card";
    card.innerHTML = `
      <div class="order-top">
        <span>${o.order_id}</span>
        <span class="badge ${o.status}">${o.status}</span>
      </div>
      <div class="order-meta">₹${o.total_amount_inr} · ${o.payment_method} (${o.payment_status})</div>
      <div class="order-meta">${itemSummary}</div>
      <div class="order-cta">Get Help with this order →</div>
    `;
    card.onclick = () => openOrderChat(o.order_id);
    ordersList.appendChild(card);
  });
}

async function openOrderChat(orderId) {
  selectedOrderId = orderId;
  threadId = generateThreadId();
  isWaitingConfirm = false;
  setChatDisabled(false);
  ticketsDrawer.classList.add("hidden");
  showView(chatView);

  const [detailRes, ticketRes] = await Promise.all([
    fetch(`/api/v1/orders/${orderId}`, { headers: authHeaders() }),
    fetch(`/api/v1/orders/${orderId}/tickets`, { headers: authHeaders() }),
  ]);

  if (detailRes.status === 401) {
    logoutBtn.click();
    return;
  }

  const details = await detailRes.json();
  const ticketData = ticketRes.ok ? await ticketRes.json() : { tickets: [] };

  activeOrderLabel.textContent = `${details.order_id} · ${details.status}`;
  orderBanner.classList.remove("hidden");
  orderBanner.innerHTML = `
    <span><strong>${details.order_id}</strong> · ₹${details.total_amount_inr} · ${details.payment_method}</span>
    <span class="badge ${details.status}">${details.status}</span>
  `;

  renderTicketsDrawer(ticketData.tickets || []);

  chatMessages.innerHTML = "";
  appendMessage("bot", `Hi! I have your ${details.order_id} details (${details.status}). How can I help?`);
  renderDynamicOptions(details.support_options || []);
}

async function refreshOrderContext() {
  if (!selectedOrderId) return;
  const [detailRes, ticketRes] = await Promise.all([
    fetch(`/api/v1/orders/${selectedOrderId}`, { headers: authHeaders() }),
    fetch(`/api/v1/orders/${selectedOrderId}/tickets`, { headers: authHeaders() }),
  ]);
  if (detailRes.ok) {
    const details = await detailRes.json();
    activeOrderLabel.textContent = `${details.order_id} · ${details.status}`;
    orderBanner.innerHTML = `
      <span><strong>${details.order_id}</strong> · ₹${details.total_amount_inr} · ${details.payment_method}</span>
      <span class="badge ${details.status}">${details.status}</span>
    `;
  }
  if (ticketRes.ok) {
    const ticketData = await ticketRes.json();
    renderTicketsDrawer(ticketData.tickets || []);
  }
}

function renderTicketsDrawer(tickets) {
  if (!tickets.length) {
    toggleTicketsBtn.classList.add("hidden");
    ticketsDrawer.innerHTML = "";
    return;
  }
  toggleTicketsBtn.classList.remove("hidden");
  toggleTicketsBtn.textContent = `Tickets (${tickets.length})`;
  ticketsDrawer.innerHTML = tickets
    .map(
      (t) =>
        `<div class="ticket-item"><strong>${t.ticket_id}</strong> [${t.ticket_type} · ${t.status}] — ${t.reason}</div>`
    )
    .join("");
}

function openGeneralFaqChat() {
  selectedOrderId = null;
  threadId = generateThreadId();
  isWaitingConfirm = false;
  setChatDisabled(false);
  orderBanner.classList.add("hidden");
  ticketsDrawer.classList.add("hidden");
  toggleTicketsBtn.classList.add("hidden");
  activeOrderLabel.textContent = "General Policy & Product FAQ";
  showView(chatView);
  chatMessages.innerHTML = "";
  appendMessage("bot", "Hi! Ask me anything about Let's Try policies, shipping, COD wallet refunds, or product allergens.");
  renderDynamicOptions([
    { label: "What is your refund policy?", message: "What is your refund policy?", button_intent: "POLICY_OR_PRODUCT_FAQ", action: "CHAT" },
    { label: "How do COD refunds work?", message: "How do COD refunds work?", button_intent: "POLICY_OR_PRODUCT_FAQ", action: "CHAT" },
    { label: "Which snacks are vegan and gluten-free?", message: "Which snacks are vegan and gluten-free?", button_intent: "POLICY_OR_PRODUCT_FAQ", action: "CHAT" },
  ]);
}

function renderDynamicOptions(options) {
  quickOptions.innerHTML = "";
  options.forEach((opt) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "option-btn";
    btn.textContent = opt.label;
    btn.onclick = () => {
      if (opt.action === "MAIN_MENU") {
        backBtn.click();
        return;
      }
      sendMessage(opt.message, opt.button_intent);
    };
    quickOptions.appendChild(btn);
  });
}

function formatSimpleMarkdown(text) {
  const escaped = text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
  return escaped.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
}

function appendMessage(role, text) {
  const div = document.createElement("div");
  div.className = "msg " + role;
  if (role === "bot") {
    div.innerHTML = formatSimpleMarkdown(text);
  } else {
    div.textContent = text;
  }
  chatMessages.appendChild(div);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return div;
}

function renderConfirmationCard(payload) {
  isWaitingConfirm = true;
  setChatDisabled(true);

  const actionName = payload.actions && payload.actions[0] ? payload.actions[0].name : "";
  if (actionName === "escalate_to_human") {
    agentHandoffBar.classList.remove("hidden");
    return;
  }

  const card = document.createElement("div");
  card.className = "confirm-card";
  card.innerHTML = `
    <div><strong>Confirmation Required</strong></div>
    <div style="margin-top:4px;">${payload.message}</div>
    <div class="confirm-actions">
      <button type="button" class="btn-approve">Approve</button>
      <button type="button" class="btn-reject">Reject</button>
    </div>
  `;
  const approveBtn = card.querySelector(".btn-approve");
  const rejectBtn = card.querySelector(".btn-reject");

  approveBtn.onclick = () => {
    approveBtn.disabled = true;
    rejectBtn.disabled = true;
    sendConfirmation(true);
  };
  rejectBtn.onclick = () => {
    approveBtn.disabled = true;
    rejectBtn.disabled = true;
    sendConfirmation(false);
  };

  chatMessages.appendChild(card);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

chatForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const text = chatInput.value.trim();
  if (!text || isWaitingConfirm) return;
  chatInput.value = "";
  sendMessage(text, null);
});

async function sendMessage(text, buttonIntent) {
  appendMessage("user", text);
  quickOptions.innerHTML = "";
  await consumeSseStream("/api/v1/chat/stream", {
    thread_id: threadId,
    message: text,
    selected_order_id: selectedOrderId,
    button_intent: buttonIntent,
  });
}

async function sendConfirmation(approved) {
  isWaitingConfirm = false;
  await consumeSseStream("/api/v1/chat/confirm", {
    thread_id: threadId,
    approved: approved,
  });
  setChatDisabled(false);
}

async function consumeSseStream(url, body) {
  const statusEl = appendMessage("status", "Connecting...");
  let botBubble = null;

  const res = await fetch(url, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(body),
  });

  if (res.status === 401) {
    logoutBtn.click();
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let currentEvent = "message";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const lines = buffer.split("\n");
    buffer = lines.pop();

    for (const line of lines) {
      if (line.startsWith("event:")) {
        currentEvent = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        const raw = line.slice(5).trim();
        if (!raw) continue;
        const data = JSON.parse(raw);

        if (currentEvent === "status") {
          statusEl.textContent = data.message;
        } else if (currentEvent === "token") {
          if (!botBubble) {
            statusEl.remove();
            botBubble = appendMessage("bot", "");
            botBubble.dataset.rawText = "";
          }
          botBubble.dataset.rawText += data.text;
          botBubble.innerHTML = formatSimpleMarkdown(botBubble.dataset.rawText);
          chatMessages.scrollTop = chatMessages.scrollHeight;
        } else if (currentEvent === "confirmation") {
          statusEl.remove();
          renderConfirmationCard(data);
        } else if (currentEvent === "error") {
          statusEl.remove();
          appendMessage("bot", "Error: " + data.message);
        } else if (currentEvent === "done") {
          if (statusEl.parentNode) statusEl.remove();
        }
      }
    }
  }

  await refreshOrderContext();
}

loadDemoUsers();
if (getToken()) {
  enterOrdersScreen();
}

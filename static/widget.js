(function () {
  // Production-ready backend URL auto-discovery
  const currentScript = document.currentScript;
  const BACKEND_URL = currentScript ? new URL(currentScript.src).origin : window.location.origin;

  // Inject CSS
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = BACKEND_URL + "/static/widget.css";
  document.head.appendChild(link);

  // Build HTML
  const container = document.createElement("div");
  container.innerHTML = `
    <div id="sh-chat-bubble" title="Chat with Superhouse">
      <svg viewBox="0 0 24 24"><path d="M20 2H4a2 2 0 0 0-2 2v18l4-4h14a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2z"/></svg>
    </div>
    <div id="sh-chat-window">
      <div id="sh-chat-header">
        <div style="width:36px;height:36px;border-radius:50%;background:#fff;display:flex;align-items:center;justify-content:center;flex-shrink:0;">
          <svg viewBox="0 0 24 24" style="width:22px;height:22px;fill:#1a3c6e"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 3c1.66 0 3 1.34 3 3s-1.34 3-3 3-3-1.34-3-3 1.34-3 3-3zm0 14.2a7.2 7.2 0 0 1-6-3.22c.03-1.99 4-3.08 6-3.08 1.99 0 5.97 1.09 6 3.08a7.2 7.2 0 0 1-6 3.22z"/></svg>
        </div>
        <div id="sh-chat-header-info">
          <strong>Superhouse Assistant</strong>
          <span>Online</span>
        </div>
        <button id="sh-close-btn">&#x2715;</button>
      </div>
      <div id="sh-messages"></div>
      <div id="sh-input-area">
        <input id="sh-input" type="text" placeholder="Type your message..." autocomplete="off" />
        <button id="sh-send-btn">
          <svg viewBox="0 0 24 24"><path d="M2 21l21-9L2 3v7l15 2-15 2z"/></svg>
        </button>
      </div>
    </div>
  `;
  document.body.appendChild(container);

  const bubble = document.getElementById("sh-chat-bubble");
  const chatWindow = document.getElementById("sh-chat-window");
  const closeBtn = document.getElementById("sh-close-btn");
  const messagesDiv = document.getElementById("sh-messages");
  const input = document.getElementById("sh-input");
  const sendBtn = document.getElementById("sh-send-btn");

  let isOpen = false;
  let greeted = false;

  function toggleChat() {
    isOpen = !isOpen;
    chatWindow.classList.toggle("open", isOpen);
    if (isOpen && !greeted) {
      addMessage("bot", "Hello! Welcome to Superhouse. How can I assist you today?");
      greeted = true;
    }
    if (isOpen) input.focus();
  }

  function addMessage(role, text) {
    const msg = document.createElement("div");
    msg.className = "sh-msg " + role;
    
    if (role === "bot") {
      // Escape HTML to prevent XSS, then replace markdown bold and newlines
      let safeText = text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
      let formattedText = safeText.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br>');
      msg.innerHTML = formattedText;
    } else {
      msg.textContent = text;
    }
    
    messagesDiv.appendChild(msg);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
  }

  function showTyping() {
    const typing = document.createElement("div");
    typing.className = "sh-typing";
    typing.id = "sh-typing-indicator";
    typing.innerHTML = "<span></span><span></span><span></span>";
    messagesDiv.appendChild(typing);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
  }

  function removeTyping() {
    const t = document.getElementById("sh-typing-indicator");
    if (t) t.remove();
  }

  async function sendMessage() {
    if (sendBtn.disabled) return; // Prevent overlapping requests if already waiting
    
    const text = input.value.trim();
    if (!text) return;
    
    addMessage("user", text);
    input.value = "";
    showTyping();
    sendBtn.disabled = true;
    input.disabled = true; // Disable input while waiting to prevent typo spam

    try {
      const res = await fetch(BACKEND_URL + "/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text })
      });
      const data = await res.json();
      removeTyping();
      
      if (!res.ok) {
        addMessage("bot", "I am currently undergoing maintenance. Please visit https://www.superhouse.in for details.");
        return;
      }
      
      addMessage("bot", data.reply || "I am currently undergoing maintenance. Please visit our website for details.");
    } catch (e) {
      removeTyping();
      addMessage("bot", "I am currently undergoing maintenance. Please try again or visit our website.");
    } finally {
      sendBtn.disabled = false;
      input.disabled = false;
      input.focus();
    }
  }

  bubble.addEventListener("click", toggleChat);
  closeBtn.addEventListener("click", toggleChat);
  sendBtn.addEventListener("click", sendMessage);
  input.addEventListener("keydown", function (e) {
    if (e.key === "Enter") sendMessage();
  });
})();

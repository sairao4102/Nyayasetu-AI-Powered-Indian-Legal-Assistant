async function sendMessage() {
  const input = document.getElementById("user-input");
  const chatBox = document.getElementById("chat-box");
  const typing = document.getElementById('typing-indicator');
  const userMessage = input.value.trim();

  if (!userMessage) return;

  // Show user message
  const userDiv = document.createElement("div");
  userDiv.classList.add("message", "user");
  userDiv.innerText = userMessage;
  chatBox.appendChild(userDiv);
  chatBox.scrollTop = chatBox.scrollHeight;

  input.value = "";

  // show typing indicator
  if (typing) { typing.style.display = 'flex'; }

  try {
    const sessionId = ensureSessionId();
    fetch("http://127.0.0.1:5000/history", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ role: "user", message: userMessage, ts: Date.now() / 1000, session_id: sessionId })
    }).catch(() => {});

    const response = await fetch("http://127.0.0.1:5000/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: userMessage })
    });

    const botDiv = document.createElement("div");
    botDiv.id = "bot-" + Date.now();
    botDiv.classList.add("message", "bot");
    botDiv.dataset.query = userMessage;
    chatBox.appendChild(botDiv);

    // try to stream response body if available
    let fullText = '';
    try {
      if (response.body && typeof response.body.getReader === 'function') {
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          const chunk = decoder.decode(value, { stream: true });
          fullText += chunk;
          botDiv.innerHTML = formatResponse(fullText);
          chatBox.scrollTop = chatBox.scrollHeight;
        }
        // try to parse JSON if the server sent a final JSON object
        try {
          const parsed = JSON.parse(fullText);
          fullText = parsed.answer || fullText;
          botDiv.innerHTML = formatResponse(fullText);
        } catch (e) {
          // not JSON — keep raw accumulated text
        }
      } else {
        // no streaming support, parse normally
        const data = await response.json();
        fullText = data.answer || (data.text || '');
        botDiv.innerHTML = formatResponse(fullText);
      }
    } catch (streamErr) {
      // fallback: attempt to read as text
      try {
        const txt = await response.text();
        fullText = txt;
        botDiv.innerHTML = formatResponse(fullText);
      } catch (e) {
        console.error('Response read failed', e);
      }
    }

    // Add copy button
    const copyBtn = document.createElement('button');
    copyBtn.className = 'copy-btn';
    copyBtn.textContent = '📋 Copy';
    copyBtn.onclick = () => copyToClipboard(fullText);
    botDiv.appendChild(copyBtn);

    // Add rating buttons
    addRatingButtons(botDiv, botDiv.id);

    // Add follow-up suggestion
    const followUpQ = extractFollowUpQuestion(fullText);
    addFollowUpSuggestion(botDiv, followUpQ);

    chatBox.scrollTop = chatBox.scrollHeight;

    // Save bot response to history (store raw text)
    fetch("http://127.0.0.1:5000/history", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ role: "bot", message: fullText, ts: Date.now() / 1000, session_id: sessionId })
    }).catch(() => {});

    // refresh sessions list in sidebar
    fetchSessions().catch(() => {});

    // (TTS removed) — no-op

  } catch (error) {
    console.error("Error:", error);
  } finally {
    if (typing) { typing.style.display = 'none'; }
  }
}


// Formatting bot responses (headings + bullet points)
function formatResponse(text) {
  return text
    .replace(/\*\*(.*?)\*\*/g, "<b>$1</b>")            // bold
    .replace(/### (.*?)(\n|$)/g, "<h4>$1</h4>")        // headings
    .replace(/\* (.*?)(\n|$)/g, "• $1<br>");           // bullet points
}

// ========================= 
// COPY TO CLIPBOARD FEATURE
// =========================
function copyToClipboard(text) {
  navigator.clipboard.writeText(text).then(() => {
    showNotification('✓ Copied to clipboard!');
  }).catch(err => {
    console.error('Failed to copy:', err);
  });
}

function showNotification(message) {
  const notif = document.createElement('div');
  notif.className = 'notification';
  notif.innerText = message;
  document.body.appendChild(notif);
  setTimeout(() => notif.remove(), 2000);
}

// ========================= 
// RATING SYSTEM FEATURE
// =========================
function rateAnswer(botDivId, rating) {
  const botDiv = document.getElementById(botDivId);
  const query = botDiv.dataset.query || 'Unknown';
  
  fetch('http://127.0.0.1:5000/rate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      answer_id: botDivId,
      rating: rating,
      query: query
    })
  }).then(res => {
    if (res.ok) {
      showNotification(rating === 1 ? '👍 Thanks for feedback!' : '👎 Thanks for feedback!');
      const ratingBtns = botDiv.querySelectorAll('.rate-btn');
      ratingBtns.forEach(btn => btn.disabled = true);
    }
  }).catch(err => console.error('Rating failed:', err));
}

function addRatingButtons(botDiv, botDivId) {
  const ratingDiv = document.createElement('div');
  ratingDiv.className = 'rating-buttons';
  ratingDiv.innerHTML = `
    <button class="rate-btn" onclick="rateAnswer('${botDivId}', 1)" title="This answer was helpful">👍 Helpful</button>
    <button class="rate-btn" onclick="rateAnswer('${botDivId}', -1)" title="This answer wasn't helpful">👎 Not Helpful</button>
  `;
  botDiv.appendChild(ratingDiv);
}

// ========================= 
// FOLLOW-UP SUGGESTIONS
// =========================
function extractFollowUpQuestion(answer) {
  const match = answer.match(/You might want to ask:(.*?)(?:\n|$)/);
  return match ? match[1].trim() : null;
}

function addFollowUpSuggestion(botDiv, followUpQ) {
  if (!followUpQ) return;
  
  const suggestDiv = document.createElement('div');
  suggestDiv.className = 'follow-up-suggestion';
  const safeQ = followUpQ.replace(/'/g, "\\'");
  suggestDiv.innerHTML = `
    <div class="follow-up-label">💡 Suggested next:</div>
    <button class="follow-up-btn" onclick="askFollowUp('${safeQ}')">${followUpQ}</button>
  `;
  botDiv.appendChild(suggestDiv);
}

function askFollowUp(question) {
  document.getElementById('user-input').value = question;
  sendMessage();
}


// ✅ UPDATED: Sidebar toggle + law image flow handling
function toggleSidebar() {
  const sidebar = document.getElementById("sidebar");

  sidebar.classList.toggle("active");
  document.body.classList.toggle("sidebar-open");
}





// Start a fresh chat
function startNewChat() {
  // create a new local session id and clear the chat box
  const newId = generateSessionId();
  localStorage.setItem('chat_session', newId);
  const chatBox = document.getElementById('chat-box');
  if (chatBox) chatBox.innerHTML = '';
  // refresh sessions list
  fetchSessions().catch(() => {});
}


// Optional About message (fixed target container)
function showAbout() {
  const chatBox = document.getElementById("chat-box");

  const botDiv = document.createElement("div");
  botDiv.classList.add("message", "bot");
  botDiv.innerHTML = `
    <h4>👋 Hello! I’m Nyayasetu</h4>
    <p>Your friendly AI legal assistant.</p>
    <ul>
      <li>📘 Explain Indian laws in simple terms</li>
      <li>⚖️ Cover Constitution, IPC, CrPC, RTI, and more</li>
      <li>🛡️ Help you understand rights and duties</li>
    </ul>
    <p><b>⚠️ Note:</b> I do not provide legal advice.</p>
  `;

  chatBox.appendChild(botDiv);
  chatBox.scrollTop = chatBox.scrollHeight;
}
function showDisclaimer() {
  alert(
    "Nyayasetu is an AI-powered legal information assistant.\n\n" +
    "It explains laws in simple language but does NOT provide legal advice.\n" +
    "For critical matters, consult an advocate or official legal authority."
  );
}


// -------------------- Session & Sidebar History --------------------
function generateSessionId() {
  return 's_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2,9);
}

function ensureSessionId() {
  let sid = localStorage.getItem('chat_session');
  if (!sid) {
    sid = generateSessionId();
    localStorage.setItem('chat_session', sid);
  }
  return sid;
}

async function fetchSessions() {
  try {
    const res = await fetch('http://127.0.0.1:5000/sessions');
    const json = await res.json();
    renderSessions(json.sessions || []);
  } catch (e) {
    // ignore
  }
}

function renderSessions(sessions) {
  const container = document.getElementById('chat-list');
  if (!container) return;
  container.innerHTML = '';
  if (!sessions.length) {
    container.innerHTML = '<div style="color:#777;padding:8px;font-size:13px">No chats yet</div>';
    return;
  }
  // Deduplicate sessions by session_id (keep the latest entry)
  const map = new Map();
  sessions.forEach(s => {
    const id = s.session_id || 'global';
    const existing = map.get(id);
    if (!existing) {
      map.set(id, s);
      return;
    }
    // prefer the entry with the newer timestamp or with a preview
    const existingTs = existing.last_ts || 0;
    const sTs = s.last_ts || 0;
    if (sTs > existingTs) {
      map.set(id, s);
    } else if (!existing.preview && s.preview) {
      map.set(id, s);
    }
  });

  const unique = Array.from(map.values()).sort((a, b) => (b.last_ts || 0) - (a.last_ts || 0));

  unique.forEach(s => {
    const el = document.createElement('div');
    el.style.padding = '8px 10px';
    el.style.margin = '6px 0';
    el.style.borderRadius = '8px';
    el.style.background = '#1f2937';
    el.style.color = '#fff';
    el.style.display = 'flex';
    el.style.justifyContent = 'space-between';
    el.style.alignItems = 'center';
    el.style.gap = '8px';
    el.title = s.preview || '';

    const time = s.last_ts ? new Date(s.last_ts * 1000).toLocaleString() : '';

    const chatContent = document.createElement('div');
    chatContent.style.flex = '1';
    chatContent.style.cursor = 'pointer';
    chatContent.innerHTML = `<div style="font-weight:600">${(s.preview||'New chat').slice(0,40)}</div><div style="font-size:12px;color:#ddd;margin-top:4px">${time} • ${s.count} msgs</div>`;
    chatContent.onclick = () => openSession(s.session_id);

    const deleteBtn = document.createElement('button');
    deleteBtn.innerHTML = '🗑️';
    deleteBtn.style.background = 'none';
    deleteBtn.style.border = 'none';
    deleteBtn.style.color = '#ff6b6b';
    deleteBtn.style.cursor = 'pointer';
    deleteBtn.style.fontSize = '16px';
    deleteBtn.style.padding = '4px 8px';
    deleteBtn.style.borderRadius = '4px';
    deleteBtn.style.transition = 'all 0.2s ease';
    deleteBtn.title = 'Delete this chat';
    deleteBtn.onclick = (e) => {
      e.stopPropagation();
      deleteSession(s.session_id);
    };
    deleteBtn.onmouseover = () => {
      deleteBtn.style.background = '#ff6b6b22';
      deleteBtn.style.transform = 'scale(1.15)';
    };
    deleteBtn.onmouseout = () => {
      deleteBtn.style.background = 'none';
      deleteBtn.style.transform = 'scale(1)';
    };

    el.appendChild(chatContent);
    el.appendChild(deleteBtn);
    container.appendChild(el);
  });
}

async function openSession(sessionId) {
  if (!sessionId) return;
  localStorage.setItem('chat_session', sessionId);
  await loadSessionIntoChat(sessionId);
}

async function deleteSession(sessionId) {
  if (!sessionId) return;
  
  // Confirm deletion
  if (!confirm('Are you sure you want to delete this chat?')) {
    return;
  }
  
  try {
    // Send delete request to backend
    const response = await fetch(`http://127.0.0.1:5000/history?session=${encodeURIComponent(sessionId)}`, {
      method: 'DELETE'
    });
    
    if (response.ok) {
      // If current session was deleted, start new chat
      const currentSession = localStorage.getItem('chat_session');
      if (currentSession === sessionId) {
        startNewChat();
      } else {
        // Just refresh the sessions list
        fetchSessions().catch(() => {});
      }
    }
  } catch (e) {
    console.error('Failed to delete session', e);
  }
}

async function loadSessionIntoChat(sessionId) {
  try {
    const res = await fetch(`http://127.0.0.1:5000/history?session=${encodeURIComponent(sessionId)}`);
    const json = await res.json();
    const hist = json.history || [];
    const chatBox = document.getElementById('chat-box');
    if (!chatBox) return;
    chatBox.innerHTML = '';
    hist.forEach(entry => {
        const div = document.createElement('div');
        const isUser = entry.role === 'user';
        div.classList.add('message', isUser ? 'user' : 'bot');

        if (isUser) {
          div.innerHTML = entry.message;
        } else {
          // assign an id so rating handlers have a stable target
          div.id = entry.id ? ('bot-' + entry.id) : ('bot-' + Date.now() + Math.random().toString(36).slice(2,6));
          div.dataset.query = entry.query || '';
          div.innerHTML = formatResponse(entry.message);

          // copy button for historical bot messages
          const copyBtn = document.createElement('button');
          copyBtn.className = 'copy-btn';
          copyBtn.textContent = '📋 Copy';
          copyBtn.onclick = () => copyToClipboard(entry.message);
          div.appendChild(copyBtn);

          // rating buttons
          addRatingButtons(div, div.id);

          // follow-up suggestion (if detected in the stored answer)
          const followUpQ = extractFollowUpQuestion(entry.message);
          addFollowUpSuggestion(div, followUpQ);
        }

        chatBox.appendChild(div);
    });
    chatBox.scrollTop = chatBox.scrollHeight;
  } catch (e) {
    console.error('Failed loading session', e);
  }
}

// load sessions when page opens
window.addEventListener('load', () => {
  ensureSessionId();
  fetchSessions();
  loadThemePreference();
  loadLanguagePreference();
  // wire language selector
  const langSel = document.getElementById('lang-select');
  if (langSel) {
    langSel.value = localStorage.getItem('nyayasetu-lang') || 'en';
    langSel.addEventListener('change', () => { localStorage.setItem('nyayasetu-lang', langSel.value); applyTranslations(); });
  }
  applyTranslations();
});

// ---------------------
// TRANSLATIONS (minimal)
// ---------------------
const TRANSLATIONS = {
  en: {
    newChat: '➕ New Chat',
    about: 'ℹ️ About Nyayasetu',
    laws: '📚 Laws Covered',
    rights: '🛡️ Fundamental Rights',
    dos: "✔ Do's and ✖ Don'ts",
    emergency: '🚨 Emergency Help',
    yourChats: 'Your chats',
    placeholder: 'Type your question here...',
    send: 'Send',
    suggested: '💡 Suggested next:'
  },
  hi: {
    newChat: '➕ नया चैट',
    about: 'ℹ️ Nyayasetu के बारे में',
    laws: '📚 कवर किए गए कानून',
    rights: '🛡️ मौलिक अधिकार',
    dos: '✔ करें और ✖ न करें',
    emergency: '🚨 आपातकालीन सहायता',
    yourChats: 'आपकी बातचीत',
    placeholder: 'यहाँ अपना प्रश्न टाइप करें...',
    send: 'भेजें',
    suggested: '💡 सुझाव:'
  }
};

function getSelectedLang() {
  return localStorage.getItem('nyayasetu-lang') || (document.getElementById('lang-select') && document.getElementById('lang-select').value) || 'en';
}

function applyTranslations() {
  const lang = getSelectedLang();
  const t = TRANSLATIONS[lang] || TRANSLATIONS.en;
  // sidebar menu items (by order)
  const lis = document.querySelectorAll('.sidebar ul li');
  if (lis && lis.length >= 6) {
    lis[0].innerText = t.newChat; lis[1].innerText = t.about; lis[2].innerText = t.laws; lis[3].innerText = t.rights; lis[4].innerText = t.dos; lis[5].innerText = t.emergency;
  }
  // Your chats label
  const yc = document.querySelector('.chat-section > div');
  if (yc) yc.innerText = t.yourChats;
  // placeholder and send button
  const inp = document.getElementById('user-input');
  if (inp) inp.placeholder = t.placeholder;
  const sendBtn = document.getElementById('send-btn');
  if (sendBtn) sendBtn.innerText = t.send;
}

function loadLanguagePreference() {
  const lang = localStorage.getItem('nyayasetu-lang') || 'en';
  const sel = document.getElementById('lang-select');
  if (sel) sel.value = lang;
}

// (microphone and TTS features removed for now)


// ========================= 
// DARK/LIGHT THEME TOGGLE
// =========================
function toggleTheme() {
  const body = document.body;
  const isDarkTheme = body.classList.toggle('dark-theme');
  const themeIcon = document.getElementById('theme-icon');
  const themeLabel = document.getElementById('theme-label');
  
  // Update icon and label
  if (isDarkTheme) {
    themeIcon.textContent = '☀️';
    themeLabel.textContent = 'Light Mode';
  } else {
    themeIcon.textContent = '🌙';
    themeLabel.textContent = 'Dark Mode';
  }
  
  // Save preference
  localStorage.setItem('nyayasetu-theme', isDarkTheme ? 'dark' : 'light');
}

function loadThemePreference() {
  const savedTheme = localStorage.getItem('nyayasetu-theme');
  const themeIcon = document.getElementById('theme-icon');
  const themeLabel = document.getElementById('theme-label');
  
  if (savedTheme === 'dark') {
    document.body.classList.add('dark-theme');
    themeIcon.textContent = '☀️';
    themeLabel.textContent = 'Light Mode';
  } else {
    themeIcon.textContent = '🌙';
    themeLabel.textContent = 'Dark Mode';
  }
}

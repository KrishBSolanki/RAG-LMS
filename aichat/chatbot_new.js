/**
 * Moodle AI Assistant — chatbot_new.js
 * Inject via:
 * <script src="/aichat/chatbot_new.js" defer></script>
 */

(function () {

  'use strict';

  /* ─────────────────────────────────────────────────────────────
     CONFIG
  ───────────────────────────────────────────────────────────── */

  const API = '/aichat/api.php';

  const TOKEN = 'x7kP9mQ2rT';

  const MAX_HISTORY = 20;

  /* ─────────────────────────────────────────────────────────────
     STATE
  ───────────────────────────────────────────────────────────── */

  let history = [];

  let busy = false;

  let open = false;

  /* ─────────────────────────────────────────────────────────────
     PAGE CONTEXT
  ───────────────────────────────────────────────────────────── */

  function getPageContext() {

    const url = window.location.href;

    const params = new URLSearchParams(window.location.search);

    const ctx = {
      url,
      page_type: 'generic',
      course_id: null,
      course_name: null,
      module_id: null,
      page_title: document.title,
      page_content: document.body.innerText.substring(0, 5000) // Added page content extraction
    };

    const cid = params.get('id') || params.get('courseid');

    if (cid) ctx.course_id = cid;

    if (/\/course\/view\.php/.test(url)) {
      ctx.page_type = 'course_home';
    }
    else if (/\/mod\/quiz/.test(url)) {
      ctx.page_type = 'quiz';
    }
    else if (/\/mod\/assign/.test(url)) {
      ctx.page_type = 'assignment';
    }
    else if (/\/mod\/forum/.test(url)) {
      ctx.page_type = 'forum';
    }
    else if (/\/mod\/resource/.test(url)) {
      ctx.page_type = 'resource';
    }
    else if (/\/grade\/report/.test(url)) {
      ctx.page_type = 'grades';
    }

    const h1 =
      document.querySelector('h1.h2')
      ||
      document.querySelector('.page-header-headings h1')
      ||
      document.querySelector('h1');

    if (h1) {
      ctx.page_title = h1.textContent.trim();
    }

    return ctx;
  }

  /* ─────────────────────────────────────────────────────────────
     SUGGESTIONS
  ───────────────────────────────────────────────────────────── */

  function getSuggestions(page_type) {

    const base = {

      course_home: [
        'Summarize this course',
        'What should I study first?',
        'Show learning path',
        'Explain course structure'
      ],

      quiz: [
        'How do I attempt this quiz?',
        'What topics does this quiz cover?',
        'Quiz tips & strategy',
        'Explain quiz concepts'
      ],

      assignment: [
        'Help me understand this assignment',
        'What are the submission requirements?',
        'How will this be graded?',
        'Give me a study plan'
      ],

      forum: [
        'How do discussions work?',
        'Help me write a forum reply',
        'Explain this discussion topic'
      ],

      grades: [
        'How are grades calculated?',
        'What should I improve?',
        'Explain grading system'
      ],

      resource: [
        'Summarize this resource',
        'Key takeaways',
        'Quiz me on this topic',
        'Related concepts'
      ],

      generic: [
        'How do I navigate Moodle?',
        'Find my courses',
        'What is due soon?',
        'Help me study'
      ]
    };

    return base[page_type] || base.generic;
  }

  /* ─────────────────────────────────────────────────────────────
     CSS
  ───────────────────────────────────────────────────────────── */

  const style = document.createElement('style');

  style.textContent = `

  #ai-fab{
    position:fixed;
    bottom:24px;
    right:24px;
    width:60px;
    height:60px;
    border-radius:50%;
    border:none;
    cursor:pointer;
    z-index:99999;
    background:linear-gradient(135deg,#7c3aed,#5b21b6);
    color:white;
    font-size:26px;
    box-shadow:0 8px 25px rgba(124,58,237,.35);
  }

  #ai-panel{
    position:fixed;
    bottom:95px;
    right:24px;
    width:390px;
    height:620px;
    background:white;
    border-radius:20px;
    overflow:hidden;
    display:none;
    flex-direction:column;
    z-index:99999;
    box-shadow:0 20px 60px rgba(0,0,0,.18);
    font-family:Segoe UI,sans-serif;
  }

  #ai-panel.open{
    display:flex;
  }

  .ai-header{
    background:linear-gradient(135deg,#7c3aed,#5b21b6);
    color:white;
    padding:16px;
    display:flex;
    align-items:center;
    gap:10px;
  }

  .ai-avatar{
    width:40px;
    height:40px;
    border-radius:50%;
    background:rgba(255,255,255,.2);
    display:flex;
    align-items:center;
    justify-content:center;
  }

  .ai-header h3{
    margin:0;
    font-size:16px;
  }

  .ai-header p{
    margin:0;
    font-size:12px;
    opacity:.8;
  }

  .ai-close{
    margin-left:auto;
    cursor:pointer;
    font-size:18px;
  }

  .ai-context{
    padding:8px 14px;
    font-size:12px;
    background:#f5f3ff;
    border-bottom:1px solid #e9d5ff;
    color:#6d28d9;
  }

  .ai-messages{
    flex:1;
    overflow-y:auto;
    padding:14px;
    display:flex;
    flex-direction:column;
    gap:12px;
    background:#fafafa;
  }

  .ai-msg{
    max-width:85%;
    display:flex;
    flex-direction:column;
  }

  .ai-msg.user{
    align-self:flex-end;
  }

  .ai-msg.bot{
    align-self:flex-start;
  }

  .ai-bubble{
    padding:12px 14px;
    border-radius:16px;
    font-size:14px;
    line-height:1.6;
  }

  .ai-msg.user .ai-bubble{
    background:linear-gradient(135deg,#7c3aed,#5b21b6);
    color:white;
    border-bottom-right-radius:4px;
  }

  .ai-msg.bot .ai-bubble{
    background:white;
    border:1px solid #e5e7eb;
    color:#111827;
    border-bottom-left-radius:4px;
  }

  .ai-time{
    font-size:10px;
    color:#9ca3af;
    margin-top:4px;
  }

  .ai-input{
    display:flex;
    gap:8px;
    padding:12px;
    border-top:1px solid #e5e7eb;
    background:white;
  }

  .ai-text{
    flex:1;
    resize:none;
    border:1px solid #d1d5db;
    border-radius:18px;
    padding:10px 14px;
    font-size:14px;
    outline:none;
  }

  .ai-send{
    width:42px;
    height:42px;
    border:none;
    border-radius:50%;
    background:linear-gradient(135deg,#7c3aed,#5b21b6);
    color:white;
    cursor:pointer;
    font-size:16px;
  }

  .ai-send:disabled{
    opacity:.5;
    cursor:not-allowed;
  }

  .ai-suggestions{
    display:flex;
    flex-wrap:wrap;
    gap:6px;
    padding:10px;
    border-top:1px solid #eee;
    background:white;
  }

  .ai-sug{
    border:1px solid #7c3aed;
    background:white;
    color:#7c3aed;
    border-radius:18px;
    padding:6px 12px;
    font-size:12px;
    cursor:pointer;
  }

  .ai-sug:hover{
    background:#f5f3ff;
  }

  .ai-typing{
    display:flex;
    gap:4px;
  }

  .ai-typing span{
    width:7px;
    height:7px;
    border-radius:50%;
    background:#999;
    animation:bounce 1.2s infinite;
  }

  .ai-typing span:nth-child(2){
    animation-delay:.2s;
  }

  .ai-typing span:nth-child(3){
    animation-delay:.4s;
  }

  @keyframes bounce{
    0%,80%,100%{
      transform:translateY(0);
    }
    40%{
      transform:translateY(-5px);
    }
  }

  @media(max-width:480px){

    #ai-panel{
      width:calc(100vw - 20px);
      right:10px;
      height:80vh;
    }

    #ai-fab{
      right:14px;
      bottom:14px;
    }
  }
  `;

  document.head.appendChild(style);

  /* ─────────────────────────────────────────────────────────────
     BUILD UI
  ───────────────────────────────────────────────────────────── */

  const fab = document.createElement('button');

  fab.id = 'ai-fab';

  fab.innerHTML = '🤖';

  const panel = document.createElement('div');

  panel.id = 'ai-panel';

  const ctx = getPageContext();

  panel.innerHTML = `

    <div class="ai-header">

      <div class="ai-avatar">🤖</div>

      <div>
        <h3>ZRTI AI Assistant</h3>
        <p>Powered by AI RAG Assistant</p>
      </div>

      <div class="ai-close" id="ai-close">✕</div>

    </div>

    <div class="ai-context">
      📍 ${ctx.page_title}
    </div>

    <div class="ai-messages" id="ai-messages"></div>

    <div class="ai-suggestions" id="ai-suggestions"></div>

    <div class="ai-input">

      <textarea
        id="ai-input"
        class="ai-text"
        placeholder="Ask anything about this course..."
        rows="1"
      ></textarea>

      <button class="ai-send" id="ai-send">➤</button>

    </div>
  `;

  document.body.appendChild(fab);

  document.body.appendChild(panel);

  /* ─────────────────────────────────────────────────────────────
     EVENTS
  ───────────────────────────────────────────────────────────── */

  fab.addEventListener('click', togglePanel);

  document
    .getElementById('ai-close')
    .addEventListener('click', togglePanel);

  document
    .getElementById('ai-send')
    .addEventListener('click', handleSend);

  document
    .getElementById('ai-suggestions')
    .addEventListener('click', e => {

      const btn = e.target.closest('.ai-sug');

      if (btn) {
        sendMessage(btn.dataset.msg);
      }
    });

  const input = document.getElementById('ai-input');

  input.addEventListener('keydown', e => {

    if (e.key === 'Enter' && !e.shiftKey) {

      e.preventDefault();

      handleSend();
    }
  });

  /* ─────────────────────────────────────────────────────────────
     PANEL
  ───────────────────────────────────────────────────────────── */

  function togglePanel() {

    open = !open;

    panel.classList.toggle('open', open);

    if (
      open
      &&
      document.getElementById('ai-messages').children.length === 0
    ) {

      addWelcomeMessage();

      renderSuggestions();
    }
  }

  /* ─────────────────────────────────────────────────────────────
     WELCOME
  ───────────────────────────────────────────────────────────── */

  function addWelcomeMessage() {

    renderBotMsg({

      message:
      `Hi! 👋 I'm your AI assistant for ZRTI-LMS.<br><br>
      I can:
      <ul>
        <li>Explain concepts</li>
        <li>Summarize lessons</li>
        <li>Create quizzes</li>
        <li>Help with assignments</li>
        <li>Guide you through Moodle</li>
      </ul>`

    });
  }

  /* ─────────────────────────────────────────────────────────────
     SEND
  ───────────────────────────────────────────────────────────── */

  function handleSend() {

    const text = input.value.trim();

    if (!text || busy) return;

    input.value = '';

    sendMessage(text);
  }

  async function sendMessage(text) {

    if (busy) return;

    busy = true;

    document.getElementById('ai-send').disabled = true;

    addUserBubble(text);

    history.push({
      role: 'user',
      content: text
    });

    if (history.length > MAX_HISTORY) {
      history = history.slice(-MAX_HISTORY);
    }

    const typingEl = showTyping();

    try {

      const payload = {

        token: TOKEN,

        messages: history,

        context: getPageContext()
      };

      console.log('[AI REQUEST]', payload);

      const res = await fetch(API, {

        method: 'POST',

        headers: {
          'Content-Type': 'application/json'
        },

        body: JSON.stringify(payload)
      });

      const data = await res.json();

      console.log('[AI RESPONSE]', data);

      typingEl.remove();

      if (
        data.ok
        &&
        data.response
      ) {

        const r = data.response;

        renderBotMsg(r);

        history.push({

          role: 'assistant',

          content:
            r.message
            ||
            ''
        });

      } else if (data.error) {

        renderBotMsg({
          message: `⚠️ ${data.error}`
        });

      } else {

        renderBotMsg({
          message: '⚠️ Unexpected response format.'
        });
      }

    } catch (e) {

      console.error('[AI CHAT ERROR]', e);

      typingEl.remove();

      renderBotMsg({
        message: '⚠️ Connection error. Server may be offline.'
      });
    }

    busy = false;

    document.getElementById('ai-send').disabled = false;

    scrollBottom();

    input.focus();
  }

  /* ─────────────────────────────────────────────────────────────
     MESSAGES
  ───────────────────────────────────────────────────────────── */

  function addUserBubble(text) {

    const wrap = document.createElement('div');

    wrap.className = 'ai-msg user';

    wrap.innerHTML = `
      <div class="ai-bubble">${escapeHtml(text)}</div>
      <div class="ai-time">${now()}</div>
    `;

    document
      .getElementById('ai-messages')
      .appendChild(wrap);

    scrollBottom();
  }

  function renderBotMsg(r) {

    const wrap = document.createElement('div');

    wrap.className = 'ai-msg bot';

    wrap.innerHTML = `
      <div class="ai-bubble">${formatText(r.message || '')}</div>
      <div class="ai-time">${now()}</div>
    `;

    document
      .getElementById('ai-messages')
      .appendChild(wrap);

    if (r.suggestions) {
      renderSuggestions(r.suggestions);
    }

    scrollBottom();
  }

  /* ─────────────────────────────────────────────────────────────
     TYPING
  ───────────────────────────────────────────────────────────── */

  function showTyping() {

    const wrap = document.createElement('div');

    wrap.className = 'ai-msg bot';

    wrap.innerHTML = `
      <div class="ai-bubble">
        <div class="ai-typing">
          <span></span>
          <span></span>
          <span></span>
        </div>
      </div>
    `;

    document
      .getElementById('ai-messages')
      .appendChild(wrap);

    scrollBottom();

    return wrap;
  }

  /* ─────────────────────────────────────────────────────────────
     SUGGESTIONS
  ───────────────────────────────────────────────────────────── */

  function renderSuggestions(custom = null) {

    const box =
      document.getElementById('ai-suggestions');

    const items =
      custom
      ||
      getSuggestions(getPageContext().page_type);

    box.innerHTML =
      items.map(s =>
        `<button class="ai-sug" data-msg="${escapeHtml(s)}">${escapeHtml(s)}</button>`
      ).join('');
  }

  /* ─────────────────────────────────────────────────────────────
     HELPERS
  ───────────────────────────────────────────────────────────── */

  function scrollBottom() {

    const msgs =
      document.getElementById('ai-messages');

    msgs.scrollTop = msgs.scrollHeight;
  }

  function now() {

    return new Date().toLocaleTimeString([], {

      hour: '2-digit',

      minute: '2-digit'
    });
  }

  function escapeHtml(text) {

    if (typeof text !== 'string') return '';

    return text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function formatText(text) {

    if (typeof text !== 'string') return '';

    text = text.replace(/\n/g, '<br>');

    text = text.replace(
      /\*\*(.*?)\*\*/g,
      '<strong>$1</strong>'
    );

    text = text.replace(
      /\*(.*?)\*/g,
      '<em>$1</em>'
    );

    return text;
  }

})();

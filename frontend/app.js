/**
 * StadiumIQ — Frontend Application Logic
 * FIFA World Cup 2026
 * =============================================
 * Handles: persona switching, chat, crowd dashboard,
 * navigation, sustainability, emergency broadcasts,
 * and real-time data polling.
 */

// ============================================================
// Configuration
// ============================================================
const CONFIG = {
  // Use relative /api when served from the same origin (Cloud Run)
  // Fall back to localhost:8000 when opening index.html directly during local dev
  API_BASE: (window.location.port === '' || window.location.port === '443' || window.location.port === '80')
    ? '/api'
    : window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1'
      ? '/api'
      : 'http://localhost:8000/api',
  CROWD_REFRESH_MS: 8000,
  SUSTAIN_REFRESH_MS: 15000,
  RECO_REFRESH_MS: 20000,
};

// ============================================================
// Application State
// ============================================================
const state = {
  persona: 'fan',
  chatHistory: [],
  isDemoMode: false,
  isTyping: false,
  accessibilityRoute: false,
  crowdData: null,
  sustainData: null,
  selectedLangs: new Set(['Spanish', 'French']),
};

// ============================================================
// DOM References
// ============================================================
const $ = (sel, ctx = document) => ctx.querySelector(sel);
const $$ = (sel, ctx = document) => [...ctx.querySelectorAll(sel)];

const dom = {
  demoBanner: $('#demo-banner'),
  chatMessages: $('#chat-messages'),
  chatInput: $('#chat-input'),
  sendBtn: $('#send-btn'),
  typingIndicator: $('#typing-indicator'),
  suggestions: $('#suggestions'),
  densityNumber: $('#density-number'),
  densityPhase: $('#density-phase'),
  densityFill: $('#density-ring-fill'),
  zoneList: $('#zone-list'),
  alertsList: $('#alerts-list'),
  aiRecoText: $('#ai-reco-text'),
  navDirections: $('#nav-directions'),
  stepsContainer: $('#steps-container'),
  navTip: $('#nav-tip'),
  sustainGrid: $('#sustain-grid'),
  progressFill: $('#progress-fill'),
  progressPct: $('#progress-pct'),
  modal: $('#emergency-modal'),
  modalOverlay: $('#modal-overlay'),
  alertText: $('#alert-text'),
  translatedPreview: $('#translated-preview'),
  translatedText: $('#translated-text'),
  toast: $('#toast'),
};

// ============================================================
// Persona Configurations
// ============================================================
const PERSONAS = {
  fan: {
    emoji: '⚽',
    name: 'Fan',
    color: '#4F8EF7',
    suggestions: [
      '🗺️ Find my seat (Section 214)',
      '🍔 Nearest food & drinks',
      '🚇 Best transport to stadium',
      '🚻 Where are the restrooms?',
      '🛍️ Where is the FIFA store?',
    ],
  },
  organizer: {
    emoji: '📊',
    name: 'Organizer',
    color: '#F59E0B',
    suggestions: [
      '📊 Current crowd situation report',
      '🔀 How to reduce Gate A congestion?',
      '🌧️ Bad weather contingency plan',
      '👥 Staffing recommendation for halftime',
      '📢 Draft evacuation announcement',
    ],
  },
  staff: {
    emoji: '👷',
    name: 'Staff',
    color: '#10B981',
    suggestions: [
      '🆘 Lost child protocol',
      '🩺 Medical emergency steps',
      '🚫 What items are prohibited?',
      '📻 Radio channel assignments',
      '💊 Where is the nearest AED?',
    ],
  },
  accessibility: {
    emoji: '♿',
    name: 'Accessibility',
    color: '#A855F7',
    suggestions: [
      '♿ Wheelchair route to Section 108',
      '🛗 Elevator locations Level 2',
      '👂 Hearing loop service points',
      '🐕 Guide dog relief area',
      '🍽️ Allergen-free food options',
    ],
  },
};

// ============================================================
// Utility: Simple markdown renderer
// ============================================================
function renderMarkdown(text) {
  return text
    // Bold: **text**
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    // Italic: *text*
    .replace(/(?<!\*)\*(?!\*)(.*?)(?<!\*)\*(?!\*)/g, '<em>$1</em>')
    // Newlines to <br>
    .replace(/\n/g, '<br>')
    // Bullet points: • or - at start of line
    .replace(/<br>([•\-]) /g, '<br>• ')
    // Numbered list-ish: 1. 2. 3.
    .replace(/<br>(\d+)\. /g, '<br>$1. ');
}

// ============================================================
// Utility: Toast notification
// ============================================================
function showToast(msg, type = 'success') {
  dom.toast.textContent = msg;
  dom.toast.className = `toast ${type === 'error' ? 'error' : ''} visible`;
  setTimeout(() => { dom.toast.classList.remove('visible'); }, 3500);
}

// ============================================================
// Utility: Format time
// ============================================================
function formatTime(date = new Date()) {
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

// ============================================================
// API Calls
// ============================================================
async function apiPost(endpoint, body) {
  const res = await fetch(`${CONFIG.API_BASE}${endpoint}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

async function apiGet(endpoint) {
  const res = await fetch(`${CONFIG.API_BASE}${endpoint}`);
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

// ============================================================
// PERSONA SWITCHER
// ============================================================
function initPersonaSwitcher() {
  $$('.persona-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const persona = btn.dataset.persona;
      switchPersona(persona);
    });
  });
}

function switchPersona(persona) {
  if (state.persona === persona) return;
  state.persona = persona;
  state.chatHistory = [];

  // Update button states
  $$('.persona-btn').forEach(b => b.classList.toggle('active', b.dataset.persona === persona));

  const cfg = PERSONAS[persona];

  // Update chat header
  $('#chat-persona-badge').textContent = cfg.emoji;
  $('#chat-persona-name').textContent = `${cfg.name} Assistant`;

  // Update badge color
  const badge = $('#chat-persona-badge');
  badge.style.background = `rgba(${hexToRgb(cfg.color)}, 0.15)`;
  badge.style.borderColor = `rgba(${hexToRgb(cfg.color)}, 0.35)`;

  // Clear chat and add welcome
  dom.chatMessages.innerHTML = '';

  addMessage(
    'assistant',
    `${cfg.emoji} You're now in **${cfg.name}** mode. I'm your StadiumIQ assistant for FIFA World Cup 2026. How can I help you today?`,
  );

  // Update suggestions
  updateSuggestions(cfg.suggestions);

  showToast(`Switched to ${cfg.name} mode`);
}

function hexToRgb(hex) {
  const r = parseInt(hex.slice(1,3), 16);
  const g = parseInt(hex.slice(3,5), 16);
  const b = parseInt(hex.slice(5,7), 16);
  return `${r}, ${g}, ${b}`;
}

function updateSuggestions(suggestions) {
  dom.suggestions.innerHTML = '';
  suggestions.slice(0, 4).forEach(s => {
    const chip = document.createElement('button');
    chip.className = 'suggestion-chip';
    chip.textContent = s;
    chip.addEventListener('click', () => {
      dom.chatInput.value = s.replace(/^[^\s]+ /, ''); // strip emoji
      sendMessage();
    });
    dom.suggestions.appendChild(chip);
  });
}

// ============================================================
// CHAT
// ============================================================
function initChat() {
  dom.sendBtn.addEventListener('click', sendMessage);
  dom.chatInput.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });
  dom.chatInput.addEventListener('input', () => {
    dom.chatInput.style.height = 'auto';
    dom.chatInput.style.height = Math.min(dom.chatInput.scrollHeight, 120) + 'px';
  });
}

async function sendMessage() {
  const text = dom.chatInput.value.trim();
  if (!text || state.isTyping) return;

  dom.chatInput.value = '';
  dom.chatInput.style.height = 'auto';

  addMessage('user', text);
  state.chatHistory.push({ role: 'user', content: text });

  showTyping(true);
  dom.sendBtn.disabled = true;

  try {
    const data = await apiPost('/chat', {
      message: text,
      persona: state.persona,
      history: state.chatHistory.slice(-10), // Last 10 messages for context
    });

    showTyping(false);
    addMessage('assistant', data.response);
    state.chatHistory.push({ role: 'assistant', content: data.response });

    // Show demo banner on first demo response
    if (data.demo_mode && !state.isDemoMode) {
      state.isDemoMode = true;
      if (dom.demoBanner) dom.demoBanner.classList.add('visible');
    }
  } catch (err) {
    showTyping(false);
    addMessage('assistant', `⚠️ I couldn't reach the server. Make sure the backend is running on port 8000.\n\nError: ${err.message}`);
  } finally {
    dom.sendBtn.disabled = false;
    dom.chatInput.focus();
  }
}

function addMessage(role, text) {
  const cfg = PERSONAS[state.persona];
  const isUser = role === 'user';

  const wrapper = document.createElement('div');
  wrapper.className = `message ${role}`;

  const avatar = document.createElement('div');
  avatar.className = 'msg-avatar';
  avatar.textContent = isUser ? '👤' : cfg.emoji;

  const bubble = document.createElement('div');
  bubble.className = 'msg-bubble';
  bubble.innerHTML = renderMarkdown(text);

  const time = document.createElement('div');
  time.className = 'msg-time';
  time.textContent = formatTime();

  const inner = document.createElement('div');
  inner.style.maxWidth = '78%';

  inner.appendChild(bubble);
  inner.appendChild(time);

  if (isUser) {
    wrapper.appendChild(inner);
    wrapper.appendChild(avatar);
  } else {
    wrapper.appendChild(avatar);
    wrapper.appendChild(inner);
  }

  dom.chatMessages.appendChild(wrapper);
  dom.chatMessages.scrollTop = dom.chatMessages.scrollHeight;
}

function showTyping(visible) {
  state.isTyping = visible;
  dom.typingIndicator.classList.toggle('visible', visible);
  if (visible) dom.chatMessages.scrollTop = dom.chatMessages.scrollHeight;
}

// ============================================================
// CROWD DASHBOARD
// ============================================================
async function fetchCrowdData() {
  try {
    const data = await apiGet('/crowd');
    state.crowdData = data;
    renderCrowdDashboard(data);
    updateQuickStats(data);
  } catch (err) {
    console.warn('Crowd data unavailable:', err.message);
    renderCrowdFallback();
  }
}

function renderCrowdDashboard(data) {
  const density = data.overall_density;
  const pct = Math.round(density * 100);

  // Ring chart
  const circumference = 2 * Math.PI * 38; // r=38
  const offset = circumference * (1 - density);
  dom.densityFill.style.strokeDasharray = circumference;
  dom.densityFill.style.strokeDashoffset = offset;

  // Color
  const color = density >= 0.9 ? '#EF4444' : density >= 0.75 ? '#F97316' : density >= 0.5 ? '#F59E0B' : '#10B981';
  dom.densityFill.style.stroke = color;
  dom.densityNumber.style.color = color;
  dom.densityNumber.textContent = `${pct}%`;
  dom.densityPhase.textContent = data.match_phase;

  // Zone list
  dom.zoneList.innerHTML = '';
  data.zones.forEach(zone => {
    const item = document.createElement('div');
    item.className = `zone-item ${zone.status === 'CRITICAL' ? 'critical' : ''}`;
    item.innerHTML = `
      <div class="zone-dot" style="background:${zone.color}"></div>
      <div class="zone-name" title="${zone.name}">${zone.name}</div>
      <div class="zone-pct">${zone.density_pct}</div>
    `;
    dom.zoneList.appendChild(item);
  });

  // Alerts
  dom.alertsList.innerHTML = '';
  const alerts = data.alerts || [];
  if (alerts.length === 0) {
    dom.alertsList.innerHTML = '<div class="alert-item NONE">✅ No active alerts</div>';
  } else {
    alerts.forEach(alert => {
      const div = document.createElement('div');
      div.className = `alert-item ${alert.level}`;
      div.textContent = alert.message;
      dom.alertsList.appendChild(div);
    });
  }

  // Update quick stats
  const critCount = data.critical_zones?.length || 0;
  $('#stat-occupancy').textContent = data.total_occupancy?.toLocaleString() || '—';
  $('#stat-capacity').textContent = `${pct}%`;
  $('#stat-capacity').className = `stat-value ${pct >= 90 ? 'critical' : pct >= 75 ? 'warn' : 'good'}`;
  $('#stat-phase').textContent = data.match_phase;
  $('#stat-alerts').textContent = critCount === 0 ? '✅ None' : `⚠️ ${critCount} zones`;
  $('#stat-alerts').className = `stat-value ${critCount > 0 ? 'critical' : 'good'}`;
}

function renderCrowdFallback() {
  dom.densityNumber.textContent = '—';
  dom.densityPhase.textContent = 'Offline';
  dom.zoneList.innerHTML = '<div class="alert-item NONE">Start backend to see live crowd data</div>';
  dom.alertsList.innerHTML = '<div class="alert-item NONE">Backend offline</div>';
}

function updateQuickStats(data) {
  // Called from renderCrowdDashboard
}

async function fetchAIRecommendation() {
  try {
    const data = await apiGet('/crowd/recommendation');
    dom.aiRecoText.innerHTML = renderMarkdown(data.recommendation);
  } catch (err) {
    dom.aiRecoText.textContent = 'Start the backend server to enable AI recommendations.';
  }
}

// ============================================================
// NAVIGATION
// ============================================================
function initNavigation() {
  // Accessibility toggle
  const toggleSwitch = $('#a11y-toggle');
  toggleSwitch.addEventListener('click', () => {
    state.accessibilityRoute = !state.accessibilityRoute;
    toggleSwitch.classList.toggle('on', state.accessibilityRoute);
  });

  // Navigate button
  $('#navigate-btn').addEventListener('click', handleNavigate);

  // Quick location fills
  $$('.quick-loc').forEach(btn => {
    btn.addEventListener('click', () => {
      $('#from-input').value = btn.dataset.from || $('#from-input').value;
      $('#to-input').value = btn.dataset.to || $('#to-input').value;
    });
  });
}

async function handleNavigate() {
  const from = $('#from-input').value.trim();
  const to = $('#to-input').value.trim();
  if (!from || !to) {
    showToast('Please enter both start and destination locations', 'error');
    return;
  }

  const btn = $('#navigate-btn');
  btn.textContent = '⏳ Calculating...';
  btn.disabled = true;

  try {
    const data = await apiPost('/navigate', {
      from_location: from,
      to_location: to,
      accessibility: state.accessibilityRoute,
    });

    renderDirections(data.directions);
  } catch (err) {
    showToast('Navigation unavailable. Is the backend running?', 'error');
  } finally {
    btn.textContent = '🧭 Get Directions';
    btn.disabled = false;
  }
}

function renderDirections(directions) {
  dom.navDirections.classList.add('visible');
  dom.stepsContainer.innerHTML = '';

  directions.steps.forEach((step, i) => {
    const stepEl = document.createElement('div');
    stepEl.className = 'direction-step';
    stepEl.style.animationDelay = `${i * 0.06}s`;
    stepEl.innerHTML = `
      <div class="step-num">${i + 1}</div>
      <div class="step-text">${renderMarkdown(step)}</div>
    `;
    dom.stepsContainer.appendChild(stepEl);
  });

  dom.navTip.innerHTML = `
    🕐 <strong>Est. walk time:</strong> ${directions.estimated_time}
    ${directions.tip ? `<br>${directions.tip}` : ''}
  `;

  dom.navDirections.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// ============================================================
// SUSTAINABILITY
// ============================================================
async function fetchSustainabilityData() {
  try {
    const data = await apiGet('/sustainability');
    state.sustainData = data;
    renderSustainability(data);
  } catch (err) {
    console.warn('Sustainability data unavailable:', err.message);
  }
}

function renderSustainability(data) {
  const cards = [
    { icon: '⚡', value: `${data.energy.renewable_pct}%`, label: 'Renewable Energy' },
    { icon: '♻️', value: `${data.waste.recycling_rate_pct}%`, label: 'Recycling Rate' },
    { icon: '💧', value: `${data.water.conservation_pct}%`, label: 'Water Saved' },
    { icon: '🚌', value: `${data.transport.public_transit_pct}%`, label: 'Public Transit' },
  ];

  dom.sustainGrid.innerHTML = cards.map(c => `
    <div class="sustain-card fade-in">
      <div class="sustain-icon">${c.icon}</div>
      <div class="sustain-value">${c.value}</div>
      <div class="sustain-label">${c.label}</div>
    </div>
  `).join('');

  const progress = data.goal_2030_progress_pct;
  dom.progressFill.style.width = `${progress}%`;
  dom.progressPct.textContent = `${progress}%`;
}

// ============================================================
// TABS
// ============================================================
function initTabs() {
  $$('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const tab = btn.dataset.tab;
      $$('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
      $$('.tab-content').forEach(c => c.classList.toggle('active', c.dataset.tab === tab));

      // Lazy-load data when tab is opened
      if (tab === 'sustainability' && !state.sustainData) {
        fetchSustainabilityData();
      }
    });
  });
}

// ============================================================
// EMERGENCY BROADCAST MODAL
// ============================================================
function initEmergencyModal() {
  $('#fab-emergency').addEventListener('click', () => openModal());
  $('#modal-close').addEventListener('click', () => closeModal());
  dom.modalOverlay.addEventListener('click', e => {
    if (e.target === dom.modalOverlay) closeModal();
  });

  // Language chip selection
  $$('.lang-chip').forEach(chip => {
    const lang = chip.dataset.lang;
    if (state.selectedLangs.has(lang)) chip.classList.add('selected');
    chip.addEventListener('click', () => {
      chip.classList.toggle('selected');
      if (state.selectedLangs.has(lang)) {
        state.selectedLangs.delete(lang);
      } else {
        state.selectedLangs.add(lang);
      }
    });
  });

  // Translate preview
  $('#translate-btn').addEventListener('click', handleTranslate);

  // Broadcast
  $('#broadcast-btn').addEventListener('click', handleBroadcast);
}

function openModal() {
  dom.modalOverlay.classList.add('open');
  dom.alertText.focus();
}

function closeModal() {
  dom.modalOverlay.classList.remove('open');
  dom.translatedPreview.classList.remove('visible');
}

async function handleTranslate() {
  const text = dom.alertText.value.trim();
  if (!text) { showToast('Enter alert text first', 'error'); return; }
  if (state.selectedLangs.size === 0) { showToast('Select at least one language', 'error'); return; }

  const lang = [...state.selectedLangs][0];

  const btn = $('#translate-btn');
  btn.textContent = 'Translating...';
  btn.disabled = true;

  try {
    const data = await apiPost('/translate', {
      text,
      target_language: lang,
    });
    dom.translatedPreview.classList.add('visible');
    $('#translated-lang').textContent = lang;
    dom.translatedText.textContent = data.translated;
  } catch (err) {
    showToast('Translation unavailable. Is backend running?', 'error');
  } finally {
    btn.textContent = '🌐 Preview Translation';
    btn.disabled = false;
  }
}

function handleBroadcast() {
  const text = dom.alertText.value.trim();
  if (!text) { showToast('Enter alert text first', 'error'); return; }
  closeModal();
  showToast(`🚨 Alert broadcast to all ${state.selectedLangs.size} language channels`);
  // In production: POST to broadcast endpoint / PA system API
}

// ============================================================
// AI RECOMMENDATION refresh
// ============================================================
function initAIRecommendation() {
  $('#reco-refresh-btn').addEventListener('click', fetchAIRecommendation);
}

// ============================================================
// POLLING — Real-time data refresh
// ============================================================
function startPolling() {
  fetchCrowdData();
  fetchAIRecommendation();

  setInterval(fetchCrowdData, CONFIG.CROWD_REFRESH_MS);
  setInterval(fetchAIRecommendation, CONFIG.RECO_REFRESH_MS);
  setInterval(fetchSustainabilityData, CONFIG.SUSTAIN_REFRESH_MS);
}

// ============================================================
// CLOCK
// ============================================================
function startClock() {
  function tick() {
    const el = $('#live-time');
    if (el) {
      el.textContent = new Date().toLocaleTimeString([], {
        hour: '2-digit', minute: '2-digit', second: '2-digit',
      });
    }
  }
  tick();
  setInterval(tick, 1000);
}

// ============================================================
// INIT
// ============================================================
function init() {
  initPersonaSwitcher();
  initChat();
  initTabs();
  initNavigation();
  initEmergencyModal();
  initAIRecommendation();
  startPolling();
  startClock();

  // Load initial suggestions for default persona
  updateSuggestions(PERSONAS[state.persona].suggestions);

  // Welcome message
  addMessage(
    'assistant',
    `⚽ Welcome to **StadiumIQ** — your AI-powered companion for FIFA World Cup 2026!\n\nI'm ready to help you with navigation, crowd insights, transport, accessibility, and more.\n\nChoose a persona on the left to get started, or just ask me anything!`,
  );

  console.log('%c⚽ StadiumIQ Active', 'color:#4F8EF7;font-weight:bold;font-size:16px');
  console.log('%cFIFA World Cup 2026 | GenAI Stadium Intelligence', 'color:#8B9DC3');
}

document.addEventListener('DOMContentLoaded', init);

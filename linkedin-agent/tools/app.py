from __future__ import annotations


def build_app_html() -> str:
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>LinkedIn Agent</title>
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  :root {
    --zinc-900: #18181b;
    --zinc-700: #3f3f46;
    --zinc-500: #71717a;
    --zinc-400: #a1a1aa;
    --zinc-300: #d4d4d8;
    --zinc-200: #e4e4e7;
    --zinc-100: #f4f4f5;
    --zinc-50:  #fafafa;
    --white:    #ffffff;
    --green-100: #dcfce7;
    --green-700: #15803d;
    --yellow-100: #fef9c3;
    --yellow-700: #a16207;
    --red-600: #dc2626;
    --blue-600: #2563eb;
  }

  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    background: var(--zinc-50);
    color: var(--zinc-900);
    font-size: 14px;
    line-height: 1.5;
    min-height: 100vh;
  }

  /* Top bar */
  .topbar {
    position: sticky; top: 0; z-index: 100;
    background: var(--white);
    border-bottom: 1px solid var(--zinc-200);
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 24px; height: 52px;
  }
  .topbar-title { font-size: 15px; font-weight: 600; letter-spacing: -0.01em; }
  .topbar-actions { display: flex; gap: 8px; align-items: center; }

  /* Buttons */
  .btn {
    border: none; border-radius: 6px; cursor: pointer;
    font-size: 13px; font-weight: 500; padding: 6px 14px;
    transition: background 0.15s; font-family: inherit;
  }
  .btn-ghost { background: transparent; color: var(--zinc-700); }
  .btn-ghost:hover { background: var(--zinc-100); }
  .btn-dark { background: var(--zinc-900); color: var(--white); }
  .btn-dark:hover { background: var(--zinc-700); }
  .btn-dark:disabled { opacity: 0.4; cursor: not-allowed; }
  .btn-outline { background: var(--white); border: 1px solid var(--zinc-300); color: var(--zinc-700); }
  .btn-outline:hover { background: var(--zinc-50); }

  /* Main layout */
  .main { max-width: 720px; margin: 0 auto; padding: 32px 24px; }

  /* Settings card */
  .settings-card {
    background: var(--white);
    border: 1px solid var(--zinc-200);
    border-radius: 10px;
    padding: 24px;
    margin-bottom: 20px;
    display: none;
  }
  .settings-card.open { display: block; }
  .settings-card h2 {
    font-size: 15px; font-weight: 600; margin-bottom: 20px;
    color: var(--zinc-900);
  }

  .field-grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 14px; margin-bottom: 14px; }
  .field-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 14px; }
  .field-grid-1 { margin-bottom: 14px; }

  .field { display: flex; flex-direction: column; gap: 5px; }
  .field label {
    font-size: 11px; font-weight: 600; color: var(--zinc-400);
    text-transform: uppercase; letter-spacing: 0.06em;
  }
  .field input, .field select, .field textarea {
    border: 1px solid var(--zinc-200); border-radius: 6px;
    padding: 8px 10px; font-size: 13px; color: var(--zinc-900);
    background: var(--white); outline: none;
    transition: border-color 0.15s; font-family: inherit;
  }
  .field input:focus, .field select:focus, .field textarea:focus { border-color: var(--zinc-400); }
  .field textarea { resize: vertical; min-height: 88px; line-height: 1.6; }

  .settings-footer { display: flex; justify-content: flex-start; padding-top: 8px; }

  /* Compose card */
  .compose-card {
    background: var(--white);
    border: 1px solid var(--zinc-200);
    border-radius: 10px;
    padding: 16px 18px;
    margin-bottom: 20px;
  }
  .compose-textarea {
    width: 100%; border: none; outline: none;
    font-size: 14px; color: var(--zinc-700);
    font-family: inherit; line-height: 1.6;
    resize: none; min-height: 72px;
    background: transparent;
  }
  .compose-textarea::placeholder { color: var(--zinc-400); }
  .compose-footer {
    display: flex; align-items: center; justify-content: space-between;
    padding-top: 12px; border-top: 1px solid var(--zinc-100); margin-top: 8px;
  }
  .compose-footer select {
    border: 1px solid var(--zinc-200); border-radius: 6px;
    padding: 6px 10px; font-size: 13px; background: var(--white);
    color: var(--zinc-700); outline: none; cursor: pointer; font-family: inherit;
  }

  /* Loading */
  .loading {
    display: flex; flex-direction: column; align-items: center;
    gap: 14px; padding: 48px 0; color: var(--zinc-500);
  }
  .spinner {
    width: 26px; height: 26px;
    border: 2.5px solid var(--zinc-200); border-top-color: var(--zinc-900);
    border-radius: 50%; animation: spin 0.7s linear infinite;
  }
  @keyframes spin { to { transform: rotate(360deg); } }
  .loading-step { font-size: 13px; }

  /* Error */
  .error-box {
    background: #fff1f1; border: 1px solid #fecaca; border-radius: 8px;
    padding: 14px 16px; color: #991b1b; margin-bottom: 20px;
    display: flex; align-items: center; gap: 12px;
  }
  .error-msg { flex: 1; font-size: 13px; line-height: 1.5; }

  /* Research brief */
  .section-toggle {
    display: flex; align-items: center; justify-content: space-between;
    padding: 14px 0; cursor: pointer; border-bottom: 1px solid var(--zinc-200);
    margin-bottom: 16px; user-select: none;
  }
  .section-toggle h3 {
    font-size: 12px; font-weight: 600; color: var(--zinc-500);
    text-transform: uppercase; letter-spacing: 0.07em;
  }
  .chevron { color: var(--zinc-400); font-size: 11px; transition: transform 0.2s; }
  .section-toggle.closed .chevron { transform: rotate(-90deg); }
  .collapsible { overflow: hidden; transition: max-height 0.3s ease; }
  .collapsible.closed { max-height: 0 !important; }

  .brief-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 14px; }
  .brief-item {
    background: var(--white); border: 1px solid var(--zinc-200);
    border-radius: 8px; padding: 12px 14px;
  }
  .brief-item h4 {
    font-size: 11px; font-weight: 600; color: var(--zinc-400);
    text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 6px;
  }
  .brief-item ul { padding-left: 14px; }
  .brief-item li, .brief-item p { font-size: 12px; color: var(--zinc-600, #52525b); line-height: 1.6; }
  .brief-summary {
    background: var(--zinc-100); border-radius: 8px;
    padding: 12px 14px; font-size: 13px; color: var(--zinc-700);
    line-height: 1.6; margin-bottom: 16px;
  }

  /* Posts header */
  .posts-label {
    font-size: 12px; font-weight: 600; color: var(--zinc-500);
    text-transform: uppercase; letter-spacing: 0.07em;
    padding: 14px 0; border-bottom: 1px solid var(--zinc-200); margin-bottom: 18px;
  }

  /* Post card */
  .post-card {
    background: var(--white); border: 1px solid var(--zinc-200);
    border-radius: 10px; overflow: hidden; margin-bottom: 18px;
  }
  .post-image { width: 100%; aspect-ratio: 1200/627; object-fit: cover; display: block; }
  .post-image-placeholder {
    width: 100%; aspect-ratio: 1200/627; background: var(--zinc-100);
    display: flex; align-items: center; justify-content: center;
    color: var(--zinc-400); font-size: 12px;
  }
  .post-body { padding: 16px 18px; }

  .badges { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 12px; }
  .badge {
    display: inline-flex; align-items: center; border-radius: 4px;
    padding: 2px 8px; font-size: 11px; font-weight: 500;
  }
  .badge-green { background: var(--green-100); color: var(--green-700); }
  .badge-yellow { background: var(--yellow-100); color: var(--yellow-700); }
  .badge-gray { background: var(--zinc-100); color: var(--zinc-500); }

  .post-hook { font-size: 15px; font-weight: 600; line-height: 1.4; margin-bottom: 10px; }

  .toggle-link {
    font-size: 12px; color: var(--zinc-400); cursor: pointer;
    user-select: none; margin-bottom: 8px; display: inline-block;
  }
  .toggle-link:hover { color: var(--zinc-600, #52525b); }

  .post-full { overflow: hidden; transition: max-height 0.35s ease; max-height: 0; }
  .post-full.open { max-height: 3000px; }
  .post-text {
    font-size: 13px; color: var(--zinc-700); line-height: 1.75;
    white-space: pre-wrap; margin-bottom: 10px; padding-top: 8px;
  }
  .post-cta { font-size: 13px; color: var(--zinc-700); font-weight: 500; margin-bottom: 8px; }
  .post-tags { font-size: 12px; color: var(--blue-600); margin-bottom: 12px; }

  .post-meta {
    display: flex; align-items: center; justify-content: space-between;
    padding: 10px 0; border-top: 1px solid var(--zinc-100); margin-bottom: 10px;
  }
  .char-count { font-size: 12px; color: var(--zinc-400); }
  .char-count.over { color: var(--red-600); font-weight: 600; }

  .insight {
    background: var(--zinc-50); border-left: 3px solid var(--zinc-200);
    padding: 10px 12px; border-radius: 0 6px 6px 0; margin-bottom: 12px;
  }
  .insight p { font-size: 12px; color: var(--zinc-500); line-height: 1.55; }
  .insight strong { color: var(--zinc-700); }

  .post-actions { display: flex; gap: 8px; }
  .action-btn {
    font-size: 12px; padding: 5px 12px; border-radius: 5px; cursor: pointer;
    border: 1px solid var(--zinc-200); background: var(--white); color: var(--zinc-700);
    transition: background 0.15s; font-family: inherit; font-weight: 500;
  }
  .action-btn:hover { background: var(--zinc-50); }
  .action-btn.copied { background: var(--green-100); color: var(--green-700); border-color: #bbf7d0; }

  .hidden { display: none !important; }
</style>
</head>
<body>

<div class="topbar">
  <div class="topbar-title">LinkedIn Agent</div>
  <div class="topbar-actions">
    <button class="btn btn-ghost" onclick="toggleSettings()">Settings</button>
    <button class="btn btn-dark" id="generateBtn" onclick="startGenerate()" disabled>Generate</button>
  </div>
</div>

<div class="main">

  <!-- Settings card -->
  <div class="settings-card" id="settingsCard">
    <h2>Profile Settings</h2>

    <div class="field-grid-3">
      <div class="field">
        <label>Your Name</label>
        <input type="text" id="f_name" placeholder="Jane Smith">
      </div>
      <div class="field">
        <label>Role / Title</label>
        <input type="text" id="f_role" placeholder="Founder">
      </div>
      <div class="field">
        <label>Industry</label>
        <input type="text" id="f_industry" placeholder="AI Agency">
      </div>
    </div>

    <div class="field-grid-2">
      <div class="field">
        <label>Target Audience</label>
        <input type="text" id="f_audience" placeholder="Business owners looking to implement AI">
      </div>
      <div class="field">
        <label>Tone</label>
        <select id="f_tone">
          <option value="thought_leader">Thought Leader</option>
          <option value="casual_expert">Casual Expert</option>
          <option value="educational">Educational</option>
          <option value="corporate">Corporate</option>
          <option value="motivational">Motivational</option>
        </select>
      </div>
    </div>

    <div class="field-grid-1">
      <div class="field">
        <label>Custom Tone (overrides above)</label>
        <input type="text" id="f_custom_tone" placeholder="Leave blank to use dropdown">
      </div>
    </div>

    <div class="field-grid-2">
      <div class="field">
        <label>Reference posts (paste CSV/JSON: your LinkedIn export's Shares.csv, or posts you collected yourself)</label>
        <textarea id="f_competitors" placeholder="author,content,likes,comments,reposts&#10;You,&quot;My post text&quot;,120,14,3"></textarea>
      </div>
      <div class="field">
        <label>Content Pillars (one per line)</label>
        <textarea id="f_pillars" placeholder="AI tools & automation&#10;Marketing strategy&#10;Building in public"></textarea>
      </div>
    </div>

    <div class="settings-footer">
      <button class="btn btn-dark" onclick="saveSettings()">Save Profile</button>
    </div>
  </div>

  <!-- Compose card -->
  <div class="compose-card" id="composeCard">
    <textarea class="compose-textarea" id="topicInput"
      placeholder="What's this post about? Describe the topic, idea, or story you want to share…"
      rows="3"></textarea>
    <div class="compose-footer">
      <select id="postCount">
        <option value="1">1 post</option>
        <option value="3" selected>3 posts</option>
        <option value="5">5 posts</option>
      </select>
      <button class="btn btn-dark" id="generateBtn2" onclick="startGenerate()">Generate</button>
    </div>
  </div>

  <!-- Loading -->
  <div id="loadingState" class="loading hidden">
    <div class="spinner"></div>
    <div class="loading-step" id="loadingStep">Starting…</div>
  </div>

  <!-- Error -->
  <div id="errorState" class="error-box hidden">
    <div class="error-msg" id="errorMsg"></div>
    <button class="btn btn-outline" onclick="resetError()">Retry</button>
  </div>

  <!-- Results -->
  <div id="resultsSection" class="hidden">

    <div class="section-toggle" id="briefToggle" onclick="toggleBrief()">
      <h3>Research Brief</h3>
      <span class="chevron" id="briefChevron">▼</span>
    </div>
    <div class="collapsible" id="briefBody" style="max-height:2000px"></div>

    <div class="posts-label" id="postsLabel">Generated Posts</div>
    <div id="postsContainer"></div>
  </div>

</div>

<script>
const PROFILE_KEY = 'linkedin_agent_profile';

function loadProfile() {
  try { return JSON.parse(localStorage.getItem(PROFILE_KEY) || 'null'); } catch { return null; }
}

function populateFields(p) {
  if (!p) return;
  document.getElementById('f_name').value = p.name || '';
  document.getElementById('f_role').value = p.role || '';
  document.getElementById('f_industry').value = p.industry || '';
  document.getElementById('f_audience').value = p.audience || '';
  document.getElementById('f_tone').value = p.tone || 'casual_expert';
  document.getElementById('f_custom_tone').value = p.custom_tone || '';
  document.getElementById('f_competitors').value = p.reference_posts || p.competitors || '';
  document.getElementById('f_pillars').value = p.content_pillars || '';
}

function saveSettings() {
  const profile = {
    name: document.getElementById('f_name').value.trim(),
    role: document.getElementById('f_role').value.trim(),
    industry: document.getElementById('f_industry').value.trim(),
    audience: document.getElementById('f_audience').value.trim(),
    tone: document.getElementById('f_tone').value,
    custom_tone: document.getElementById('f_custom_tone').value.trim(),
    reference_posts: document.getElementById('f_competitors').value.trim(),
    content_pillars: document.getElementById('f_pillars').value.trim(),
  };
  localStorage.setItem(PROFILE_KEY, JSON.stringify(profile));
  document.getElementById('settingsCard').classList.remove('open');
  document.getElementById('generateBtn').disabled = false;
  document.getElementById('generateBtn2').disabled = false;
}

function toggleSettings() {
  document.getElementById('settingsCard').classList.toggle('open');
}

let pollTimer = null;

function startGenerate() {
  const topic = document.getElementById('topicInput').value.trim();
  if (!topic) { document.getElementById('topicInput').focus(); return; }

  let profile = loadProfile();
  if (!profile || !profile.name) {
    document.getElementById('settingsCard').classList.add('open');
    return;
  }

  const postCount = parseInt(document.getElementById('postCount').value);
  const config = { ...profile, topic, post_count: postCount };

  document.getElementById('resultsSection').classList.add('hidden');
  document.getElementById('errorState').classList.add('hidden');
  document.getElementById('loadingState').classList.remove('hidden');
  document.getElementById('generateBtn').disabled = true;

  fetch('/api/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config),
  }).then(r => r.json()).then(() => {
    pollTimer = setInterval(pollStatus, 2000);
  }).catch(err => showError(err.message));
}

function pollStatus() {
  fetch('/api/status').then(r => r.json()).then(data => {
    document.getElementById('loadingStep').textContent = stepLabel(data.step);
    if (data.status === 'done') {
      clearInterval(pollTimer);
      loadResults();
    } else if (data.status === 'error') {
      clearInterval(pollTimer);
      showError(data.error || 'Unknown error');
    }
  });
}

function stepLabel(s) {
  return {
    idle: 'Starting…',
    research: 'Step 1 / 3 — Analysing reference posts and trends…',
    writing: 'Step 2 / 3 — Writing posts with Gemini…',
    images: 'Step 3 / 3 — Generating images…',
    done: 'Done!',
  }[s] || s;
}

function loadResults() {
  fetch('/api/results').then(r => r.json()).then(data => {
    document.getElementById('loadingState').classList.add('hidden');
    document.getElementById('generateBtn').disabled = false;
    renderResults(data);
    document.getElementById('resultsSection').classList.remove('hidden');
  }).catch(err => showError(err.message));
}

function showError(msg) {
  document.getElementById('loadingState').classList.add('hidden');
  document.getElementById('generateBtn').disabled = false;
  document.getElementById('errorMsg').textContent = msg;
  document.getElementById('errorState').classList.remove('hidden');
}

function resetError() {
  document.getElementById('errorState').classList.add('hidden');
}

let briefOpen = true;
function toggleBrief() {
  briefOpen = !briefOpen;
  const body = document.getElementById('briefBody');
  const toggle = document.getElementById('briefToggle');
  const chevron = document.getElementById('briefChevron');
  body.classList.toggle('closed', !briefOpen);
  toggle.classList.toggle('closed', !briefOpen);
}

function renderResults(data) {
  renderBrief(data.research);
  renderPosts(data.posts, data.images);
}

function renderBrief(r) {
  if (!r) return;
  const t = r.trends_analysis || {};
  let html = '<div style="padding-bottom:20px">';

  if (t.summary) {
    html += `<div style="margin-bottom:16px">
      <div style="font-size:11px;font-weight:600;color:var(--zinc-400);text-transform:uppercase;letter-spacing:.07em;margin-bottom:6px">Summary</div>
      <p style="font-size:13px;color:var(--zinc-700);line-height:1.7">${esc(t.summary)}</p>
    </div>`;
  }

  if (t.top_hooks?.length) {
    html += section('Best Hooks', t.top_hooks);
  }
  if (t.trending_topics?.length) {
    html += section('Trending Topics', t.trending_topics);
  }
  if (t.best_formats?.length) {
    html += section('Format Insights', t.best_formats);
  }
  if (t.key_takeaways?.length) {
    html += section('Key Takeaways', t.key_takeaways);
  }
  if (t.tone_insights) {
    html += `<div style="margin-bottom:14px">
      <div style="font-size:11px;font-weight:600;color:var(--zinc-400);text-transform:uppercase;letter-spacing:.07em;margin-bottom:6px">Tone Insights</div>
      <p style="font-size:13px;color:var(--zinc-700);line-height:1.6">${esc(t.tone_insights)}</p>
    </div>`;
  }

  if (r.top_posts?.length) {
    html += `<div style="margin-bottom:14px">
      <div style="font-size:11px;font-weight:600;color:var(--zinc-400);text-transform:uppercase;letter-spacing:.07em;margin-bottom:8px">Top Competitor Posts</div>
      <ul style="padding-left:16px">` +
      r.top_posts.slice(0,5).map(p =>
        `<li style="font-size:12px;color:var(--zinc-700);line-height:1.6;margin-bottom:4px"><strong>${esc(p.author)}</strong>: ${esc((p.content||'').slice(0,130))}… <span style="color:var(--zinc-400)">(${p.engagement} eng)</span></li>`
      ).join('') + '</ul></div>';
  }

  html += '</div>';
  document.getElementById('briefBody').innerHTML = html;
}

function section(title, items) {
  return `<div style="margin-bottom:14px">
    <div style="font-size:11px;font-weight:600;color:var(--zinc-400);text-transform:uppercase;letter-spacing:.07em;margin-bottom:6px">${title}</div>
    <ul style="padding-left:16px">${items.map(i=>`<li style="font-size:13px;color:var(--zinc-700);line-height:1.65;margin-bottom:3px">${esc(i)}</li>`).join('')}</ul>
  </div>`;
}

function card(title, items) {
  return `<div class="brief-item"><h4>${title}</h4><ul>${items.map(i=>`<li>${esc(i)}</li>`).join('')}</ul></div>`;
}

function renderPosts(posts, images) {
  if (!posts?.length) return;
  document.getElementById('postsLabel').textContent = `Generated Posts (${posts.length})`;
  const container = document.getElementById('postsContainer');
  container.innerHTML = '';
  posts.forEach((post, i) => {
    const imgFile = images?.[i];
    const fullText = [post.body||'', post.cta||'', (post.hashtags||[]).join(' ')].filter(Boolean).join('\\n\\n');
    const charCount = (post.hook||'').length + 1 + fullText.length;
    const over = charCount > 3000;
    const el = document.createElement('div');
    el.className = 'post-card';
    el.innerHTML = `
      ${imgFile
        ? `<img class="post-image" src="/images/${esc(imgFile)}" alt="" loading="lazy">`
        : `<div class="post-image-placeholder">No image generated</div>`}
      <div class="post-body">
        <div class="badges">
          <span class="badge badge-green">${esc(post.day||'')}</span>
          <span class="badge badge-yellow">${esc(post.time||'')}</span>
          <span class="badge badge-gray">${esc(post.format||'')}</span>
        </div>
        <div class="post-hook">${esc(post.hook||'')}</div>
        <span class="toggle-link" onclick="toggleBody(this)">▶ Show full post</span>
        <div class="post-full">
          <div class="post-text">${esc(post.body||'')}</div>
          <div class="post-cta">${esc(post.cta||'')}</div>
          <div class="post-tags">${(post.hashtags||[]).map(h=>esc(h)).join(' ')}</div>
        </div>
        <div class="post-meta">
          <span class="char-count${over?' over':''}">${charCount.toLocaleString()} / 3,000 chars${over?' — over limit!':''}</span>
        </div>
        <div class="insight">
          <div style="font-size:10px;font-weight:700;color:var(--zinc-400);text-transform:uppercase;letter-spacing:.08em;margin-bottom:4px">Rationale</div>
          <p style="font-size:12px;color:var(--zinc-600,#52525b);line-height:1.55">${esc(post.rationale||'')}</p>
          ${post.competitor_note?`<div style="font-size:10px;font-weight:700;color:var(--zinc-400);text-transform:uppercase;letter-spacing:.08em;margin-top:8px;margin-bottom:4px">Competitor Insight</div><p style="font-size:12px;color:var(--zinc-600,#52525b);line-height:1.55">${esc(post.competitor_note)}</p>`:''}
        </div>
        <div class="post-actions">
          <button class="action-btn" onclick="copyText(this,${JSON.stringify(fullText)})">Copy text</button>
          ${imgFile?`<button class="action-btn" onclick="dlImg('${esc(imgFile)}')">Download image</button>`:''}
        </div>
      </div>`;
    container.appendChild(el);
  });
}

function toggleBody(el) {
  const full = el.nextElementSibling;
  const open = full.classList.toggle('open');
  el.textContent = open ? '▼ Hide post' : '▶ Show full post';
}

function copyText(btn, text) {
  navigator.clipboard.writeText(text).then(() => {
    btn.textContent = 'Copied!'; btn.classList.add('copied');
    setTimeout(() => { btn.textContent = 'Copy text'; btn.classList.remove('copied'); }, 2000);
  });
}

function dlImg(filename) {
  const a = document.createElement('a');
  a.href = `/images/${filename}`; a.download = filename;
  document.body.appendChild(a); a.click(); document.body.removeChild(a);
}

function esc(s) {
  return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

// Init
(function() {
  let profile = loadProfile();
  if (!profile || !profile.name) {
    profile = {
      name: "Arian Vatanparast",
      role: "AI Developer & Marketing Strategist",
      industry: "AI / Tech",
      audience: "Founders, marketers, and tech professionals interested in AI tools",
      tone: "casual_expert",
      custom_tone: "",
      reference_posts: "",
      content_pillars: "AI tools & automation\\nMarketing strategy\\nBuilding in public\\nCognitive science & learning"
    };
    localStorage.setItem(PROFILE_KEY, JSON.stringify(profile));
  }
  populateFields(profile);
  document.getElementById('generateBtn').disabled = false;
})();
</script>
</body>
</html>"""

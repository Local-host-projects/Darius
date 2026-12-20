// Darius public chat — the respondent's private 1:1 booth.
import { api, esc, toast } from './api.js';
import { icon, logoMark } from './icons.js';
import { avatar, mountOverlay } from './ui.js';

const SESS_KEY = (slug) => `darius_s_${slug}`;
const PASS_KEY = (slug) => `darius_pass_${slug}`;
const MAX_PHOTO = 6 * 1024 * 1024;

export async function publicChat(root, slug) {
  let info;
  try {
    info = (await api(`/api/public/agents/${slug}`)).agent;
  } catch (err) {
    root.innerHTML = deadEnd(err.message);
    return;
  }

  if (!info.live) {
    root.innerHTML = inactivePage(info);
    return;
  }

  const urlToken = new URLSearchParams(location.search).get('t')
    || new URLSearchParams(location.hash.slice(1)).get('t')
    || '';
  const hadSession = Boolean(localStorage.getItem(SESS_KEY(slug)));
  let sessionToken = urlToken || localStorage.getItem(SESS_KEY(slug)) || '';
  let status = 'active';
  let messages = [];

  try {
    const res = await api(`/api/public/agents/${slug}/join`, {
      method: 'POST', body: { session_token: sessionToken || null },
    });
    sessionToken = res.session_token;
    status = res.status;
    messages = res.messages || [];
    localStorage.setItem(SESS_KEY(slug), sessionToken);
  } catch (err) {
    root.innerHTML = deadEnd(err.message);
    return;
  }

  // A saved pass opens the exact thread and skips the first-visit gate.
  if (urlToken) {
    localStorage.setItem(PASS_KEY(slug), '1');
    history.replaceState({}, '', `/c/${slug}`);
  }
  const needsPass = !hadSession && !urlToken && !localStorage.getItem(PASS_KEY(slug));

  root.innerHTML = publicShell(info, needsPass ? passGate(info, slug) : chatView(info, slug, messages, status));
  if (needsPass) bindPassGate(root, info, slug, sessionToken, messages, status);
  else bindChat(root, info, slug, sessionToken, status, messages);
}

/* ------------------------------------------------------------ brand */

function normalizeHex(value) {
  const hex = String(value || '').trim();
  return /^#[0-9a-f]{6}$/i.test(hex) ? hex.toUpperCase() : '#F7C948';
}

function rgb(hex) {
  const n = parseInt(normalizeHex(hex).slice(1), 16);
  return { r: (n >> 16) & 255, g: (n >> 8) & 255, b: n & 255 };
}

function mix(hex, target, weight) {
  const a = rgb(hex), b = rgb(target);
  const channel = (x, y) => Math.round(x + (y - x) * weight);
  return `#${[channel(a.r, b.r), channel(a.g, b.g), channel(a.b, b.b)]
    .map((v) => v.toString(16).padStart(2, '0')).join('').toUpperCase()}`;
}

function brandInk(hex) {
  const { r, g, b } = rgb(hex);
  const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  return luminance > 0.62 ? '#17161A' : '#FFFDF8';
}

function brandVars(color) {
  const brand = normalizeHex(color);
  return [
    `--brand:${brand}`,
    `--brand-soft:${mix(brand, '#FFFDF8', 0.86)}`,
    `--brand-mid:${mix(brand, '#FFFDF8', 0.55)}`,
    `--brand-deep:${mix(brand, '#17161A', 0.26)}`,
    `--brand-ink:${brandInk(brand)}`,
  ].join(';');
}

/* ------------------------------------------------------------ shell */

function publicShell(info, inner) {
  return `<div class="public-shell" style="${brandVars(info.brand_color)}">
    <header class="public-topbar">
      <a class="brand brand-small" href="/" aria-label="Darius home">
        ${logoMark()}
        <span class="brand-copy"><span class="brand-name">Darius</span></span>
      </a>
      <div class="public-badges">
        ${info.disclose_ai ? `<span class="chip blue">${icon('sparkle')} AI assistant</span>` : ''}
        <span class="chip ghost">${icon('lock')} Private 1:1</span>
      </div>
    </header>
    ${inner}
    <footer class="public-foot">${icon('shield')} Your answers stay between you and ${esc(info.owner || 'the host')}.</footer>
  </div>`;
}

function agentHero(info, extra = '') {
  return `<section class="agent-hero">
    <div class="agent-hero-main">
      ${avatar(info.name, 'avatar-xl')}
      <div>
        <p class="eyebrow">A conversation with</p>
        <h1 class="display">${esc(info.name)}</h1>
        <p class="agent-host">Hosted by <b>${esc(info.owner || 'the owner')}</b>${info.brand_tagline ? ` · ${esc(info.brand_tagline)}` : ''}</p>
      </div>
    </div>
    ${extra}
  </section>`;
}

function passGate(info, slug) {
  const filename = `darius-${slug}-chat.html`;
  return `<main class="public-main pass-main">
    ${agentHero(info)}
    <section class="card pass-card">
      <div class="pass-grid">
        <div class="pass-copy">
          <p class="eyebrow">One quick step</p>
          <h2 class="display">Save your chat pass</h2>
          <p class="lede">This conversation has its own private thread. Download the pass now so you can come back to <b>this exact chat</b> — even if you lose the original link or clear your browser.</p>
          <div class="pass-actions">
            <button class="btn btn-primary" id="downloadPass">${icon('download')} Download chat pass</button>
            <button class="btn btn-ghost" id="continueChat" disabled>Continue to chat ${icon('arrowRight')}</button>
          </div>
          <p class="pass-note">${icon('lock')} The file is a shortcut to this thread. Keep it private — anyone with the file can reopen the conversation.</p>
        </div>
        <div class="pass-side">
          <div class="pass-preview">
            <div class="pass-preview-top">
              <span class="pass-logo">${logoMark()}</span>
              <span class="pass-kicker">Private chat pass</span>
            </div>
            <div class="pass-preview-body">
              <b>${esc(info.name)}</b>
              <span>${esc(filename)}</span>
            </div>
            <div class="pass-cut" aria-hidden="true"></div>
          </div>
          <p class="pass-side-note">Opens the same thread, on any device, without an account.</p>
        </div>
      </div>
    </section>
  </main>`;
}

function chatView(info, slug, messages, status) {
  return `<main class="public-main chat-main">
    <div class="chat-layout">
      <aside class="chat-rail">
        <section class="rail-card rail-host">
          <div class="rail-host-top">
            <span class="rail-avatar">${avatar(info.name, 'avatar-xl')}<span class="rail-presence" aria-hidden="true"></span></span>
            <div class="rail-host-copy">
              <p class="eyebrow">A conversation with</p>
              <h1 class="display">${esc(info.name)}</h1>
              <p class="agent-host">Hosted by <b>${esc(info.owner || 'the owner')}</b></p>
            </div>
          </div>
          <p class="rail-lede">${esc(info.brand_tagline || 'Ask anything, answer in your own words. This is a private, unhurried conversation — not a form.')}</p>
          <div class="rail-facts">
            <span class="rail-fact">${icon('lock')} Private 1:1</span>
            ${info.disclose_ai ? `<span class="rail-fact">${icon('sparkle')} AI-assisted</span>` : ''}
            <span class="rail-fact">${icon('clock')} About 3 minutes</span>
          </div>
        </section>
        <section class="rail-card rail-how">
          <p class="eyebrow">How it works</p>
          <ol class="rail-steps">
            <li><span>1</span><div><b>Say it naturally</b><p>Write like you would to a person. There are no wrong answers.</p></div></li>
            <li><span>2</span><div><b>The host gets a tidy brief</b><p>Your answers become a clear record, so nothing gets lost.</p></div></li>
            <li><span>3</span><div><b>Keep your pass</b><p>Return to this exact thread from any device.</p></div></li>
          </ol>
        </section>
        <div class="rail-pass-wrap">
          <button class="btn btn-small btn-ghost rail-pass" id="savePass">${icon('download')} Save chat pass</button>
          <p class="rail-foot">${icon('shield')} Your answers stay between you and ${esc(info.owner || 'the host')}.</p>
        </div>
      </aside>
      <section class="card chat-panel" aria-label="Conversation with ${esc(info.name)}">
        <div class="chat-head">
          <div class="chat-head-who">
            <span class="chat-head-avatar">${avatar(info.name)}</span>
            <span class="chat-head-copy">
              <span class="chat-head-name">${esc(info.name)}</span>
              <span class="chat-head-status" id="chatStatus">${status === 'complete' ? 'Conversation complete' : 'Online now'}</span>
            </span>
          </div>
          <span class="chat-head-note">${icon('lock')} Only you and the host</span>
        </div>
        <div class="chat-stream-wrap">
          <div class="chat-stream" id="chatHost" role="log" aria-live="polite"></div>
          <button class="chat-jump" id="chatJump" type="button" hidden>${icon('arrowDown')} Jump to latest</button>
        </div>
        <div class="chat-compose">
          <div class="compose-attachment" id="composeAttachment" hidden>
            <div class="attach-chip">
              <img id="attachThumb" alt="">
              <span class="attach-copy"><b id="attachName"></b><small id="attachSize"></small></span>
              <button class="icon-btn" id="attachRemove" type="button" aria-label="Remove photo">${icon('x')}</button>
            </div>
          </div>
          <div class="composer-box">
            <button class="composer-attach" id="chatAttach" type="button" aria-label="Attach a photo" title="Attach a photo">${icon('image')}</button>
            <textarea id="chatIn" rows="1" placeholder="Write a message…" aria-label="Message" enterkeyhint="send"></textarea>
            <button class="btn btn-primary chat-send" id="chatSend" aria-label="Send message" disabled>${icon('send')}</button>
          </div>
          <input type="file" id="chatFile" accept="image/jpeg,image/png,image/webp" hidden>
          <p class="chat-note" id="chatNote">${status === 'complete' ? 'That is everything the host needed — you can still write anytime.' : 'Enter to send · Shift + Enter for a new line'}</p>
        </div>
      </section>
    </div>
  </main>`;
}

/* ------------------------------------------------------------ time */

function dateOf(value) {
  let raw = value;
  if (typeof raw === 'string' && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}/.test(raw)) {
    raw = `${raw.replace(' ', 'T')}Z`;
  }
  const d = raw ? new Date(raw) : new Date();
  return Number.isNaN(d.getTime()) ? new Date() : d;
}

function clock(value) {
  return dateOf(value).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
}

function dayKey(value) {
  return dateOf(value).toDateString();
}

function dayLabel(value) {
  const d = dateOf(value);
  const today = new Date();
  const yesterday = new Date(today);
  yesterday.setDate(today.getDate() - 1);
  if (d.toDateString() === today.toDateString()) return 'Today';
  if (d.toDateString() === yesterday.toDateString()) return 'Yesterday';
  return d.toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric' });
}

/* ------------------------------------------------------------ bind */

function bindPassGate(root, info, slug, sessionToken, messages, status) {
  let downloaded = false;
  const downloadBtn = root.querySelector('#downloadPass');
  const continueBtn = root.querySelector('#continueChat');
  downloadBtn.onclick = () => {
    downloadPass(info, slug, sessionToken);
    downloaded = true;
    downloadBtn.innerHTML = `${icon('check')} Downloaded — download again`;
    continueBtn.disabled = false;
    continueBtn.classList.add('btn-primary');
    continueBtn.classList.remove('btn-ghost');
    continueBtn.focus();
  };
  continueBtn.onclick = () => {
    if (!downloaded) return;
    localStorage.setItem(PASS_KEY(slug), '1');
    const main = root.querySelector('.public-main');
    main.classList.add('is-leaving');
    setTimeout(() => {
      root.innerHTML = publicShell(info, chatView(info, slug, messages, status));
      bindChat(root, info, slug, sessionToken, status, messages);
      root.querySelector('.public-main')?.classList.add('view-in');
    }, 180);
  };
}

function normalizeMessage(m) {
  return {
    id: m.id,
    role: m.role === 'user' ? 'user' : 'agent',
    text: m.text || '',
    kind: m.kind || 'text',
    image: m.image || null,
    sources: m.sources || [],
    created_at: m.created_at,
    pending: false,
    failed: false,
    error: '',
  };
}

function bindChat(root, info, slug, sessionToken, initialStatus, initialMessages) {
  const host = root.querySelector('#chatHost');
  const input = root.querySelector('#chatIn');
  const sendBtn = root.querySelector('#chatSend');
  const note = root.querySelector('#chatNote');
  const statusEl = root.querySelector('#chatStatus');
  const jump = root.querySelector('#chatJump');
  const attachBtn = root.querySelector('#chatAttach');
  const fileInput = root.querySelector('#chatFile');
  const preview = root.querySelector('#composeAttachment');
  const previewThumb = root.querySelector('#attachThumb');
  const previewName = root.querySelector('#attachName');
  const previewSize = root.querySelector('#attachSize');
  const previewRemove = root.querySelector('#attachRemove');

  const messages = (initialMessages || []).map(normalizeMessage);
  let status = initialStatus;
  let selectedFile = null;
  let previewUrl = '';
  let busy = false;
  let typing = false;
  let typingLabel = 'typing';
  let stick = true;

  const updateStatus = () => {
    if (statusEl) statusEl.textContent = status === 'complete' ? 'Conversation complete' : 'Online now';
    if (note) note.textContent = status === 'complete'
      ? 'That is everything the host needed — you can still write anytime.'
      : 'Enter to send · Shift + Enter for a new line';
  };

  const nearBottom = () => host.scrollHeight - host.scrollTop - host.clientHeight < 90;

  const scrollBottom = (smooth = true) => {
    host.scrollTo({ top: host.scrollHeight, behavior: smooth ? 'smooth' : 'auto' });
    stick = true;
    jump.hidden = true;
  };

  const updateJump = () => {
    jump.hidden = nearBottom();
  };

  const updateSend = () => {
    sendBtn.disabled = busy || (!input.value.trim() && !selectedFile);
    input.style.height = 'auto';
    input.style.height = Math.min(input.scrollHeight, 140) + 'px';
  };

  const setFile = (file) => {
    if (!file) return;
    if (!/^image\/(jpeg|png|webp)$/i.test(file.type)) {
      toast('Send a JPEG, PNG, or WebP image', false);
      return;
    }
    if (file.size > MAX_PHOTO) {
      toast('Images need to be under 6 MB', false);
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    selectedFile = file;
    previewUrl = URL.createObjectURL(file);
    previewThumb.src = previewUrl;
    previewName.textContent = file.name || 'Photo';
    previewSize.textContent = formatBytes(file.size);
    preview.hidden = false;
    updateSend();
  };

  const clearFile = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = '';
    selectedFile = null;
    fileInput.value = '';
    preview.hidden = true;
    previewThumb.removeAttribute('src');
    updateSend();
  };

  const renderStream = (force = false) => {
    const shouldStick = force || stick || nearBottom();
    host.innerHTML = streamHtml(messages, info, typing, typingLabel);
    if (shouldStick) scrollBottom(!force);
    else updateJump();
  };

  const runSend = async (message) => {
    const draft = message.draft;
    try {
      let uploadId = draft.uploadId;
      if (!uploadId && draft.file) {
        typingLabel = 'sending photo';
        const upload = await uploadImage(draft.file, sessionToken);
        uploadId = upload.id;
        draft.uploadId = uploadId;
        typingLabel = 'typing';
      }
      const res = await api('/api/public/message', {
        method: 'POST',
        body: {
          session_token: sessionToken,
          text: draft.text,
          upload_id: uploadId || null,
          client_id: draft.clientId,
        },
      });
      message.pending = false;
      message.failed = false;
      message.error = '';
      const localUrl = message.image?.local ? message.image.url : '';
      if (res.message) {
        message.id = res.message.id;
        message.created_at = res.message.created_at || message.created_at;
        message.kind = res.message.kind || message.kind;
        message.image = res.message.image || null;
      } else if (localUrl) {
        message.image = null;
      }
      if (localUrl) URL.revokeObjectURL(localUrl);
      message.draft = null;
      const reply = res.reply_message
        ? normalizeMessage(res.reply_message)
        : { role: 'agent', text: res.reply || '…', created_at: new Date().toISOString(), sources: res.sources || [] };
      if (!reply.sources?.length && res.sources?.length) reply.sources = res.sources;
      messages.push(reply);
      if (res.status) {
        status = res.status;
        updateStatus();
      }
    } catch (err) {
      message.pending = false;
      message.failed = true;
      message.error = err.message || 'Message could not be delivered.';
    } finally {
      typing = false;
      typingLabel = 'typing';
      busy = false;
      updateSend();
      renderStream();
      input.focus();
    }
  };

  const send = async () => {
    const text = input.value.trim();
    const file = selectedFile;
    if ((!text && !file) || busy) return;
    const draft = {
      text,
      file,
      uploadId: null,
      clientId: newId(),
    };
    const message = {
      tempId: newId(),
      role: 'user',
      text,
      kind: file ? 'image' : 'text',
      image: file ? { url: URL.createObjectURL(file), local: true } : null,
      created_at: new Date().toISOString(),
      pending: true,
      failed: false,
      error: '',
      draft,
    };
    messages.push(message);
    input.value = '';
    clearFile();
    busy = true;
    typing = true;
    typingLabel = file ? 'sending photo' : 'typing';
    updateSend();
    renderStream(true);
    await runSend(message);
  };

  const retry = async (tempId) => {
    const message = messages.find((m) => m.tempId === tempId);
    if (!message || busy) return;
    message.failed = false;
    message.pending = true;
    message.error = '';
    busy = true;
    typing = true;
    typingLabel = message.draft?.file ? 'sending photo' : 'typing';
    updateSend();
    renderStream(true);
    await runSend(message);
  };

  host.addEventListener('click', (e) => {
    const photo = e.target.closest('[data-lightbox]');
    if (photo) {
      openLightbox(photo.dataset.lightbox);
      return;
    }
    const retryBtn = e.target.closest('[data-retry]');
    if (retryBtn) retry(retryBtn.dataset.retry);
  });

  host.addEventListener('scroll', () => {
    stick = nearBottom();
    updateJump();
  }, { passive: true });

  // Photos load after the first paint; keep the stream pinned if we were at the bottom.
  host.addEventListener('load', () => {
    if (stick) scrollBottom(false);
  }, true);

  jump.onclick = () => scrollBottom();

  sendBtn.onclick = send;
  input.oninput = updateSend;
  input.onkeydown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };
  attachBtn.onclick = () => fileInput.click();
  fileInput.onchange = () => {
    setFile(fileInput.files?.[0]);
    fileInput.value = '';
  };
  previewRemove.onclick = clearFile;

  updateStatus();
  updateSend();
  renderStream(true);
  setTimeout(() => {
    scrollBottom(false);
    input.focus();
  }, 30);

  const saveBtn = root.querySelector('#savePass');
  if (saveBtn) saveBtn.onclick = () => {
    downloadPass(info, slug, sessionToken);
    saveBtn.innerHTML = `${icon('check')} Pass downloaded`;
    toast('Chat pass downloaded');
  };
}

/* ------------------------------------------------------------ stream */

function streamHtml(messages, info, typing, typingLabel) {
  if (!messages.length && !typing) {
    return `<div class="chat-empty"><span>${icon('message')}</span><p>Say hello to start the conversation.</p></div>`;
  }
  let html = '';
  let lastDay = '';
  let group = null;
  const groups = [];
  for (const message of messages) {
    const day = dayKey(message.created_at);
    const at = dateOf(message.created_at).getTime();
    const canJoin = group
      && group.role === message.role
      && group.day === day
      && at - group.lastAt < 4 * 60 * 1000;
    if (canJoin) {
      group.items.push(message);
      group.lastAt = at;
    } else {
      group = { role: message.role, day, items: [message], lastAt: at };
      groups.push(group);
    }
  }
  for (const item of groups) {
    if (item.day !== lastDay) {
      html += `<div class="chat-day"><span>${esc(dayLabel(item.items[0].created_at))}</span></div>`;
      lastDay = item.day;
    }
    html += groupHtml(item, info);
  }
  if (typing) {
    html += `<div class="msg-group agent typing-group">
      <span class="msg-avatar">${avatar(info.name)}</span>
      <div class="msg-col">
        <div class="bubble agent typing" aria-label="${esc(typingLabel)}"><i></i><i></i><i></i></div>
        <div class="msg-meta"><span>${esc(typingLabel)}…</span></div>
      </div>
    </div>`;
  }
  return html;
}

function groupHtml(group, info) {
  const last = group.items[group.items.length - 1];
  return `<div class="msg-group ${group.role}">
    ${group.role === 'agent' ? `<span class="msg-avatar">${avatar(info.name)}</span>` : ''}
    <div class="msg-col">
      ${group.items.map(bubbleHtml).join('')}
      <div class="msg-meta">${metaHtml(last, group.role)}</div>
    </div>
  </div>`;
}

function bubbleHtml(message) {
  const cls = [message.role];
  if (message.image) cls.push('has-image');
  if (message.pending) cls.push('is-pending');
  if (message.failed) cls.push('is-failed');
  if (message.image) {
    return `<div class="bubble ${cls.join(' ')}">
      <button class="bubble-photo" type="button" data-lightbox="${esc(message.image.url)}" aria-label="View photo">
        <img src="${esc(message.image.url)}" alt="Photo attachment" loading="lazy">
      </button>
      ${message.text ? `<p class="bubble-caption">${esc(message.text)}</p>` : ''}
    </div>`;
  }
  return `<div class="bubble ${cls.join(' ')}">${esc(message.text)}</div>`;
}

function metaHtml(message, role) {
  if (message.pending) {
    return `<span class="msg-pending">${icon('clock')} ${message.image ? 'Sending photo' : 'Sending'}…</span>`;
  }
  if (message.failed) {
    return `<span class="msg-failed">${icon('alert')} Not delivered</span>
      <button class="msg-retry" type="button" data-retry="${esc(message.tempId || '')}">Retry</button>`;
  }
  const sources = role === 'agent' && message.sources?.length
    ? `<span class="msg-source" title="${esc(message.sources.map((s) => s.title).join(', '))}">${icon('file')} ${esc(sourceLabel(message.sources))}</span>`
    : '';
  return `${sources}<span class="msg-time">${clock(message.created_at)}</span>`;
}

function sourceLabel(sources) {
  const names = sources.map((s) => s.title).filter(Boolean);
  if (!names.length) return 'Saved business info';
  return names.length > 2 ? `${names.slice(0, 2).join(', ')} +${names.length - 2}` : names.join(', ');
}

/* ------------------------------------------------------------ helpers */

function newId() {
  if (globalThis.crypto?.randomUUID) return crypto.randomUUID();
  return `c-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

function formatBytes(bytes) {
  if (!bytes) return '';
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

async function uploadImage(file, sessionToken) {
  let res;
  try {
    res = await fetch('/api/public/upload', {
      method: 'POST',
      headers: { 'Content-Type': file.type || 'application/octet-stream', 'X-Session-Token': sessionToken },
      body: file,
    });
  } catch {
    throw new Error("Can't reach the server — check your connection");
  }
  let data = {};
  try { data = await res.json(); } catch { /* empty body */ }
  if (!res.ok) throw new Error(data.detail || 'Photo could not be uploaded');
  return data.upload;
}

function openLightbox(url) {
  const { el, close } = mountOverlay({
    className: 'overlay lightbox-overlay',
    html: `<div class="lightbox" role="dialog" aria-modal="true" aria-label="Photo attachment">
      <button class="lightbox-close" type="button" aria-label="Close photo">${icon('x')}</button>
      <img src="${esc(url)}" alt="Photo attachment">
    </div>`,
  });
  el.querySelector('.lightbox-close').onclick = close;
  el.querySelector('.lightbox').addEventListener('click', (e) => {
    if (e.target.classList.contains('lightbox')) close();
  });
}

/* ------------------------------------------------------------ pass */

function downloadPass(info, slug, sessionToken) {
  const target = `${location.origin}/c/${slug}?t=${encodeURIComponent(sessionToken)}`;
  const safeTarget = target.replace(/&/g, '&amp;');
  const title = `Darius · ${info.name}`;
  const file = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)}</title>
<meta http-equiv="refresh" content="0;url=${safeTarget}">
<style>
  :root{color-scheme:light}*{box-sizing:border-box}
  body{margin:0;min-height:100vh;display:grid;place-items:center;background:#F7F2E7;color:#17161A;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;padding:24px}
  main{max-width:460px;text-align:center;background:#FFFDF8;border:1.5px solid #17161A;border-radius:18px;box-shadow:5px 5px 0 #17161A;padding:34px 28px}
  .mark{width:56px;height:56px;margin:0 auto 18px}
  .mark svg{width:100%;height:100%;display:block;border-radius:14px}
  h1{font-size:20px;margin:0 0 8px}p{color:#5B574E;line-height:1.55;margin:0 0 20px}
  a{display:inline-flex;align-items:center;justify-content:center;background:#17161A;color:#FAF6EE;text-decoration:none;font-weight:700;padding:11px 18px;border-radius:10px}
  small{display:block;margin-top:16px;color:#777166}
</style>
</head>
<body>
<main>
  <div class="mark">${logoMark()}</div>
  <h1>Opening your chat with ${esc(info.name)}</h1>
  <p>This private pass reconnects you to the same conversation. If it does not open automatically, use the button below.</p>
  <a href="${safeTarget}">Continue to chat</a>
  <small>Keep this file private. It opens your personal thread.</small>
</main>
<script>location.replace(${JSON.stringify(target)});</script>
</body>
</html>`;
  const blob = new Blob([file], { type: 'text/html;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `darius-${slug}-chat.html`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}

/* ------------------------------------------------------------ dead ends */

function inactivePage(info) {
  return `<div class="public-shell" style="${brandVars(info.brand_color)}">
    <header class="public-topbar">
      <span class="brand brand-small">${logoMark()}<span class="brand-copy"><span class="brand-name">Darius</span></span></span>
      <span class="chip ghost">${icon('clock')} Not live</span>
    </header>
    <main class="public-main dead-main">
      <div class="card dead-card">
        <span class="dead-icon">${icon('clock')}</span>
        <p class="eyebrow">Private conversation</p>
        <h1 class="display">${esc(info.name)}</h1>
        <p class="lede">This agent is not taking visitors right now. ${esc(info.owner || 'The host')} is still setting things up — check back soon.</p>
        <a class="btn btn-ghost" href="/">${icon('arrowLeft')} Back to Darius</a>
      </div>
    </main>
  </div>`;
}

function deadEnd(msg) {
  return `<div class="public-shell">
    <header class="public-topbar">
      <span class="brand brand-small">${logoMark()}<span class="brand-copy"><span class="brand-name">Darius</span></span></span>
    </header>
    <main class="public-main dead-main">
      <div class="card dead-card">
        <span class="dead-icon">${icon('alert')}</span>
        <p class="eyebrow">Link unavailable</p>
        <h1 class="display">This chat could not open</h1>
        <p class="lede">${esc(msg)}</p>
        <p class="muted small">Double-check the link, or ask the host for a fresh one.</p>
        <a class="btn btn-ghost" href="/">${icon('arrowLeft')} Back to Darius</a>
      </div>
    </main>
  </div>`;
}

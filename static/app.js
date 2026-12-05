// Nyra call client: mic -> 16 kHz PCM -> server -> Gemini Live; 24 kHz PCM back -> speaker.
const $ = (id) => document.getElementById(id);
let ws = null, micCtx = null, micStream = null, worklet = null;
let playCtx = null, nextTime = 0, sources = [];
let live = false, curWho = null, curEl = null;

async function loadScenarios() {
  const list = await (await fetch('/api/scenarios')).json();
  const sel = $('scenario');
  sel.innerHTML = list.map(s => `<option value="${s.key}" data-mode="${s.mode}">${s.label}</option>`).join('');
  sel.onchange = onScenario; onScenario();
}

async function onScenario() {
  const sel = $('scenario'), mode = sel.selectedOptions[0].dataset.mode;
  const hints = {
    onboarding: 'You play a new loan agent who has never worked with the platform. Nyra qualifies you, grades you and sends a sign-up link.',
    service: 'You play an existing partner asking about a file, pending documents or your payout.',
    sales: 'Nyra places an outbound sales call to a dormant partner. Compliance checks run before the call is allowed.'
  };
  $('scHint').textContent = hints[mode];
  const pf = $('preflight');
  if (mode !== 'sales') { pf.classList.add('hidden'); return; }
  const r = await (await fetch('/api/preflight/' + sel.value)).json();
  renderPreflight(r);
}

function renderPreflight(r) {
  const pf = $('preflight');
  pf.className = 'preflight ' + (r.allowed ? 'pass' : 'block');
  pf.innerHTML = `<h3>${r.allowed ? '✅ Compliance pre-flight passed' : '⛔ Compliance pre-flight: call blocked'}</h3>` +
    r.checks.map(c => `<div class="row">${c.ok ? '✔' : '✖'} <span><b>${c.rule}:</b> ${c.detail}</span></div>`).join('') +
    (r.warnings || []).map(w => `<div class="row">⚠ <span>${w}</span></div>`).join('');
}

function setStatus(t) { $('status').textContent = t; }

function addTurn(who, text) {
  const box = $('transcript');
  if (who !== curWho || !curEl) {
    curEl = document.createElement('p');
    curEl.className = 'turn ' + (who === 'Nyra' ? 'nyra' : 'caller');
    curEl.innerHTML = `<b>${who}</b><br><span></span>`;
    box.appendChild(curEl); curWho = who;
  }
  curEl.querySelector('span').textContent += text;
  box.scrollTop = box.scrollHeight;
}
function sysLine(t) {
  const p = document.createElement('p'); p.className = 'turn sys'; p.textContent = t;
  $('transcript').appendChild(p); curWho = null; curEl = null;
}

function addEvent(cls, label, html) {
  const box = $('events');
  if (box.querySelector('.empty')) box.innerHTML = '';
  const d = document.createElement('div'); d.className = 'ev ' + cls;
  d.innerHTML = `<b>${label}</b><div>${html}</div>`;
  box.prepend(d);
}

function addWhatsApp(m) {
  const box = $('wa');
  if (box.querySelector('.empty')) box.innerHTML = '';
  const d = document.createElement('div'); d.className = 'bubble';
  d.innerHTML = `<span class="tag">${m.template.replace(/_/g, ' ')} · ${m.language || ''}</span><br>${esc(m.text)}` +
    (m.context ? `<br><i>${esc(m.context)}</i>` : '') + `<small>To ${esc(m.to)} · ${m.time} ✓✓</small>`;
  box.appendChild(d); box.scrollTop = box.scrollHeight;
}
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

// ---------- audio out
function playPcm(buf) {
  if (!playCtx) return;
  const i16 = new Int16Array(buf);
  const f32 = new Float32Array(i16.length);
  for (let i = 0; i < i16.length; i++) f32[i] = i16[i] / 32768;
  const ab = playCtx.createBuffer(1, f32.length, 24000);
  ab.copyToChannel(f32, 0);
  const src = playCtx.createBufferSource();
  src.buffer = ab; src.connect(playCtx.destination);
  nextTime = Math.max(nextTime, playCtx.currentTime + 0.03);
  src.start(nextTime); nextTime += ab.duration;
  sources.push(src);
  src.onended = () => { sources = sources.filter(s => s !== src); if (!sources.length) $('callBtn').classList.remove('speaking'); };
  $('callBtn').classList.add('speaking');
}
function stopPlayback() {
  sources.forEach(s => { try { s.stop(); } catch (e) {} });
  sources = []; nextTime = 0; $('callBtn').classList.remove('speaking');
}

// ---------- audio in
async function startMic() {
  micStream = await navigator.mediaDevices.getUserMedia({ audio: {
    channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
  micCtx = new AudioContext();
  await micCtx.audioWorklet.addModule('/static/pcm-worklet.js');
  const srcNode = micCtx.createMediaStreamSource(micStream);
  worklet = new AudioWorkletNode(micCtx, 'pcm-capture');
  const ratio = micCtx.sampleRate / 16000;
  let pending = [], acc = 0;
  worklet.port.onmessage = (e) => {
    const input = e.data;
    // simple decimation with averaging
    for (let i = 0; i < input.length; i++) {
      acc += 1;
      if (acc >= ratio) { acc -= ratio; pending.push(input[i]); }
    }
    if (pending.length >= 640 && ws && ws.readyState === 1) { // 40 ms
      // Echo guard: while Nyra is talking, speaker echo is quieter than a person barging in.
      let e = 0; for (let i = 0; i < pending.length; i++) e += pending[i] * pending[i];
      const rms = Math.sqrt(e / pending.length);
      const nyraTalking = sources.length > 0;
      const gate = nyraTalking && rms < 0.045;
      const out = new Int16Array(pending.length);
      for (let i = 0; i < pending.length; i++) {
        const s = gate ? 0 : Math.max(-1, Math.min(1, pending[i])); out[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
      }
      ws.send(out.buffer); pending = [];
    }
  };
  srcNode.connect(worklet);
}
function stopMic() {
  try { worklet && worklet.disconnect(); } catch (e) {}
  try { micStream && micStream.getTracks().forEach(t => t.stop()); } catch (e) {}
  try { micCtx && micCtx.close(); } catch (e) {}
  worklet = micStream = micCtx = null;
}

// ---------- call control
async function startCall() {
  const scenario = $('scenario').value;
  $('transcript').innerHTML = ''; $('events').innerHTML = '<p class="empty">Connecting…</p>';
  $('wa').innerHTML = '<p class="empty">Messages Nyra sends during the call appear here.</p>';
  $('summary').classList.add('hidden'); curWho = null; curEl = null;
  playCtx = new AudioContext({ sampleRate: 24000 }); nextTime = 0;
  const proto = location.protocol === 'https:' ? 'wss' : 'ws';
  ws = new WebSocket(`${proto}://${location.host}/ws/call?scenario=${scenario}`);
  ws.binaryType = 'arraybuffer';
  live = true; $('callBtn').classList.add('live'); $('orbIcon').textContent = '✕'; setStatus('Connecting…');
  ws.onmessage = (e) => {
    if (e.data instanceof ArrayBuffer) { playPcm(e.data); return; }
    handle(JSON.parse(e.data));
  };
  ws.onclose = () => endUi();
  ws.onopen = async () => {
    try { await startMic(); } catch (err) { setStatus('Microphone blocked - you can still type to Nyra below.'); }
  };
}

function handle(m) {
  switch (m.type) {
    case 'status':
      if (m.text === 'connected') { setStatus('Live · speak now · you can interrupt Nyra any time'); addEvent('ok', 'connected', `Gemini Live model <code>${m.model}</code> · call ${m.call_id}`); }
      else { setStatus(m.text); sysLine(m.text); }
      break;
    case 'preflight': renderPreflight(m); addEvent(m.allowed ? 'ok' : 'guardrail', 'compliance pre-flight', m.allowed ? 'Consent, DND, opt-out and calling-hours checks passed' : 'Call blocked'); break;
    case 'blocked': addEvent('guardrail', 'call blocked', esc(m.text)); sysLine('Outbound call blocked by compliance guardrails. No call was placed.'); break;
    case 'transcript': addTurn(m.who, m.text); break;
    case 'interrupted': stopPlayback(); sysLine('↯ caller interrupted - Nyra stopped and is listening'); addEvent('ok', 'barge-in', 'Caller interrupted; playback stopped instantly'); break;
    case 'turn_complete': curWho = null; curEl = null; break;
    case 'tool': addEvent('tool', 'tool call · ' + m.name, `<code>${esc(JSON.stringify(m.args))}</code>`); break;
    case 'crm': addEvent('crm', 'crm update', esc(m.text)); break;
    case 'whatsapp': addWhatsApp(m.message); addEvent('crm', 'whatsapp sent', esc(m.message.template)); break;
    case 'handoff': addEvent('handoff', 'human handoff', esc(m.record.summary || m.text)); break;
    case 'guardrail': addEvent('guardrail', 'guardrail', esc(m.text)); break;
    case 'compliance_ok': addEvent('ok', 'compliance', esc(m.text)); break;
    case 'summary': showSummary(m.summary, m.call); break;
    case 'error': setStatus(m.text); sysLine(m.text); break;
  }
}

function showSummary(s, c) {
  const el = $('summary'); el.classList.remove('hidden');
  el.innerHTML = `<h3>Post-call summary (Gemini)</h3>
   <p>${esc(s.summary)}</p>
   <p><b>Language:</b> ${esc(s.language)}${s.code_switching ? ' (code-switched)' : ''} · <b>Sentiment:</b> ${esc(s.sentiment)} · <b>Duration:</b> ${c.duration_sec}s</p>
   <p><b>Objections:</b> ${esc((s.objections || []).join('; ') || 'none')}</p>
   <p><b>Next step:</b> ${esc(s.next_step)}</p>
   <p><b>Compliance:</b> ${s.compliance_ok ? '✅' : '⚠'} ${esc(s.compliance_notes || '')}</p>
   ${c.outcome ? `<p><b>Outcome:</b> ${esc(c.outcome)} ${c.converted ? '· counted as conversion' : ''}</p>` : ''}`;
}

function endCall() {
  if (ws && ws.readyState === 1) ws.send(JSON.stringify({ type: 'end' }));
  stopMic(); setStatus('Ending call…');
}
function endUi() {
  live = false; stopMic(); stopPlayback();
  $('callBtn').classList.remove('live'); $('orbIcon').textContent = '📞';
  if (!$('status').textContent.startsWith('Daily') && !$('status').textContent.startsWith('All')) setStatus('Call ended · tap to call again');
}

$('callBtn').onclick = () => (live ? endCall() : startCall());
$('typeForm').onsubmit = (e) => {
  e.preventDefault();
  const t = $('typeIn').value.trim(); if (!t || !ws || ws.readyState !== 1) return;
  ws.send(JSON.stringify({ type: 'text', text: t })); addTurn('Caller', t); curWho = null; $('typeIn').value = '';
};
loadScenarios();

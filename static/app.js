const $ = id => document.getElementById(id);
let pin = localStorage.getItem("friday-pin") || prompt("ENTER FRIDAY PIN") || "";
let sessionId = localStorage.getItem("friday-session") || crypto.randomUUID();
let stream, ctx, meter, recorder, player, busy = false, free = false, manual = false, followUntil = 0;
localStorage.setItem("friday-session", sessionId);
const color = localStorage.getItem("friday-color") || "iron";
document.body.dataset.color = color;
document.querySelectorAll(".colors button").forEach(b => b.classList.toggle("active", b.dataset.color === color));
document.querySelectorAll(".colors button").forEach(b => b.onclick = () => {
  document.body.dataset.color = b.dataset.color;
  localStorage.setItem("friday-color", b.dataset.color);
  document.querySelectorAll(".colors button").forEach(x => x.classList.remove("active"));
  b.classList.add("active");
});
function state(text) { $("state").textContent = text; }
function add(text, user = false) {
  $("empty")?.remove();
  const row = document.createElement("div");
  row.className = "message" + (user ? " user" : "");
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;
  const time = document.createElement("small");
  time.textContent = new Date().toLocaleTimeString([], {hour:"2-digit", minute:"2-digit"});
  bubble.append(time);
  row.append(bubble);
  $("log").append(row);
  $("log").scrollTop = $("log").scrollHeight;
}
function idle() {
  busy = false;
  state(free ? "LISTENING FOR FRIDAY" : "STANDING BY");
  if (free) listen(false);
}
function show(data, spoken = false) {
  if (spoken && data.said) add(data.said, true);
  add(data.reply);
  if (!data.audio) return idle();
  busy = true;
  state("SPEAKING");
  if (recorder && recorder.state === "recording") { recorder.drop = true; recorder.stop(); }
  player = player || new Audio();
  player.src = "data:audio/wav;base64," + data.audio;
  player.onended = () => { followUntil = Date.now() + 30000; idle(); };
  player.play().catch(() => { add("Tap MIC once to allow sound."); idle(); });
}
async function send(url, body, type, wake = false) {
  busy = true;
  state("PROCESSING");
  try {
    const headers = {"X-Pin": pin, "X-Session": sessionId, "Content-Type": type};
    if (wake) headers["X-Wake"] = "1";
    const response = await fetch(url, {method:"POST", body, headers});
    const data = await response.json();
    if (!response.ok) { add(data.detail || "Request failed."); return idle(); }
    if (data.ignored) return idle();
    show(data, url === "voice");
    loadSessions();
  } catch (error) {
    add("Request failed. Check the FRIDAY terminal.");
    idle();
  }
}
async function mic() {
  ctx = ctx || new AudioContext();
  await ctx.resume();
  if (stream) return;
  stream = await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true, noiseSuppression:true}});
  meter = ctx.createAnalyser();
  ctx.createMediaStreamSource(stream).connect(meter);
}
function listen(byHand) {
  if (!stream || recorder && recorder.state === "recording") return;
  const chunks = [], r = recorder = new MediaRecorder(stream), buffer = new Float32Array(meter.fftSize);
  let heard = false, quiet = 0, start = Date.now();
  manual = byHand;
  r.ondataavailable = e => chunks.push(e.data);
  const timer = byHand ? 0 : setInterval(() => {
    meter.getFloatTimeDomainData(buffer);
    const loud = Math.sqrt(buffer.reduce((sum, value) => sum + value * value, 0) / buffer.length) > 0.02;
    if (loud) { heard = true; quiet = 0; } else quiet += 100;
    const age = Date.now() - start;
    if ((heard && (quiet > 1200 || age > 15000)) || (!heard && age > 8000)) {
      r.drop = !heard; r.stop();
    }
  }, 100);
  r.onstop = () => {
    clearInterval(timer);
    if (r.drop) { if (!busy) idle(); return; }
    send("voice", new Blob(chunks, {type:r.mimeType}), r.mimeType,
         !byHand && Date.now() > followUntil);
  };
  r.start();
}
$("mic").onclick = async () => {
  try { await mic(); } catch (error) { return add("Microphone blocked."); }
  if (manual && recorder && recorder.state === "recording") {
    recorder.stop(); $("mic").classList.remove("listening"); return;
  }
  if (player) player.pause();
  busy = true;
  setTimeout(() => { busy = false; listen(true); $("mic").classList.add("listening"); state("LISTENING"); }, 150);
};
$("free").onclick = async () => {
  try { await mic(); } catch (error) { return add("Microphone blocked."); }
  free = !free;
  $("free").textContent = free ? "DEACTIVATE" : "ACTIVATE";
  if (free) return send("text", JSON.stringify({text:"Greet me and give a one sentence status report."}), "application/json");
  if (recorder && recorder.state === "recording") { recorder.drop = true; recorder.stop(); }
  idle();
};
$("form").onsubmit = event => {
  event.preventDefault();
  const text = $("text").value.trim();
  if (!text || busy) return;
  $("text").value = "";
  add(text, true);
  send("text", JSON.stringify({text}), "application/json");
};
document.querySelectorAll(".quick").forEach(button => button.onclick = () => {
  $("text").value = button.dataset.command;
  $("form").requestSubmit();
});
function resetSession() {
  sessionId = crypto.randomUUID();
  localStorage.setItem("friday-session", sessionId);
  $("log").innerHTML = '<div id="empty" class="empty"><b>NEW SESSION</b><span>Awaiting your command.</span></div>';
  $("session-title").textContent = "NEW SESSION";
  loadSessions();
}
function loadSessions() {
  fetch("sessions", {headers:{"X-Pin":pin}})
    .then(r => r.json()).then(list => {
      $("sessions").innerHTML = "";
      list.forEach(item => {
        const button = document.createElement("button");
        button.className = "session" + (item.id === sessionId ? " active" : "");
        button.textContent = item.title;
        button.onclick = () => openSession(item.id);
        $("sessions").append(button);
      });
    }).catch(() => {});
}
async function openSession(id) {
  try {
    const response = await fetch("sessions/" + encodeURIComponent(id), {headers:{"X-Pin":pin}});
    if (!response.ok) return;
    const session = await response.json();
    sessionId = id;
    localStorage.setItem("friday-session", id);
    $("session-title").textContent = session.title;
    $("log").innerHTML = "";
    session.turns.forEach(turn => { add(turn.user, true); add(turn.reply); });
    loadSessions();
  } catch (error) { add("Could not load that conversation."); }
}
$("new-session").onclick = resetSession;
$("clear").onclick = async () => {
  try {
    const response = await fetch("clear", {method:"POST", headers:{"X-Pin":pin, "X-Session":sessionId}});
    if (!response.ok) throw Error();
    resetSession();
  } catch (error) { add("Could not clear the session."); }
};
$("export").onclick = async () => {
  try {
    const response = await fetch("sessions/" + encodeURIComponent(sessionId) + "/export", {headers:{"X-Pin":pin}});
    if (!response.ok) throw Error();
    const data = await response.json();
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([data.text], {type:"text/plain"}));
    link.download = "friday-conversation.txt";
    link.click();
    URL.revokeObjectURL(link.href);
  } catch (error) { add("Export is available after a message."); }
};
$("settings").onclick = async () => {
  $("settings-modal").classList.add("open");
  try {
    const response = await fetch("profile", {headers:{"X-Pin":pin}});
    const profile = await response.json();
    $("profile-name").value = profile.name || "";
    $("call-name").value = profile.call_name || "";
    $("profile-voice").value = profile.voice || "af_heart";
  } catch (error) { add("Could not load settings."); }
};
$("cancel-settings").onclick = () => $("settings-modal").classList.remove("open");
$("save-settings").onclick = async () => {
  try {
    const response = await fetch("profile", {
      method:"POST",
      headers:{"X-Pin":pin, "Content-Type":"application/json"},
      body:JSON.stringify({
        name:$("profile-name").value,
        call_name:$("call-name").value,
        voice:$("profile-voice").value
      })
    });
    if (!response.ok) throw Error();
    $("settings-modal").classList.remove("open");
    add("Settings saved.");
  } catch (error) { add("Could not save settings."); }
};
setInterval(async () => {
  if (busy || manual && recorder && recorder.state === "recording") return;
  try {
    const response = await fetch("due", {headers:{"X-Pin":pin}});
    if (!response.ok) return;
    const data = await response.json();
    if (data.reply) show(data);
  } catch (error) {
    $("connection").textContent = "CONNECTION LOST";
  }
}, 15000);
(async () => {
  const response = await fetch("due", {headers:{"X-Pin":pin}});
  if (!response.ok) {
    localStorage.removeItem("friday-pin");
    add("Wrong PIN. Refresh and enter the correct PIN.");
    return;
  }
  localStorage.setItem("friday-pin", pin);
  loadSessions();
  fetch("health").then(r => r.json()).then(data => {
    $("ollama-status").textContent = data.ollama ? "ONLINE" : "OFFLINE";
    $("voice-status").textContent = data.voice ? "READY" : "OFFLINE";
  }).catch(() => $("ollama-status").textContent = "UNKNOWN");
  try { await mic(); } catch (error) { add("Microphone unavailable."); }
})();

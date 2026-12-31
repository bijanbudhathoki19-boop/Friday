"""FastAPI web server and API routes."""
import datetime
import io
import platform
import secrets
import time

import ollama
import psutil
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from assistant import EARS, KOKORO, HISTORIES, LOCK, answer, speak
from core import DATA, MODEL, PIN, STARTED, VISION, load, save

app = FastAPI(title="FRIDAY")
STATIC = __file__.replace("web.py", "static")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
FAILS = []
WARNED = [0.0]


def check(pin):
    now = time.time()
    FAILS[:] = [item for item in FAILS if now - item < 300]
    if len(FAILS) >= 10:
        raise HTTPException(429, "Too many wrong PINs. Wait 5 minutes.")
    if not secrets.compare_digest(pin.encode(), PIN.encode()):
        FAILS.append(now)
        raise HTTPException(401, "Wrong PIN")


@app.get("/")
def home():
    return FileResponse(STATIC + "/index.html")


@app.post("/text")
def text(body: dict, x_pin: str = Header(""), x_session: str = Header("default")):
    check(x_pin)
    return answer(str(body.get("text", "")).strip(), x_session[:80])


@app.post("/clear")
def clear(x_pin: str = Header(""), x_session: str = Header("default")):
    check(x_pin)
    session_id = x_session[:80]
    with LOCK:
        HISTORIES.pop(session_id, None)
    data = load()
    data["sessions"].pop(session_id, None)
    save(data)
    return {"ok": True}


@app.post("/voice")
async def voice(request: Request, x_pin: str = Header(""),
                x_wake: str = Header(""), x_session: str = Header("default")):
    check(x_pin)
    data = await request.body()

    def work():
        try:
            parts, _ = EARS.transcribe(io.BytesIO(data), language="en", vad_filter=True)
            said = " ".join(part.text for part in parts).strip()
            if x_wake and "friday" not in said.lower():
                return {"ignored": True}
            return answer(said, x_session[:80])
        except Exception as error:
            return {"said": "", "reply": f"Voice error: {error}", "audio": ""}

    return await run_in_threadpool(work)


@app.get("/due")
def due(x_pin: str = Header("")):
    check(x_pin)
    data, now = load(), time.time()
    ready = [r["text"] for r in data["reminders"] if r["at"] <= now]
    if ready:
        data["reminders"] = [r for r in data["reminders"] if r["at"] > now]
        save(data)
    battery = psutil.sensors_battery()
    if (battery and battery.percent <= 20 and not battery.power_plugged
            and now - WARNED[0] > 1800):
        WARNED[0] = now
        ready.append(f"battery is at {round(battery.percent)} percent. Please plug in")
    if not ready:
        return {}
    call_name = load()["profile"].get("call_name", "Boss")
    text = call_name + ", " + ". ".join(ready) + "."
    voice_name = load()["profile"].get("voice", "af_heart")
    return {"reply": text, "audio": speak(text, voice_name)}


@app.get("/health")
def health():
    try:
        ollama.list()
        ollama_ok = True
    except Exception:
        ollama_ok = False
    return {
        "ok": True,
        "uptime_seconds": round(time.time() - STARTED),
        "ollama": ollama_ok,
        "chat_model": MODEL,
        "vision_model": VISION,
        "whisper": EARS is not None,
        "voice": KOKORO is not None,
        "data": str(DATA),
        "platform": platform.platform(),
    }


@app.get("/profile")
def profile(x_pin: str = Header("")):
    check(x_pin)
    return load()["profile"]


@app.post("/profile")
def update_profile(body: dict, x_pin: str = Header("")):
    check(x_pin)
    allowed = {"af_heart", "am_adam", "bf_emma", "bm_george"}
    data = load()
    profile_data = data["profile"]
    profile_data["name"] = str(body.get("name", profile_data["name"])).strip()[:60] or "Boss"
    profile_data["call_name"] = str(body.get("call_name", profile_data["call_name"])).strip()[:30] or "Boss"
    voice_name = str(body.get("voice", profile_data["voice"]))
    profile_data["voice"] = voice_name if voice_name in allowed else "af_heart"
    save(data)
    return profile_data


@app.get("/sessions")
def sessions(x_pin: str = Header("")):
    check(x_pin)
    return [
        {"id": sid, "title": item.get("title", "Conversation"),
         "created": item.get("created", 0), "updated": item.get("updated", 0),
         "turns": len(item.get("turns", []))}
        for sid, item in load()["sessions"].items()
    ]


@app.get("/sessions/{session_id}")
def session_detail(session_id: str, x_pin: str = Header("")):
    check(x_pin)
    session = load()["sessions"].get(session_id)
    if not session:
        raise HTTPException(404, "Conversation not found")
    return session


@app.get("/sessions/{session_id}/export")
def export_session(session_id: str, x_pin: str = Header("")):
    check(x_pin)
    session = load()["sessions"].get(session_id)
    if not session:
        raise HTTPException(404, "Conversation not found")
    lines = [f"FRIDAY conversation — {session.get('title', 'Conversation')}"]
    for turn in session.get("turns", []):
        at = datetime.datetime.fromtimestamp(turn["at"]).strftime("%Y-%m-%d %H:%M")
        lines += [f"\n[{at}] You: {turn['user']}",
                  f"[{at}] FRIDAY: {turn['reply']}"]
    return {"text": "\n".join(lines)}

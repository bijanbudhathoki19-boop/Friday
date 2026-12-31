"""Configuration and simple local data storage."""
import json
import os
import pathlib
import secrets
import time

MODEL = os.getenv("FRIDAY_MODEL", "qwen3:8b")
VISION = os.getenv("FRIDAY_VISION", "qwen3-vl:4b")
PIN = os.getenv("FRIDAY_PIN") or f"{secrets.randbelow(10**8):08d}"
HOST = os.getenv("FRIDAY_HOST", "127.0.0.1")
PORT = int(os.getenv("FRIDAY_PORT", "8000"))
VOICE = os.getenv("FRIDAY_VOICE", "af_heart")
STARTED = time.time()
HOME = pathlib.Path.home() / "friday_files"
HOME.mkdir(exist_ok=True)
DATA = HOME / ".data.json"


def default_data():
    return {
        "version": 3,
        "memory": [],
        "reminders": [],
        "profile": {"name": "Boss", "call_name": "Boss", "voice": VOICE},
        "preferences": {"theme": "iron"},
        "sessions": {},
    }


def load():
    try:
        saved = json.loads(DATA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        saved = {}
    data = default_data()
    for key in ("memory", "reminders", "sessions"):
        if isinstance(saved.get(key), type(data[key])):
            data[key] = saved[key]
    for key in ("profile", "preferences"):
        if isinstance(saved.get(key), dict):
            data[key].update(saved[key])
    return data


def save(data):
    temp = DATA.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(DATA)


def record_turn(session_id, user_text, reply, context):
    data = load()
    session = data["sessions"].setdefault(session_id, {
        "title": "New conversation",
        "created": time.time(),
        "updated": time.time(),
        "turns": [],
    })
    if session["title"] == "New conversation" and user_text:
        session["title"] = user_text.strip()[:42]
    session["updated"] = time.time()
    session["turns"].append({"at": time.time(), "user": user_text, "reply": reply})
    session["turns"] = session["turns"][-200:]
    session["context"] = context[-30:]
    data["sessions"] = dict(sorted(data["sessions"].items(),
                                   key=lambda item: item[1].get("updated", 0),
                                   reverse=True))
    save(data)

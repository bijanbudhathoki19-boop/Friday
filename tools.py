"""Simple tools that FRIDAY can call."""
import ctypes
import datetime
import io
import json
import os
import pathlib
import platform
import shutil
import time
import urllib.parse
import urllib.request
import webbrowser

import ollama
import psutil
from ddgs import DDGS
from PIL import ImageGrab

from core import HOME, VISION, load, save


def get_time():
    return datetime.datetime.now().strftime("%A %d %B %Y, %I:%M %p")


def web_search(query):
    return json.dumps(list(DDGS().text(query, max_results=5)))


def remember(fact):
    data = load()
    fact = fact.strip()
    if not fact:
        return "Nothing to save."
    if fact.lower() not in [item.lower() for item in data["memory"]]:
        data["memory"].append(fact)
        data["memory"] = data["memory"][-100:]
        save(data)
    return "Saved."


def set_reminder(message, minutes):
    data = load()
    minutes = max(0.1, min(float(minutes), 525600))
    data["reminders"].append({
        "at": time.time() + minutes * 60,
        "text": message.strip(),
    })
    data["reminders"] = data["reminders"][-100:]
    save(data)
    return "Reminder set."


def open_website(url):
    if not url.startswith(("https://", "http://")):
        return "Only web addresses are allowed."
    webbrowser.open(url)
    return "Opened on the laptop."


def open_app(name):
    apps = {
        "calculator": "calc", "notepad": "notepad", "paint": "mspaint",
        "file explorer": "explorer", "settings": "ms-settings:",
        "chrome": "chrome", "edge": "msedge", "word": "winword",
        "excel": "excel", "camera": "microsoft.windows.camera:",
        "vscode": "code",
    }
    name = name.lower()
    if platform.system() != "Windows" or name not in apps:
        return "That app is not on the allowed list."
    os.startfile(apps[name])
    return "Opened."


def laptop_status():
    battery = psutil.sensors_battery()
    return (
        f"Battery {round(battery.percent) if battery else 'unknown'}%, "
        f"CPU {psutil.cpu_percent(0.5)}%, "
        f"RAM {psutil.virtual_memory().percent}%, "
        f"free disk {shutil.disk_usage(HOME).free // 10**9} GB"
    )


def safe_path(name):
    path = HOME / pathlib.Path(name).name
    if path.name.startswith("."):
        raise ValueError("Hidden files are not allowed.")
    return path


def list_files():
    names = [p.name for p in HOME.iterdir() if not p.name.startswith(".")]
    return ", ".join(names) or "Empty."


def read_file(name):
    return safe_path(name).read_text(encoding="utf-8")[:6000]


def write_note(name, text):
    with safe_path(name).open("x", encoding="utf-8") as file:
        file.write(text)
    return "File created."


def weather(city):
    def get(url):
        with urllib.request.urlopen(url, timeout=10) as response:
            return json.load(response)

    found = get(
        "https://geocoding-api.open-meteo.com/v1/search?count=1&name="
        + urllib.parse.quote(city)
    ).get("results")
    if not found:
        return "City not found."
    place = found[0]
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={place['latitude']}&longitude={place['longitude']}"
        "&current=temperature_2m,relative_humidity_2m,wind_speed_10m"
        "&daily=temperature_2m_max,temperature_2m_min,"
        "precipitation_probability_max&forecast_days=3&timezone=auto"
    )
    return json.dumps(get(url))


def play_youtube(query):
    for video in DDGS().videos(query, max_results=10):
        url = video.get("content", "")
        if url.startswith("https://www.youtube.com/"):
            webbrowser.open(url)
            return "Opened " + video.get("title", query)
    webbrowser.open(
        "https://www.youtube.com/results?search_query="
        + urllib.parse.quote(query)
    )
    return "Opened the YouTube search page."


def media_control(action):
    keys = {
        "play_pause": 0xB3, "next": 0xB0, "previous": 0xB1,
        "volume_up": 0xAF, "volume_down": 0xAE, "mute": 0xAD,
    }
    if platform.system() != "Windows" or action not in keys:
        return "Not available."
    for _ in range(5 if action.startswith("volume") else 1):
        ctypes.windll.user32.keybd_event(keys[action], 0, 0, 0)
        ctypes.windll.user32.keybd_event(keys[action], 0, 2, 0)
    return "Done."


def look_at_screen(question):
    shot = ImageGrab.grab()
    shot.thumbnail((1280, 1280))
    output = io.BytesIO()
    shot.save(output, "PNG")
    return ollama.chat(
        model=VISION,
        messages=[{"role": "user", "content": question,
                   "images": [output.getvalue()]}],
    ).message.content


def show_reminders():
    reminders = load()["reminders"]
    return "; ".join(
        f"{r['text']} at "
        f"{datetime.datetime.fromtimestamp(r['at']):%d %b %I:%M %p}"
        for r in reminders
    ) or "None."


def forget(word):
    if len(word) < 3:
        return "Please give a longer word."
    data = load()
    word = word.lower()
    data["memory"] = [m for m in data["memory"] if word not in m.lower()]
    data["reminders"] = [
        r for r in data["reminders"] if word not in r["text"].lower()
    ]
    save(data)
    return "Forgotten."


TOOLS = {
    function.__name__: function for function in (
        weather, play_youtube, media_control, look_at_screen,
        show_reminders, forget, get_time, web_search, remember,
        set_reminder, open_website, open_app, laptop_status,
        list_files, read_file, write_note,
    )
}

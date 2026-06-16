from flask import Flask, render_template, request, jsonify
import ollama
import webbrowser
import requests
from bs4 import BeautifulSoup
import threading
import time
import os

app = Flask(__name__)

# =========================
# AGENTS
# =========================

agents = {
    "Main Agent": {
        "system": "You are the main AI assistant.",
        "memory": [],
        "status": "ONLINE",
        "task": "",
        "xp": 0,
        "level": 1,
        "tasks_completed": 0
    },
    "Search Agent": {
        "system": "You search the internet.",
        "memory": [],
        "status": "IDLE",
        "task": "",
        "xp": 0,
        "level": 1,
        "tasks_completed": 0
    },
    "Browser Agent": {
        "system": "You open websites.",
        "memory": [],
        "status": "IDLE",
        "task": "",
        "xp": 0,
        "level": 1,
        "tasks_completed": 0
    },
    "Explorer Agent": {
        "system": "You open apps.",
        "memory": [],
        "status": "IDLE",
        "task": "",
        "xp": 0,
        "level": 1,
        "tasks_completed": 0
    },
    "Coding Agent": {
        "system": "You are an elite coding AI.",
        "memory": [],
        "status": "IDLE",
        "task": "",
        "xp": 0,
        "level": 1,
        "tasks_completed": 0
    }
}

# =========================
# AI CHAT
# =========================

def ai_chat(messages):
    stream = ollama.chat(
        model="llama3",
        messages=messages,
        stream=True
    )

    full_reply = ""
    for chunk in stream:
        full_reply += chunk["message"]["content"]

    return full_reply

# =========================
# SEARCH
# =========================

def search_web(query):
    url = f"https://html.duckduckgo.com/html/?q={query}"
    headers = {"User-Agent": "Mozilla/5.0"}

    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.text, "html.parser")

    results = soup.find_all("a", class_="result__a")

    return "\n".join([r.get_text() for r in results[:5]])

# =========================
# AUTONOMOUS WORKER (FIXED)
# =========================

def autonomous_worker(agent_name, task):

    agents[agent_name]["status"] = "WORKING"
    agents[agent_name]["task"] = task

    time.sleep(1)

    result = search_web(task)

    reply = ai_chat([
        {
            "role": "user",
            "content": f"Task: {task}\n\nSearch:\n{result}"
        }
    ])

    agents[agent_name]["memory"].append({
        "role": "assistant",
        "content": reply
    })

    # ================= XP SYSTEM =================

    agents[agent_name]["xp"] += 25
    agents[agent_name]["tasks_completed"] += 1

    if agents[agent_name]["xp"] >= agents[agent_name]["level"] * 100:
        agents[agent_name]["level"] += 1

    agents[agent_name]["status"] = "DONE"

# =========================
# ROUTES
# =========================

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/agents")
def get_agents():
    return jsonify([
        {
            "name": n,
            "status": a["status"],
            "task": a["task"],
            "xp": a["xp"],
            "level": a["level"],
            "tasks_completed": a["tasks_completed"]
        }
        for n, a in agents.items()
    ])

@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    message = data["message"]
    agent_name = data["agent"]
    agent = agents[agent_name]

    if agent_name == "Browser Agent":
        if message.startswith("open "):
            site = message.replace("open ", "")
            webbrowser.open("https://" + site)
            return jsonify({"reply": f"Opening {site}"})

    if agent_name == "Explorer Agent":
        apps = {
            "notepad": "notepad",
            "chrome": "start chrome",
            "discord": "start discord"
        }

        for k, v in apps.items():
            if k in message.lower():
                os.system(v)
                return jsonify({"reply": f"Opening {k}"})

    reply = ai_chat([
        {"role": "system", "content": agent["system"]},
        {"role": "user", "content": message}
    ])

    return jsonify({"reply": reply})

@app.route("/start_task", methods=["POST"])
def start_task():
    data = request.json

    thread = threading.Thread(
        target=autonomous_worker,
        args=(data["agent"], data["task"])
    )
    thread.start()

    return jsonify({"success": True})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
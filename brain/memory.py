import os
import json
from utils.helpers import BASE_DIR, get_timestamp

MEMORY_FILE = os.path.join(BASE_DIR, "memory.json")

def get_default_memory():
    return {
        "user_name": None,
        "preferences": {},
        "history": [],
        "reminders": []
    }

def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    memory = get_default_memory()
    save_memory(memory)
    return memory

def save_memory(memory):
    try:
        with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(memory, f, indent=2, ensure_ascii=False)
        return True
    except IOError as e:
        return False

def set_user_name(name):
    memory = load_memory()
    memory["user_name"] = name
    memory["history"].append({
        "action": "name_set",
        "value": name,
        "timestamp": get_timestamp()
    })
    save_memory(memory)

def get_user_name():
    memory = load_memory()
    return memory.get("user_name")

def add_to_history(command, response):
    memory = load_memory()
    memory["history"].append({
        "command": command,
        "response": response,
        "timestamp": get_timestamp()
    })
    if len(memory["history"]) > 100:
        memory["history"] = memory["history"][-100:]
    save_memory(memory)

def add_reminder(text, time):
    memory = load_memory()
    memory["reminders"].append({
        "text": text,
        "time": time,
        "created": get_timestamp(),
        "done": False
    })
    save_memory(memory)

def get_reminders():
    memory = load_memory()
    return [r for r in memory.get("reminders", []) if not r.get("done")]

def delete_reminder(index):
    memory = load_memory()
    reminders = memory.get("reminders", [])
    if 0 <= index < len(reminders):
        reminders[index]["done"] = True
        save_memory(memory)
        return True
    return False

def clear_reminders():
    memory = load_memory()
    memory["reminders"] = []
    save_memory(memory)

def clear_memory():
    save_memory(get_default_memory())

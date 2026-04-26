import webbrowser
import subprocess
import random
import re
import os
import platform
import shutil
from datetime import datetime
from utils.helpers import get_time, get_date, log
from brain.memory import set_user_name, get_user_name, add_to_history, add_reminder, get_reminders, clear_reminders

RESPONSES = {
    "greeting": ["Hello!", "Hi there!", "Hey!", "Good to hear from you!"],
    "acknowledge": ["Sure thing!", "Alright!", "Done!", "On it!", "Okay!"],
    "not_understood": ["I didn't catch that.", "Could you repeat that?", "Sorry, I didn't understand."],
    "goodbye": ["Goodbye!", "See you later!", "Take care!", "Bye!"]
}

def get_response(category):
    return random.choice(RESPONSES.get(category, ["Okay!"]))

class CommandHandler:
    def __init__(self, config, voice):
        self.config = config
        self.voice = voice
        self.commands = {
            "greeting": self._handle_greeting,
            "time": self._handle_time,
            "date": self._handle_date,
            "open_yt": self._handle_youtube,
            "open_google": self._handle_google,
            "open_app": self._handle_open_app,
            "google_search": self._handle_google_search,
            "my_name": self._handle_my_name,
            "set_name": self._handle_set_name,
            "who_are_you": self._handle_who_are_you,
            "exit": self._handle_exit,
            "reminder": self._handle_reminder,
            "show_reminders": self._handle_show_reminders,
            "clear_reminders": self._handle_clear_reminders,
            "system_info": self._handle_system_info,
            "weather": self._handle_weather,
            "volume_up": self._handle_volume_up,
            "volume_down": self._handle_volume_down,
            "shutdown_pc": self._handle_shutdown,
            "restart_pc": self._handle_restart,
            "unknown": self._handle_unknown
        }
    
    def process(self, command):
        command = command.lower().strip()
        user_name = get_user_name()
        greeting_name = user_name if user_name else "Boss"
        
        if "google search" in command or ("google" in command and "search" in command):
            return self.commands["google_search"](command)
        
        if "search " in command or "find " in command:
            return self.commands["google_search"](command)
        
        if "my name is" in command:
            return self.commands["set_name"](command)
        
        if "what is my name" in command or "who am i" in command:
            return self.commands["my_name"](command)
        
        if "time" in command:
            return self.commands["time"](command)
        
        if "date" in command:
            return self.commands["date"](command)
        
        if "open youtube" in command:
            return self.commands["open_yt"](command)
        
        if "open google" in command:
            return self.commands["open_google"](command)
        
        if command.startswith("open ") and command != "open google" and command != "open youtube":
            return self.commands["open_app"](command)
        
        if "remind" in command or "set reminder" in command or "remember" in command or "don't forget" in command or "wake me up" in command or "forgot" in command or "i need to be reminded" in command or "forget to" in command or "be reminded" in command or "hours" in command:
            return self.commands["reminder"](command)
        
        if "show reminders" in command or "what are my reminders" in command or "my reminders" in command:
            return self.commands["show_reminders"](command)
        
        if "clear reminders" in command or "delete reminders" in command:
            return self.commands["clear_reminders"](command)
        
        if "system info" in command or "about my computer" in command or "my pc specs" in command:
            return self.commands["system_info"](command)
        
        if "weather" in command:
            return self.commands["weather"](command)
        
        if "volume up" in command or "increase volume" in command:
            return self.commands["volume_up"](command)
        
        if "volume down" in command or "decrease volume" in command:
            return self.commands["volume_down"](command)
        
        if "shutdown computer" in command or "turn off computer" in command:
            return self.commands["shutdown_pc"](command)
        
        if "restart computer" in command or "reboot computer" in command:
            return self.commands["restart_pc"](command)
        
        if any(w in command for w in ["hello", "hi", "hey"]):
            return self.commands["greeting"](command, greeting_name)
        
        if any(w in command for w in ["exit", "stop", "quit", "bye"]):
            return self.commands["exit"](command)
        
        if "who are you" in command or "what are you" in command:
            return self.commands["who_are_you"](command)
        
        return self.commands["unknown"](command)
    
    def _handle_greeting(self, command, name):
        response = get_response("greeting")
        if name and name != "Boss":
            response = response.rstrip('!') + f", {name}!"
        return {"action": "speak", "text": response, "type": "normal"}
    
    def _handle_time(self, command):
        return {
            "action": "speak",
            "text": f"The time is {get_time()}",
            "type": "normal"
        }
    
    def _handle_date(self, command):
        return {
            "action": "speak",
            "text": f"Today is {get_date()}",
            "type": "normal"
        }
    
    def _handle_youtube(self, command):
        webbrowser.open("https://youtube.com")
        return {
            "action": "speak",
            "text": get_response("acknowledge") + " Opening YouTube.",
            "type": "normal"
        }
    
    def _handle_google(self, command):
        webbrowser.open("https://google.com")
        return {
            "action": "speak",
            "text": get_response("acknowledge") + " Opening Google.",
            "type": "normal"
        }
    
    def _handle_google_search(self, command):
        patterns = [
            r"google search (.+)",
            r"google find (.+)",
            r"search (.+)",
            r"find (.+)"
        ]
        
        query = None
        for pattern in patterns:
            match = re.search(pattern, command, re.IGNORECASE)
            if match:
                query = match.group(1).strip()
                break
        
        if query:
            url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            webbrowser.open(url)
            return {
                "action": "speak",
                "text": get_response("acknowledge") + f" Searching for {query}.",
                "type": "normal"
            }
        return {
            "action": "speak",
            "text": "What would you like me to search?",
            "type": "normal"
        }
    
    def _handle_open_app(self, command):
        app_name = command.replace("open ", "").strip()
        app_paths = self.config.get("app_paths", {})
        
        if app_name in app_paths:
            try:
                subprocess.Popen(app_paths[app_name])
                return {
                    "action": "speak",
                    "text": get_response("acknowledge") + f" Opening {app_name}.",
                    "type": "normal"
                }
            except Exception as e:
                log(f"Failed to open {app_name}: {e}", "error")
                return {
                    "action": "speak",
                    "text": f"Sorry, I couldn't open {app_name}.",
                    "type": "normal"
                }
        
        return {
            "action": "speak",
            "text": f"I don't know how to open {app_name}. Try: notepad, calculator, chrome, file explorer.",
            "type": "normal"
        }
    
    def _handle_my_name(self, command):
        name = get_user_name()
        if name:
            return {
                "action": "speak",
                "text": f"Your name is {name}.",
                "type": "normal"
            }
        return {
            "action": "speak",
            "text": "I don't know your name yet. Say 'my name is [your name]' to tell me.",
            "type": "normal"
        }
    
    def _handle_set_name(self, command):
        name = command.replace("my name is", "").strip().title()
        if name:
            set_user_name(name)
            return {
                "action": "speak",
                "text": f"Nice to meet you, {name}! I'll remember that.",
                "type": "normal"
            }
        return {
            "action": "speak",
            "text": "I didn't catch your name. Try 'my name is [your name]'.",
            "type": "normal"
        }
    
    def _handle_who_are_you(self, command):
        name = get_user_name()
        intro = f"I am Nova, your personal AI assistant."
        if name:
            intro += f" I'm here to help you, {name}."
        return {
            "action": "speak",
            "text": intro,
            "type": "normal"
        }
    
    def _handle_exit(self, command):
        return {
            "action": "exit",
            "text": get_response("goodbye") + " Shutting down.",
            "type": "final"
        }
    
    def _handle_reminder(self, command):
        time_info = ""
        task = command
        
        time_patterns = [
            (r"in\s+(\d{1,2})\s+hours?", "hours"),
            (r"after\s+(\d{1,2})\s+hours?", "hours"),
            (r"tonight\b", "tonight"),
            (r"midnight\b", "midnight"),
            (r"noon\b", "noon"),
            (r"tomorrow\s+(?:morning|evening|afternoon)", "tomorrow period"),
            (r"tomorrow\s+at\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)", "tomorrow time"),
            (r"tomorrow\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)", "tomorrow time"),
            (r"at\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)", "at time"),
            (r"(\d{1,2}(?::\d{2})?\s*(?:am|pm))", "time"),
        ]
        
        for pattern, ptype in time_patterns:
            match = re.search(pattern, command, re.IGNORECASE)
            if match:
                span = match.span()
                if ptype == "hours":
                    time_info = f" in {match.group(1)} hours"
                elif ptype == "tonight":
                    time_info = " tonight"
                elif ptype == "midnight":
                    time_info = " at midnight"
                elif ptype == "noon":
                    time_info = " at noon"
                elif ptype == "tomorrow period":
                    time_info = " tomorrow"
                elif ptype == "tomorrow time":
                    time_info = f" tomorrow at {match.group(1)}"
                elif ptype in ["at time", "time"]:
                    time_info = f" at {match.group(1)}"
                task = command[:span[0]].strip()
                break
        
        prefixes = ["remind me to", "remember to", "set reminder to", "reminder to", 
                    "remind me", "remember", "remind", "reminder", "don't forget to",
                    "i need to be reminded about", "i need a reminder for", 
                    "wake me up at", "forgot to", "forget to", "be reminded about",
                    "need to be reminded", "could you remind me", "can you remind me"]
        
        for prefix in prefixes:
            if task.lower().startswith(prefix):
                task = task[len(prefix):].strip()
                break
        
        task = re.sub(r'^(to|about|for|up)\s+', '', task, flags=re.IGNORECASE).strip()
        task = re.sub(r'^(at|in|the)\s+', '', task, flags=re.IGNORECASE).strip()
        task = re.sub(r'\s+(at|in)\s*$', '', task, flags=re.IGNORECASE).strip()
        task = re.sub(r'\s+', ' ', task).strip()
        task = re.sub(r'^(at|in)\s+', '', task, flags=re.IGNORECASE).strip()
        task = re.sub(r'\s*(at|in)\b', '', task, flags=re.IGNORECASE).strip()
        
        if task:
            full_reminder = (task + time_info).strip()
            full_reminder = re.sub(r'\s+', ' ', full_reminder).strip()
            full_reminder = re.sub(r'\bat\s+at\b', 'at', full_reminder, flags=re.IGNORECASE)
            full_reminder = re.sub(r'^at\s+', '', full_reminder).strip()
            add_reminder(full_reminder, get_time())
            return {
                "action": "speak",
                "text": f"Reminder set! I'll remember: {full_reminder}",
                "type": "normal"
            }
        
        return {
            "action": "speak",
            "text": "What would you like me to remind you about?",
            "type": "normal"
        }
    
    def _handle_show_reminders(self, command):
        reminders = get_reminders()
        if reminders:
            text = "Your reminders: "
            for i, r in enumerate(reminders[:5], 1):
                text += f"{i}. {r['text']}. "
            return {"action": "speak", "text": text, "type": "normal"}
        return {
            "action": "speak",
            "text": "You have no reminders set.",
            "type": "normal"
        }
    
    def _handle_clear_reminders(self, command):
        clear_reminders()
        return {
            "action": "speak",
            "text": "All reminders cleared!",
            "type": "normal"
        }
    
    def _handle_system_info(self, command):
        try:
            cpu = platform.processor()
            system = platform.system()
            release = platform.release()
            machine = platform.machine()
            python_version = platform.python_version()
            
            info = f"You're using {system} {release}. Your CPU is {cpu}. Machine type: {machine}."
            return {"action": "speak", "text": info, "type": "normal"}
        except Exception as e:
            return {"action": "speak", "text": "I couldn't get system information.", "type": "normal"}
    
    def _handle_weather(self, command):
        return {
            "action": "speak",
            "text": "I work completely offline, so I can't check the weather. For weather, you'd need an internet connection and a weather API.",
            "type": "normal"
        }
    
    def _handle_volume_up(self, command):
        try:
            import ctypes
            from ctypes import wintypes
            vk = 0xAF  # VK_VOLUME_UP
            keybd_event = ctypes.windll.user32.keybd_event
            keybd_event(vk, 0, 0, 0)
            keybd_event(vk, 0, 2, 0)
            return {"action": "speak", "text": "Volume increased!", "type": "normal"}
        except Exception as e:
            return {"action": "speak", "text": "Volume control failed.", "type": "normal"}
    
    def _handle_volume_down(self, command):
        try:
            import ctypes
            vk = 0xAE  # VK_VOLUME_DOWN
            keybd_event = ctypes.windll.user32.keybd_event
            keybd_event(vk, 0, 0, 0)
            keybd_event(vk, 0, 2, 0)
            return {"action": "speak", "text": "Volume decreased!", "type": "normal"}
        except Exception as e:
            return {"action": "speak", "text": "Volume control failed.", "type": "normal"}
    
    def _handle_shutdown(self, command):
        return {
            "action": "speak",
            "text": "Shutting down your computer in 10 seconds!",
            "type": "final",
            "system_action": "shutdown"
        }
    
    def _handle_restart(self, command):
        return {
            "action": "speak",
            "text": "Restarting your computer in 10 seconds!",
            "type": "final",
            "system_action": "restart"
        }
    
    def _handle_unknown(self, command):
        return {
            "action": "speak",
            "text": random.choice(RESPONSES["not_understood"]),
            "type": "silent"
        }
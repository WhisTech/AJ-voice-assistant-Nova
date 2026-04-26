import os
import json
import logging
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_FILE = os.path.join(BASE_DIR, "logs", "jarvis.log")
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")

LOGGER = None

def setup_logging():
    global LOGGER
    os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(LOG_FILE, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    LOGGER = logging.getLogger("Jarvis")
    return LOGGER

def log(message, level="info"):
    if LOGGER is None:
        setup_logging()
    getattr(LOGGER, level.lower())(message)

def get_default_config():
    return {
        "model_path": "model",
        "mic_index": 0,
        "silence_timeout": 10,
        "wake_words": ["jarvis", "hey jarvis", "hello jarvis"],
        "voice_rate": 160,
        "user_name": None,
        "app_paths": {
            "notepad": "notepad.exe",
            "calculator": "calc.exe",
            "chrome": "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
            "file_explorer": "explorer.exe"
        }
    }

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    config = get_default_config()
    save_config(config)
    return config

def save_config(config):
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2)

def get_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def get_date():
    return datetime.now().strftime("%B %d, %Y")

def get_time():
    return datetime.now().strftime("%I:%M %p")

def list_devices():
    import sounddevice as sd
    devices = []
    for i, dev in enumerate(sd.query_devices()):
        if dev['max_input_channels'] > 0:
            print(f"  [{i}] {dev['name']}")
            devices.append(i)
    return devices

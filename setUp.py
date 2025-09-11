import json
import os
from datetime import datetime
from difflib import unified_diff
import urllib.parse
import urllib.request
from wsgiref.simple_server import make_server

# --- File paths and Contraints --- #

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__)) # Directory of the script
CONFIG_PATH = os.path.join(SCRIPT_DIR, "config.json") # Configuration file path
LOG_PATH = os.path.join(SCRIPT_DIR, "bot.log") # Log file path
TEMP_PATH = os.path.join(SCRIPT_DIR, "last_timestamp.json") # Temporary storage for last timestamp
POST_COUNT_PATH = os.path.join(SCRIPT_DIR, "post_count.json") # File to track daily post count

# --- Helper functions --- #

def get_today():
    return datetime.now().strftime("%Y-%m-%d")

def load_post_count():
    if os.path.exists(POST_COUNT_PATH):
        with open(POST_COUNT_PATH, "r") as f:
            data = json.load(f)
            if data.get("date") == get_today():
                return data.get("count", 0) # Return count if date matches (today`s date)`)
    return 0 # Return 0 if file doesn't exist or date doesn't match

def save_post_count(count):
    with open(POST_COUNT_PATH, "w") as f:
        json.dump({"date": get_today(), "count": count}, f)

def load_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r") as f:
            return json.load(f)
    raise FileNotFoundError("Config file not found.")

def log_event(event_type, details):
    log_entry = f"{datetime.now().isoformat()} [{event_type.upper()}] {details}\n"
    with open(LOG_PATH, "a") as f:
        f.write(log_entry)
    print(log_entry.strip())

def load_last_timestamp():
    if os.path.exists(TEMP_PATH):
        with open(TEMP_PATH, "r") as f:
            return json.load(f).get("last_timestamp")
    return None

def save_last_timestamp(ts):
    with open(TEMP_PATH, "w") as f:
        json.dump({"last_timestamp": ts}, f)

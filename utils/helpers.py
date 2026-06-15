import hashlib
import json
import os

SETTINGS_FILE = os.path.expanduser("~/.mystudytime.json")

def hash_password(pwd):
    return hashlib.sha256(pwd.encode()).hexdigest()

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, 'r') as f:
            return json.load(f)
    return {"theme": "light", "notifications": True}

def save_settings(settings):
    with open(SETTINGS_FILE, 'w') as f:
        json.dump(settings, f)

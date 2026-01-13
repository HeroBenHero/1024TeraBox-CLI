import json
import os
import sys
from pathlib import Path

# Config storage in User Home Directory
CONFIG_DIR = os.path.join(Path.home(), ".1024terabox")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")

# Ensure the config directory exists
os.makedirs(CONFIG_DIR, exist_ok=True)

def load_config():
    if not os.path.exists(CONFIG_FILE):
        return {"remotes": {}}
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"remotes": {}}

def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

def get_remote(name):
    config = load_config()
    return config["remotes"].get(name)

def save_remote(name, session_data):
    config = load_config()
    if "remotes" not in config:
        config["remotes"] = {}
    
    config["remotes"][name] = session_data
    save_config(config)

def list_remotes():
    config = load_config()
    return list(config.get("remotes", {}).keys())

def delete_remote(name):
    config = load_config()
    if "remotes" in config and name in config["remotes"]:
        del config["remotes"][name]
        save_config(config)
        return True
    return False

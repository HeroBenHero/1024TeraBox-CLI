import os
import json
import requests
import sys
from . import config

# Helper to parse "remote:path" syntax
def parse_remote_path(path_str):
    """
    Parses 'remote:path' string.
    Returns (remote_name, actual_path).
    If no remote specified (no ':'), returns (None, path_str).
    """
    if ":" in path_str:
        parts = path_str.split(":", 1)
        # Handle Windows drive letters (C:/...) - minimal check
        # If part[0] is single char, it's likely a drive letter, not a remote.
        if len(parts[0]) > 1:
            return parts[0], parts[1]
    return None, path_str

def get_session_and_params(remote_name=None):
    if not remote_name:
        # Fallback: try to load the first available remote if none specified
        remotes = config.list_remotes()
        if not remotes:
            print("Error: No remotes configured. Run 'python main.py config' to add one.")
            sys.exit(1)
        remote_name = remotes[0]
        # print(f"No remote specified, using default: '{remote_name}'")

    data = config.get_remote(remote_name)
    if not data:
        print(f"Error: Remote '{remote_name}' not found.")
        sys.exit(1)
        
    session = requests.Session()
    cookies_list = data.get("cookies", [])
    for cookie in cookies_list:
        session.cookies.set(cookie["name"], cookie["value"], domain=cookie["domain"], path=cookie["path"])
    
    session.headers.update({
        "User-Agent": data.get("user_agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"),
        "Referer": "https://dm.1024terabox.com/main?category=all",
        "Origin": "https://dm.1024terabox.com",
        "Accept": "application/json, text/plain, */*",
        "Content-Type": "application/x-www-form-urlencoded"
    })

    return session, data.get("js_token"), data.get("bdstoken"), data.get("uk")

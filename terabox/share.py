import json
import os
import random
import requests
from . import auth

def share(path, remote_name=None, expired="0"):
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    
    # 1. Get FS_ID first
    parent_dir = os.path.dirname(path) or "/"
    name = os.path.basename(path)
    list_url = "https://dm.1024terabox.com/api/list"
    list_params = {
        "app_id": "250528", 
        "web": "1", 
        "channel": "dubox", 
        "clienttype": "0", 
        "jsToken": js_token, 
        "dir": parent_dir,
        "order": "time",
        "desc": "1"
    }
    
    fs_id = None
    max_retries = 5
    import time
    for attempt in range(max_retries):
        try:
            r = session.get(list_url, params=list_params)
            data = r.json()
            if data.get("errno") != 0:
                print(f"List API Error: {data}")
            
            file_list = data.get("list", [])
            for f in file_list:
                # Match exact or encoded name
                if f["server_filename"] == name or requests.utils.unquote(f["server_filename"]) == name:
                    fs_id = f["fs_id"]
                    break
            
            if fs_id:
                break
            
            print(f"DEBUG: File '{name}' not found. Attempt {attempt+1}/{max_retries}. Found {len(file_list)} items.")
            time.sleep(1)
        except Exception as e:
            print(f"DEBUG: List Request Failed: {e}")
            time.sleep(1)

    if not fs_id:
        print(f"Could not find fs_id for {path}")
        return None

    # 2. Share
    url = "https://dm.1024terabox.com/share/pset"
    params = {
        "app_id": "250528", "web": "1", "channel": "dubox", "clienttype": "0",
        "jsToken": js_token, "bdstoken": "", "from": ""
    }
    
    payload = {
        "schannel": "0",
        "channel_list": "[0]",
        "period": str(expired), 
        "path_list": json.dumps([path]),
        "fid_list": json.dumps([fs_id]),
        "pwd": "",
        "public": "1",
        "scene": ""
    }
    
    isis_logid = "".join([str(random.randint(0, 9)) for _ in range(19)])
    headers = {
        "Http-X-Isis-Logid": isis_logid,
        "Referer": f"https://dm.1024terabox.com/main?category=all&path={requests.utils.quote(parent_dir)}",
        "X-Requested-With": "XMLHttpRequest"
    }
    
    print(f"Sharing '{path}' (Remote: {remote_name})...")
    try:
        response = session.post(url, params=params, data=payload, headers=headers)
        result = response.json()
        if result.get("errno") == 0:
            link = result.get("shorturl") or result.get("link")
            print(f"Share Success: {link}")
            return link
        else:
            print(f"Share Failed: {result}")
            return None
    except Exception as e:
        print(f"Share Error: {e}")
        return None

import requests
import json
import re
import time
from . import auth
from . import manager

def transfer_items(session, surl, js_token, shareid, uk, fsid_list, dest_path):
    """Internal helper to call the transfer API for a list of fsids."""
    transfer_url = "https://dm.1024terabox.com/share/transfer"
    transfer_params = {
        "app_id": "250528", "web": "1", "channel": "dubox", "clienttype": "0",
        "jsToken": js_token, "bdstoken": "", "shareid": shareid, "from": uk,
        "ondup": "overwrite", "async": "1", "scene": "purchased_list"
    }
    transfer_data = {"fsidlist": json.dumps(fsid_list), "path": dest_path}
    headers = session.headers.copy()
    headers["Referer"] = f"https://dm.1024terabox.com/sharing/link?surl={surl}"
    headers["Origin"] = "https://dm.1024terabox.com"
    
    try:
        r = session.post(transfer_url, params=transfer_params, data=transfer_data, headers=headers)
        return r.json()
    except Exception as e:
        return {"errno": -1, "error": str(e)}

def save_smart_recursive(session, surl, js_token, shareid, uk, current_dir, dest_path, remote_name):
    """
    Tries to save items in current_dir. 
    If a folder save fails due to file limit or exists, it descends into it.
    """
    list_url = "https://dm.1024terabox.com/share/list"
    page = 1
    all_success = True
    
    while True:
        params = {
            "app_id": "250528", "web": "1", "channel": "dubox", "clienttype": "0",
            "jsToken": js_token, "shorturl": surl, "dir": current_dir,
            "page": str(page), "num": "100", "root": "1" if current_dir == "/" else "0"
        }
        try:
            r = session.get(list_url, params=params)
            data = r.json()
            if data.get("errno") != 0: break
            
            items = data.get("list", [])
            if not items: break
                
            for item in items:
                name = item["server_filename"]
                fs_id = item["fs_id"]
                
                max_retries = 3
                for attempt in range(max_retries):
                    res = transfer_items(session, surl, js_token, shareid, uk, [fs_id], dest_path)
                    if res.get("errno") == 111:
                        print(f"Task in progress for '{name}'. Retrying... (Attempt {attempt+1}/{max_retries})")
                        time.sleep(2)
                        continue
                    break
                
                if res.get("errno") == 0:
                    print(f"Successfully saved: {name}")
                elif (res.get("errno") in [2, 17, -1]) and str(item.get("isdir")) == "1":
                    # If it's a directory, and it failed (limit, error, or even already exists), 
                    # we should descend to ensure all its children are processed.
                    print(f"Descending into folder: {name}")
                    new_dest = (dest_path.rstrip("/") + "/" + name)
                    
                    # Create folder (ignores if already exists)
                    manager.mkdir(new_dest, remote_name=remote_name)
                    
                    if not save_smart_recursive(session, surl, js_token, shareid, uk, item["path"], new_dest, remote_name):
                        all_success = False
                elif res.get("errno") == 17:
                    print(f"Item already exists: {name}")
                else:
                    print(f"Failed to save '{name}': {res}")
                    all_success = False
            
            if len(items) < 100: break
            page += 1
        except Exception as e:
            print(f"Error during recursive save of {current_dir}: {e}")
            all_success = False
            break
            
    return all_success

def save(share_url, remote_path="/", remote_name=None):
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    if not remote_path.startswith("/"): remote_path = "/" + remote_path
    
    match = re.search(r"/s/([a-zA-Z0-9_-]+)", share_url)
    if not match: return False
    initial_surl = match.group(1)
    surl = initial_surl[1:] if initial_surl.startswith("1") else initial_surl
    
    print(f"Resolving share link '{surl}'...")
    
    # Initial call to get shareid/uk
    list_url = "https://dm.1024terabox.com/share/list"
    params = {
        "app_id": "250528", "web": "1", "channel": "dubox", "clienttype": "0",
        "jsToken": js_token, "shorturl": surl, "root": "1", "page": "1", "num": "100"
    }
    
    try:
        r = session.get(list_url, params=params)
        data = r.json()
        if data.get("errno") != 0:
            print(f"Error: {data}")
            return False
            
        shareid = data.get("shareid") or data.get("share_id")
        uk = data.get("uk")
        
        if not shareid or not uk:
            # Try fallback for shareid/uk
            info_url = "https://dm.1024terabox.com/api/shorturlinfo"
            info_r = session.get(info_url, params=params)
            info_data = info_r.json()
            if info_data.get("errno") == 0:
                shareid = info_data.get("shareid")
                uk = info_data.get("uk")
            else:
                print("Could not resolve share info.")
                return False

        print("Starting smart recursive save...")
        # Start from root of share
        return save_smart_recursive(session, surl, js_token, shareid, uk, "/", remote_path, remote_name)

    except Exception as e:
        print(f"Save failed: {e}")
        return False

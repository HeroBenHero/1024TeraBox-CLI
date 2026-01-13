import json
import os
from . import auth

def perform_manager_action(opera, filelist, remote_name=None):
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    # SWITCH TO XPAN API
    url = "https://dm.1024terabox.com/rest/2.0/xpan/file"
    
    params = {
        "method": "filemanager",
        "opera": opera,
        "bdstoken": bdstoken,
        "jsToken": js_token
    }
    
    # XPAN expects 'filelist' as a JSON string in 'data'
    # The format of items inside filelist remains the same for most ops
    payload = {"filelist": json.dumps(filelist)}
    
    print(f"Executing '{opera}' on {len(filelist)} items (via XPAN) (Remote: {remote_name})...")
    try:
        response = session.post(url, params=params, data=payload)
        response.raise_for_status()
        result = response.json()
        if result.get("errno") == 0:
            print(f"Success: {opera} complete.")
            return True
        else:
            print(f"Failed (errno {result.get('errno')}): {result}")
            return False
    except Exception as e:
        print(f"Request Error: {e}")
        return False

def rename(path, new_name, remote_name=None):
    return perform_manager_action("rename", [{"path": path, "newname": new_name}], remote_name=remote_name)

def move(paths, dest_dir, remote_name=None):
    if not isinstance(paths, list):
        paths = [paths]
    filelist = []
    for p in paths:
        filename = os.path.basename(p)
        filelist.append({"path": p, "dest": dest_dir, "newname": filename})
    return perform_manager_action("move", filelist, remote_name=remote_name)

def copy(paths, dest_dir, remote_name=None):
    if not isinstance(paths, list):
        paths = [paths]
    filelist = []
    for p in paths:
        filename = os.path.basename(p)
        filelist.append({"path": p, "dest": dest_dir, "newname": filename})
    return perform_manager_action("copy", filelist, remote_name=remote_name)

def delete(paths, remote_name=None):
    if not isinstance(paths, list):
        paths = [paths]
    # XPAN delete expects a list of paths (strings)
    return perform_manager_action("delete", paths, remote_name=remote_name)

def mkdir(path, remote_name=None):
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    
    url = "https://dm.1024terabox.com/rest/2.0/xpan/file"
    params = {
        "method": "create",
        "bdstoken": bdstoken,
        "jsToken": js_token
    }
    
    data = {
        "path": path,
        "isdir": "1",
        "size": "0",
        "block_list": "[]",
        "rtype": "1"
    }
    
    print(f"Creating folder '{path}' (via XPAN) (Remote: {remote_name})...")
    try:
        response = session.post(url, params=params, data=data)
        result = response.json()
        if result.get("errno") == 0:
            print(f"Success: Folder created.")
            return True
        else:
            print(f"Failed: {result}")
            return False
    except Exception as e:
        print(f"Request Error: {e}")
        return False
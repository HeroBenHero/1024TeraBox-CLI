from . import auth
from . import filter as tb_filter

def list_files(dir_path="/", remote_name=None, include=None, exclude=None, ext=None):
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    url = "https://dm.1024terabox.com/api/list"
    params = {
        "app_id": "250528", "web": "1", "channel": "dubox", "clienttype": "0",
        "jsToken": js_token, "dir": dir_path, "num": "100", "order": "time", "desc": "1"
    }
    
    print(f"Fetching file list for '{dir_path}' (Remote: {remote_name})...")
    try:
        r = session.get(url, params=params)
        r.raise_for_status()
        res = r.json()
        if res.get("errno") == 0:
            files = res.get("list", [])
            
            # Apply filters
            if include or exclude or ext:
                files = tb_filter.filter_items(files, include=include, exclude=exclude, ext=ext)
            
            print("\n--- File List ---")
            for f in files:
                f_type = "DIR " if f['isdir'] == 1 else "FILE"
                print(f" [{f_type}] {f['server_filename']}")
            print(f"Total items: {len(files)}")
            return files
        else:
            print(f"API Error: {res}")
            return None
    except Exception as e:
        print(f"Request failed: {e}")
        return None
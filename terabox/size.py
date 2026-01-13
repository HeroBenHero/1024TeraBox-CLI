from . import auth

def get_size_recursive(dir_path="/", remote_name=None):
    """
    Recursively calculates total size and file count of a directory.
    Returns (total_size_bytes, total_files, total_dirs)
    """
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    url = "https://dm.1024terabox.com/api/list"
    
    total_size = 0
    total_files = 0
    total_dirs = 0
    
    stack = [dir_path]
    
    while stack:
        current_dir = stack.pop()
        page = 1
        while True:
            params = {
                "app_id": "250528", "web": "1", "channel": "dubox", "clienttype": "0",
                "jsToken": js_token, "dir": current_dir, "num": "100", "page": str(page)
            }
            try:
                r = session.get(url, params=params)
                data = r.json()
                if data.get("errno") != 0: break
                
                items = data.get("list", [])
                if not items: break
                
                for item in items:
                    if item.get("isdir") == 1:
                        total_dirs += 1
                        stack.append(item.get("path"))
                    else:
                        total_files += 1
                        total_size += int(item.get("size", 0))
                
                if len(items) < 100: break
                page += 1
            except:
                break
                
    return total_size, total_files, total_dirs

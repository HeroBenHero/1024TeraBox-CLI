import requests
import json
from . import auth

def list_shares(remote_name=None):
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    url = "https://dm.1024terabox.com/share/teratransfer/sharelist"
    params = {
        "app_id": "250528",
        "web": "1",
        "channel": "dubox",
        "clienttype": "0",
        "jsToken": js_token,
        "page": "1",
        "page_size": "100"
    }
    
    print(f"Fetching shared links (Remote: {remote_name})...")
    try:
        r = session.get(url, params=params)
        r.raise_for_status()
        data = r.json()
        
        if data.get("errno") == 0:
            shares = data.get("data", {}).get("share_list", [])
            if not shares:
                print("No active shares found.")
                return []
                
            print("\n--- Active Shares ---")
            import datetime
            active_count = 0
            for s in shares:
                status = s.get("status")
                if status != 0:
                    continue
                    
                active_count += 1
                share_id = s.get("share_id")
                full_link = s.get("surl") 
                name = s.get("name") or "Unnamed"
                ctime = s.get("ctime")
                
                date_str = datetime.datetime.fromtimestamp(ctime).strftime('%Y-%m-%d %H:%M:%S')
                print(f" ID: {share_id} | Name: {name} | Link: {full_link} | Created: {date_str}")
            
            if active_count == 0:
                print("No active shares found.")
            else:
                print(f"Total active shares: {active_count}")
            return shares
        else:
            print(f"Error listing shares: {data}")
            return []
    except Exception as e:
        print(f"Request failed: {e}")
        return []

def delete_shares(share_ids, remote_name=None):
    """
    share_ids: list of share IDs or a single share ID string/int
    """
    if not isinstance(share_ids, list):
        share_ids = [share_ids]
        
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    url = "https://dm.1024terabox.com/share/cancel"
    params = {
        "app_id": "250528",
        "web": "1",
        "channel": "dubox",
        "clienttype": "0",
        "jsToken": js_token,
        "bdstoken": ""
    }
    
    # Payload is shareid_list=[id1,id2]
    payload = {
        "shareid_list": json.dumps(share_ids)
    }
    
    print(f"Deleting shares {share_ids} (Remote: {remote_name})...")
    try:
        r = session.post(url, params=params, data=payload)
        r.raise_for_status()
        data = r.json()
        
        if data.get("errno") == 0:
            print("Success: Shares cancelled.")
            return True
        else:
            print(f"Error deleting shares: {data}")
            return False
    except Exception as e:
        print(f"Request failed: {e}")
        return False

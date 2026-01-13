from . import auth

def get_quota(remote_name=None):
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    url = "https://dm.1024terabox.com/api/quota"
    params = {
        "app_id": "250528",
        "web": "1",
        "channel": "dubox",
        "clienttype": "0",
        "jsToken": js_token,
        "checkexpire": "1",
        "checkfree": "1"
    }
    try:
        r = session.get(url, params=params)
        return r.json()
    except Exception as e:
        return {"errno": -1, "errmsg": str(e)}

def get_info(remote_name=None):
    session, js_token, bdstoken, uk = auth.get_session_and_params(remote_name)
    if not uk:
        return {"errno": -1, "errmsg": "UK not found in config."}
        
    url = "https://dm.1024terabox.com/api/user/getinfo"
    params = {
        "app_id": "250528",
        "web": "1",
        "channel": "dubox",
        "clienttype": "0",
        "jsToken": js_token,
        "user_list": f'["{uk}"]',
        "need_relation": "0",
        "need_secret_info": "1",
        "bdstoken": bdstoken
    }
    try:
        r = session.get(url, params=params)
        return r.json()
    except Exception as e:
        return {"errno": -1, "errmsg": str(e)}

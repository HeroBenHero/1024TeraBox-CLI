from . import auth

def list_trash(remote_name=None):
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    url = "https://dm.1024terabox.com/api/recycle/list"
    params = {
        "app_id": "250528",
        "web": "1",
        "channel": "dubox",
        "clienttype": "0",
        "jsToken": js_token,
        "page": "1",
        "num": "100",
        "bdstoken": bdstoken
    }
    try:
        r = session.get(url, params=params)
        return r.json()
    except Exception as e:
        return {"errno": -1, "errmsg": str(e)}

def clear_trash(remote_name=None):
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    url = "https://dm.1024terabox.com/api/recycle/clear"
    params = {
        "app_id": "250528",
        "web": "1",
        "channel": "dubox",
        "clienttype": "0",
        "jsToken": js_token,
        "bdstoken": bdstoken,
        "async": "1"
    }
    try:
        r = session.post(url, params=params)
        return r.json()
    except Exception as e:
        return {"errno": -1, "errmsg": str(e)}

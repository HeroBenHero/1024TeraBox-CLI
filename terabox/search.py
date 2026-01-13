from . import auth

def search(keyword, remote_name=None):
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    url = "https://dm.1024terabox.com/api/search"
    params = {
        "app_id": "250528",
        "web": "1",
        "channel": "dubox",
        "clienttype": "0",
        "jsToken": js_token,
        "key": keyword,
        "order": "time",
        "desc": "1",
        "num": "100",
        "page": "1",
        "recursion": "1"
    }
    try:
        r = session.get(url, params=params)
        return r.json()
    except Exception as e:
        return {"errno": -1, "errmsg": str(e)}

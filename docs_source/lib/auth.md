# Authentication Module

## `terabox.auth`

### `login(remote_name, username=None, password=None)`

Authenticates a user and saves the session to the configuration.

*   **remote_name**: Unique identifier for the account.
*   **username**: (Optional) Terabox username.
*   **password**: (Optional) Terabox password.

Returns a `requests.Session` object.

### `get_session(remote_name)`

Retrieves an active session for the given remote. Refreshes if expired.

```python
session = auth.get_session("personal")
response = session.get("https://terabox.com/api/user/info")
```

# Library Overview

The `1024terabox` library is organized into modules reflecting core functionality.

## Core Modules

| Module | Description |
| :--- | :--- |
| `terabox.auth` | Authentication & session management. |
| `terabox.upload` | High-performance multi-threaded uploading. |
| `terabox.download` | File downloading logic. |
| `terabox.manager` | File operations (move, rename, delete). |
| `terabox.list` | Directory listing and metadata. |
| `terabox.share` | Share link management. |

## Quick Start

```python
import terabox
from terabox import auth, list as tb_list

# 1. Login (or load from config)
session = auth.login("personal", "username", "password")

# 2. List files
files = tb_list.list_files("/", remote_name="personal")
print(f"Found {len(files)} files")
```

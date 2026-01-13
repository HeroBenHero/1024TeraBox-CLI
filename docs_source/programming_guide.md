# TeraBox Python Module Guide

This guide explains how to use the `1024Terabox.py` script as a library in your own Python projects. This allows you to build custom automation workflows, bulk uploaders, or integrate TeraBox storage into your applications.

## Import

Ensure `1024Terabox.py` is in your Python path or the same directory.

```python
import sys
# If the file is in a subdirectory, append it to path
# sys.path.append("./1024TeraBox-CLI")

from 1024Terabox import terabox_upload, list_files
```

*Note: Since the filename starts with numbers, standard import might fail. It is recommended to rename the file to `terabox_client.py` or use `importlib`.*

### Using `importlib` (Recommended for current filename)

```python
import importlib.util
import sys

MODULE_PATH = "1024TeraBox-CLI/1024Terabox.py"
MODULE_NAME = "terabox"

spec = importlib.util.spec_from_file_location(MODULE_NAME, MODULE_PATH)
terabox = importlib.util.module_from_spec(spec)
sys.modules[MODULE_NAME] = terabox
spec.loader.exec_module(terabox)

# Now you can use it
terabox.terabox_upload("myfile.iso")
```

## Core Functions

### `terabox_upload(local_file, remote_dir="/", force_pcs=None)`

Uploads a local file to a specific remote directory.

**Parameters:**
- `local_file` (str): Path to the local file to upload.
- `remote_dir` (str): Destination directory on TeraBox (default: `/`).
- `force_pcs` (str, optional): Manually specify a PCS upload endpoint.

**Returns:**
- `dict`: The API response from the final `create` call (contains `fs_id`).

**Example:**

```python
result = terabox.terabox_upload("backup.zip", "/Backups")
print(f"Uploaded! File ID: {result.get('fs_id')}")
```

### `list_files(dir_path="/", page=1, num=100)`

Lists files and folders in a TeraBox directory.

**Parameters:**
- `dir_path` (str): Directory to list.
- `page` (int): Page number (1-based).
- `num` (int): Items per page.

**Returns:**
- `dict`: JSON response containing file list data.

**Example:**

```python
files = terabox.list_files("/Movies")
for item in files.get('list', []):
    print(item['server_filename'])
```

## Error Handling

The module raises standard Python exceptions (`RuntimeError`, `requests.RequestException`) when operations fail. It is best practice to wrap calls in `try...except` blocks.

```python
try:
    terabox.terabox_upload("important.doc")
except Exception as e:
    print(f"Upload failed: {e}")
```

## Advanced Customization

To change authentication programmatically without editing the source file, you can modify the global variables before calling functions (if imported):

```python
terabox.COOKIES = {"PANWEB": "...", ...}
terabox.JS_TOKEN = "new_token"
# Re-mount session if needed or just rely on the script using these globals
```

*Note: The current script implementation initializes the `SESSION` at the top level. To robustly change cookies at runtime, you might need to update `terabox.SESSION.cookies`.*

```python
terabox.SESSION.cookies.update(new_cookies_dict)
```

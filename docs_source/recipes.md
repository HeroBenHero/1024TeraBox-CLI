# Creative Recipes & Advanced Usage

Unlock the full potential of `1024teraboxcli` by importing it as a library. This guide provides "recipes" for complex automation tasks, batch operations, and custom integrations that go beyond simple CLI commands.

## Prerequisites

Ensure you have the library installed:
```bash
pip install 1024teraboxcli
```

In your Python script, import the necessary modules:
```python
import os
import terabox
from terabox import auth, list as tb_list, manager, upload, download, search

# Define which account config to use
REMOTE_NAME = "personal" 
```

---

## Recipe 1: Bulk Delete by Extension

Clean up your drive by deleting all files with a specific extension (e.g., `.tmp`, `.bak`) in a folder.

```python
target_dir = "/Downloads/Cache"
extension = ".tmp"

print(f"Scanning '{target_dir}' for *{extension} files...")

# Get list of files
files = tb_list.list_files(dir_path=target_dir, remote_name=REMOTE_NAME)

if not files:
    print("Directory empty or not found.")
    exit()

to_delete = []
for f in files:
    # Check if it's a file (isdir=0) and matches extension
    if f['isdir'] == 0 and f['server_filename'].endswith(extension):
        print(f"Marked for deletion: {f['path']}")
        to_delete.append(f['path'])

if to_delete:
    confirm = input(f"Delete {len(to_delete)} files? (y/n): ")
    if confirm.lower() == 'y':
        manager.delete(to_delete, remote_name=REMOTE_NAME)
        print("Cleanup complete.")
else:
    print("No matching files found.")
```

---

## Recipe 2: Mirror Local Folder to Remote

A simple script to recursively upload a local directory structure to Terabox, skipping files that already exist.

```python
local_root = "./MyImportantDocs"
remote_root = "/Backup/Docs"

# Ensure remote root exists
manager.mkdir(remote_root, remote_name=REMOTE_NAME)

for root, dirs, files in os.walk(local_root):
    for file in files:
        local_path = os.path.join(root, file)
        
        # Calculate relative path to maintain structure
        # e.g., ./MyImportantDocs/Sub/file.txt -> /Sub/file.txt
        rel_path = os.path.relpath(local_path, local_root)
        
        # Construct remote destination directory
        remote_dest_dir = os.path.join(remote_root, os.path.dirname(rel_path)).replace("\", "/")
        
        print(f"Syncing: {file} -> {remote_dest_dir}")
        
        # Upload with check_exists=True to skip duplicates
        upload.upload(
            local_path,
            remote_dest_dir,
            check_exists=True,
            remote_name=REMOTE_NAME
        )
```

---

## Recipe 3: Recursive Video Downloader

Search for all video files in your account and download them to a local folder.

```python
download_dir = "./AllVideos"
os.makedirs(download_dir, exist_ok=True)

print("Searching for videos...")
# Search is recursive by default
results = search.search("mp4", remote_name=REMOTE_NAME) 
items = results.get('list', [])

print(f"Found {len(items)} videos.")

for item in items:
    if item['isdir'] == 0:
        local_dest = os.path.join(download_dir, item['server_filename'])
        
        if os.path.exists(local_dest):
            print(f"Skipping {item['server_filename']} (already exists)")
            continue
            
        print(f"Downloading {item['server_filename']} ({item['size']} bytes)...")
        try:
            download.download(
                remote_path=item['path'], 
                local_path=local_dest,
                remote_name=REMOTE_NAME
            )
        except Exception as e:
            print(f"Failed to download {item['server_filename']}: {e}")
```

---

## Recipe 4: Headless / Environment Variable Auth

Ideal for CI/CD pipelines or servers where you cannot run the interactive `teraboxcli login` command. You can manually inject the credentials into the config system or monkey-patch the auth module.

### Approach A: Create Config File Manually

You can programmatically create the `~/.1024terabox/config.json` file before running your main logic.

```python
import json
import os
from pathlib import Path

config_dir = os.path.join(Path.home(), ".1024terabox")
os.makedirs(config_dir, exist_ok=True)

config_data = {
    "remotes": {
        "ci_runner": {
            "cookies": [
                {"name": "ndus", "value": "YOUR_NDUS_VALUE", "domain": ".terabox.com", "path": "/"}
            ],
            "js_token": "YOUR_JS_TOKEN",
            "bdstoken": "YOUR_BDSTOKEN",
            "uk": 123456789
        }
    }
}

with open(os.path.join(config_dir, "config.json"), "w") as f:
    json.dump(config_data, f)

# Now you can use the library normally
import terabox.account
print(terabox.account.get_info(remote_name="ci_runner"))
```

---

## Recipe 5: Monitor & Auto-Upload

Watch a local folder for new files and upload them immediately. (Requires `watchdog` library: `pip install watchdog`).

```python
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from terabox import upload

class UploadHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory:
            print(f"New file detected: {event.src_path}")
            # Wait a moment for file write to complete
            time.sleep(1) 
            upload.upload(
                event.src_path,
                "/AutoUploads", 
                remote_name=REMOTE_NAME
            )

observer = Observer()
observer.schedule(UploadHandler(), path="./WatchFolder", recursive=False)
observer.start()

print("Watching ./WatchFolder for new files...")
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    observer.stop()
observer.join()
```

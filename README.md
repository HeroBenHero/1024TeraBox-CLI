# 1024TeraBox-CLI

A comprehensive, multi-threaded Command Line Interface (CLI) and Python library for managing TeraBox files. This tool goes beyond simple uploading, offering a full suite of file management features including downloading, sharing, recursive directory operations, and multi-account management.

## 📖 Full Documentation

Detailed usage guides, CLI references, and recipes are available at:

**[https://HeroBenHero.github.io/1024TeraBox-CLI/](https://HeroBenHero.github.io/1024TeraBox-CLI/)**

For the low-level HTTP endpoint documentation, refer to the **[REST API Reference](https://HeroBenHero.github.io/1024TeraBox-REST-API/)**.

## ✨ Features

- **High-Performance Uploads**: Multi-threaded, chunked uploads with automatic resume support.
- **Recursive Operations**: Upload or download entire directory trees with a single command.
- **Smart File Management**: Move, rename, delete, and manage files programmatically.
- **Sharing**: Create public share links and manage existing shares.
- **Multi-Account Support**: Switch easily between personal, work, and backup accounts.
- **Python Library**: Use the core logic as a module in your own automation scripts.

## 🚀 Installation

You can install the tool via PyPI or from source. Both methods provide the `teraboxcli` command.

### Option 1: Install via PyPI
```bash
pip install 1024terabox
```

### Option 2: Install from Source (Editable)
```bash
git clone https://github.com/HeroBenHero/1024TeraBox-CLI.git
cd 1024TeraBox-CLI
pip install -e .
```

## 🖥️ CLI Usage

Once installed, use the `teraboxcli` command directly from your terminal.

### 1. Configuration

Set up your accounts first. The tool supports multiple "remotes" (accounts).

```bash
# Add a new account (Interactive login)
teraboxcli config new personal

# List configured accounts
teraboxcli config show
```

### 2. File Transfer

**Uploading:**
Upload files or folders. Use `--check-exists` to skip files already on the server.

```bash
# Upload a single file
teraboxcli upload ./video.mp4 personal:/Movies/

# Upload a folder recursively with 8 threads
teraboxcli upload ./MyPhotos personal:/Backups/ --workers 8 --check-exists
```

**Downloading:**
Download files or entire folders.

```bash
# Download a file
teraboxcli download personal:/Documents/report.pdf ./

# Download a folder recursively
teraboxcli download personal:/Photos ./LocalPhotos
```

### 3. File Management

```bash
# List files (add --recursive for deep listing)
teraboxcli list personal:/

# Create a directory
teraboxcli mkdir personal:/NewProject

# Move files
teraboxcli move personal:/source.txt personal:/archive/

# Delete files (Moved to Recycle Bin)
teraboxcli delete personal:/old_file.tmp
```

### 4. Sharing

```bash
# Create a public link (valid for 7 days)
teraboxcli share create personal:/SharedFile.zip --expired 7

# Save a shared link from someone else to your account
teraboxcli save "https://terabox.com/s/1abc..." personal:/SavedFiles/
```

## 🐍 Python Library Usage

If installed via `pip`, you can import `terabox` directly.

### Basic Import

```python
from terabox import auth, list as tb_list, upload, manager
```

### Authentication

```python
# Initialize a session for the 'personal' remote configured in the CLI
session = auth.get_session("personal")
```

### File Operations

```python
# List files in the root directory
files = tb_list.list_files(dir_path="/", remote_name="personal")
for f in files:
    print(f"{f['server_filename']} - {f['size']} bytes")

# Create a new directory
manager.mkdir("/Automated_Backup", remote_name="personal")
```

### Uploading a File

```python
result = upload.terabox_upload(
    local_file="database_dump.sql",
    remote_dir="/Automated_Backup",
    remote_name="personal"
)
print(f"Upload complete! File ID: {result.get('fs_id')}")
```

## 🤝 Contributing

Contributions are welcome! Please check the [documentation](https://HeroBenHero.github.io/1024TeraBox-CLI/) for developer guides and recipes.

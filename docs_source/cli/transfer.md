# Transfer Commands (Upload/Download)

## Uploading

Upload files from your local machine to Terabox.

```bash
teraboxcli upload <local_path> <remote>:<remote_path> [OPTIONS]
```

### Options
- `--check-exists`: Skip files that already exist on the server (by name).
- `--workers N`: Number of parallel threads (default: 4).

**Examples:**

```bash
# Single file
teraboxcli upload ./movie.mkv personal:/Movies/

# Entire directory
teraboxcli upload ./Documents personal:/Backup/Docs --check-exists
```

## Downloading

Download files from Terabox to your local machine.

```bash
teraboxcli download <remote>:<remote_path> <local_path>
```

**Examples:**

```bash
# Download file
teraboxcli download personal:/report.pdf ./

# Download folder (Recursive)
teraboxcli download personal:/Photos ./MyPhotos
```

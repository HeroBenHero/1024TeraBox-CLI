# Sharing & Saving

## Managing Shares

Create public links to share your files.

```bash
# Create a link
teraboxcli share create <remote>:<path>

# List active shares
teraboxcli share list <remote>:

# Delete a share
teraboxcli share delete <remote> <share_id>
```

## Saving Shared Links

Save files from a Terabox share link directly to your account without downloading them locally.

```bash
teraboxcli save <url> <remote>:<destination_path>
```

**Example:**

```bash
teraboxcli save "https://terabox.com/s/1xY..." personal:/Downloads/
```

# File Management Commands

## Listing Files

The `list` command allows you to explore your remote filesystem.

```bash
teraboxcli list <remote>:<path> [OPTIONS]
```

**Examples:**

```bash
# List root directory
teraboxcli list personal:/

# Recursive list (deep)
teraboxcli list personal:/Photos --recursive

# Filter by file extension
teraboxcli list personal:/ --ext .jpg
```

## Creating Directories

```bash
teraboxcli mkdir <remote>:<path>
```

**Example:**

```bash
teraboxcli mkdir personal:/Projects/2026/Q1
```

## Deleting Files

**WARNING**: This action moves files to the Recycle Bin.

```bash
teraboxcli delete <remote>:<path>
```

**Example:**

```bash
teraboxcli delete personal:/Projects/old_draft.docx
```

## Moving and Copying

You can move or copy files within the same account or across different accounts (via download-upload).

```bash
# Move within same account
teraboxcli move personal:/source.txt personal:/dest/

# Copy across accounts (Experimental)
teraboxcli copy personal:/shared.zip work:/shared/
```

# File Operations Module

## `terabox.manager`

### `mkdir(path, remote_name)`

Creates a new directory.

```python
manager.mkdir("/NewDirectory", remote_name="personal")
```

### `delete(paths, remote_name)`

Deletes files or directories. `paths` is a list of strings.

```python
manager.delete(["/file1.txt", "/dir1"], remote_name="personal")
```

### `move(src_paths, dest_path, remote_name)`

Moves files.

```python
manager.move(["/file.txt"], "/Archive", remote_name="personal")
```

### `rename(old_path, new_name, remote_name)`

Renames a single file or directory.

```python
manager.rename("/old_name.txt", "new_name.txt", remote_name="personal")
```

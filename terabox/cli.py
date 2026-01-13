import argparse
import sys
import os

from . import auth, upload, share, save, download, share_manager, fetch, config_manager, list as list_module, manager as file_ops, account, search as search_module, trash as trash_module, size as size_module, filter as tb_filter, config

def fmt_bytes(n: int) -> str:
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024 or unit == "TB":
            return f"{n:.2f} {unit}" if unit != "B" else f"{n} {unit}"
        n /= 1024

def parse_remote_path(path):
    """
    Parses a path like 'remote:/path/to/file' and returns ('remote', '/path/to/file').
    If no remote is specified, defaults to 'default'.
    """
    if path and ":" in path:
        remote, p = path.split(":", 1)
        return remote, p
    return "default", path

def main():
    parser = argparse.ArgumentParser(description="Terabox CLI (Rclone style)")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Login command
    login_parser = subparsers.add_parser("login", help="Login to Terabox")
    login_parser.add_argument("--remote", help="Remote name (default: 'default')")

    # Config command
    config_parser = subparsers.add_parser("config", help="Manage remotes")
    config_subparsers = config_parser.add_subparsers(dest="config_command")
    
    config_subparsers.add_parser("show", help="List all remotes")
    
    new_parser = config_subparsers.add_parser("new", help="Add a new remote")
    new_parser.add_argument("name", help="Remote name")
    
    refresh_parser = config_subparsers.add_parser("refresh", help="Refresh session for a remote")
    refresh_parser.add_argument("name", help="Remote name")
    
    delete_conf_parser = config_subparsers.add_parser("delete", help="Delete a remote")
    delete_conf_parser.add_argument("name", help="Remote name")
    
    rename_conf_parser = config_subparsers.add_parser("rename", help="Rename a remote")
    rename_conf_parser.add_argument("old_name", help="Old remote name")
    rename_conf_parser.add_argument("new_name", help="New remote name")

    config_subparsers.add_parser("file", help="Show path to config file")

    # List command
    ls_parser = subparsers.add_parser("list", help="List files in a remote directory")
    ls_parser.add_argument("path", help="Remote path (e.g. default:/path)")
    ls_parser.add_argument("--include", help="Glob pattern to include")
    ls_parser.add_argument("--exclude", help="Glob pattern to exclude")
    ls_parser.add_argument("--ext", help="Extension to filter by")

    # Search command
    search_parser = subparsers.add_parser("search", help="Search for files")
    search_parser.add_argument("remote", help="Remote name (e.g. default:)")
    search_parser.add_argument("keyword", help="Keyword to search for")

    # About command
    about_parser = subparsers.add_parser("about", help="Show account info and quota")
    about_parser.add_argument("remote", help="Remote name (e.g. default:)")

    # Size command
    size_parser = subparsers.add_parser("size", help="Show total size and file count of a remote path")
    size_parser.add_argument("path", help="Remote path")

    # Trash command
    trash_parser = subparsers.add_parser("trash", help="Manage recycle bin")
    trash_subparsers = trash_parser.add_subparsers(dest="trash_command")
    
    trash_list_parser = trash_subparsers.add_parser("list", help="List items in recycle bin")
    trash_list_parser.add_argument("remote", help="Remote name (e.g. default:)")
    
    trash_empty_parser = trash_subparsers.add_parser("empty", help="Clear recycle bin")
    trash_empty_parser.add_argument("remote", help="Remote name (e.g. default:)")

    # Upload command
    upload_parser = subparsers.add_parser("upload", help="Upload a file to Terabox")
    upload_parser.add_argument("local_path", help="Local file path")
    upload_parser.add_argument("remote_dir", help="Remote directory path (e.g. default:/path)")
    upload_parser.add_argument("--check-exists", action="store_true", help="Check if file exists before uploading")

    # Mkdir command
    mkdir_parser = subparsers.add_parser("mkdir", help="Create a remote directory")
    mkdir_parser.add_argument("path", help="Remote path (e.g. default:/new_dir)")

    # Copy command
    copy_parser = subparsers.add_parser("copy", help="Copy file(s) to a destination")
    copy_parser.add_argument("paths", nargs="+", help="Source remote path(s) followed by destination remote path")

    # Move command
    move_parser = subparsers.add_parser("move", help="Move file(s) to a destination")
    move_parser.add_argument("paths", nargs="+", help="Source remote path(s) followed by destination remote path")

    # Rename command
    rename_parser = subparsers.add_parser("rename", help="Rename a file/folder")
    rename_parser.add_argument("path", help="Remote path")
    rename_parser.add_argument("new_name", help="New name")

    # Delete command
    delete_parser = subparsers.add_parser("delete", help="Delete file(s)/folder(s)")
    delete_parser.add_argument("paths", nargs="+", help="Remote path(s)")
    delete_parser.add_argument("--include", help="Glob pattern to include")
    delete_parser.add_argument("--exclude", help="Glob pattern to exclude")
    delete_parser.add_argument("--ext", help="Extension to filter by")

    # Share command
    share_parser = subparsers.add_parser("share", help="Share a file/folder or manage shares")
    share_subparsers = share_parser.add_subparsers(dest="share_command")
    
    # share create
    create_parser = share_subparsers.add_parser("create", help="Create a new share")
    create_parser.add_argument("path", help="Remote path (e.g. default:/path/to/file)")
    create_parser.add_argument("--expired", choices=["0", "1", "7", "30"], default="0", help="Expiry period in days (0 for permanent, 1, 7, 30)")
    
    # share list
    list_parser = share_subparsers.add_parser("list", help="List active shared links")
    list_parser.add_argument("remote", help="Remote name (e.g. default:)")
    
    # share delete
    delete_parser_share = share_subparsers.add_parser("delete", help="Delete shared links")
    delete_parser_share.add_argument("remote", help="Remote name (e.g. default:)")
    delete_parser_share.add_argument("ids", nargs="+", help="Share IDs to delete")

    # Save command
    save_parser = subparsers.add_parser("save", help="Save a shared file to your Terabox")
    save_parser.add_argument("url", help="Terabox share URL")
    save_parser.add_argument("dest", help="Destination path (e.g. default:/path)")

    # Download command
    download_parser = subparsers.add_parser("download", help="Download a file/folder from Terabox")
    download_parser.add_argument("remote", help="Remote path (e.g. default:/path)")
    download_parser.add_argument("local", help="Local destination path")

    # Run command
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return

    if args.command == "login":
        fetch.login(remote_name=args.remote)

    elif args.command == "config":
        if args.config_command == "show":
            config_manager.show_remotes()
        elif args.config_command == "new":
            config_manager.create_remote(args.name)
        elif args.config_command == "refresh":
            config_manager.refresh_remote(args.name)
        elif args.config_command == "delete":
            config_manager.delete_remote(args.name)
        elif args.config_command == "rename":
            config_manager.rename_remote(args.old_name, args.new_name)
        elif args.config_command == "file":
            print(os.path.abspath(config.CONFIG_FILE))
        else:
            config_parser.print_help()

    elif args.command == "list":
        remote, path = parse_remote_path(args.path)
        list_module.list_files(path, remote_name=remote, include=args.include, exclude=args.exclude, ext=args.ext)

    elif args.command == "about":
        remote, _ = parse_remote_path(args.remote)
        info = account.get_info(remote_name=remote)
        quota = account.get_quota(remote_name=remote)
        
        print(f"--- Account Info (Remote: {remote}) ---")
        if info.get("errno") == 0:
            rec = info["records"][0]
            print(f"Username: {rec.get('uname')}")
            print(f"Nick:     {rec.get('nick_name') or 'N/A'}")
            print(f"UK:       {rec.get('uk')}")
            print(f"Email:    {rec.get('email')}")
            print(f"VIP Type: {rec.get('vip_type')}")
        else:
            print(f"Error fetching info: {info}")
            
        print(f"\n--- Quota ---")
        if quota.get("errno") == 0:
            used = quota.get("used", 0)
            total = quota.get("total", 0)
            free = quota.get("free", 0)
            print(f"Used:  {fmt_bytes(used)}")
            print(f"Free:  {fmt_bytes(free)}")
            print(f"Total: {fmt_bytes(total)}")
            if total > 0:
                print(f"Usage: {(used/total)*100:.2f}%")
        else:
            print(f"Error fetching quota: {quota}")

    elif args.command == "size":
        remote, path = parse_remote_path(args.path)
        print(f"Calculating size for '{path}' (Remote: {remote})...")
        t_size, t_files, t_dirs = size_module.get_size_recursive(path, remote_name=remote)
        print(f"Total size:  {fmt_bytes(t_size)}")
        print(f"Total files: {t_files}")
        print(f"Total dirs:  {t_dirs}")

    elif args.command == "search":
        remote, _ = parse_remote_path(args.remote)
        res = search_module.search(args.keyword, remote_name=remote)
        if res.get("errno") == 0:
            items = res.get("list", [])
            print(f"--- Search Results for '{args.keyword}' (Remote: {remote}) ---")
            for item in items:
                type_str = "[DIR ]" if str(item.get("isdir")) == "1" else "[FILE]"
                print(f" {type_str} {item.get('path')}")
            print(f"Total items: {len(items)}")
        else:
            print(f"Search failed: {res}")

    elif args.command == "trash":
        if args.trash_command == "list":
            remote, _ = parse_remote_path(args.remote)
            res = trash_module.list_trash(remote_name=remote)
            if res.get("errno") == 0:
                items = res.get("list", [])
                print(f"--- Recycle Bin (Remote: {remote}) ---")
                for item in items:
                    type_str = "[DIR ]" if str(item.get("isdir")) == "1" else "[FILE]"
                    print(f" {type_str} {item.get('server_filename')} (Original Path: {item.get('path')})")
                print(f"Total items: {len(items)}")
            else:
                print(f"Failed to list trash: {res}")
        elif args.trash_command == "empty":
            remote, _ = parse_remote_path(args.remote)
            res = trash_module.clear_trash(remote_name=remote)
            if res.get("errno") == 0:
                print(f"Success: Recycle bin clear task started (Task ID: {res.get('taskid')})")
            else:
                print(f"Failed to empty trash: {res}")
        else:
            trash_parser.print_help()

    elif args.command == "mkdir":
        remote, path = parse_remote_path(args.path)
        file_ops.mkdir(path, remote_name=remote)

    elif args.command == "copy":
        if len(args.paths) < 2:
            print("Error: copy requires at least one source and one destination.")
        else:
            sources = args.paths[:-1]
            dest = args.paths[-1]
            dest_remote, dest_path = parse_remote_path(dest)
            if not dest_path.startswith("/"):
                dest_path = "/" + dest_path
            
            src_paths = []
            for s in sources:
                r, p = parse_remote_path(s)
                if r != dest_remote:
                    print(f"Performing cross-remote copy: {s} -> {dest}")
                    # Share for 1 day
                    link = share.share(p, remote_name=r, expired="1")
                    if link:
                        save.save(link, remote_path=dest_path, remote_name=dest_remote)
                    else:
                        print(f"Error: Failed to share {s}")
                else:
                    src_paths.append(p)
            
            if src_paths:
                file_ops.copy(src_paths, dest_path, remote_name=dest_remote)

    elif args.command == "move":
        if len(args.paths) < 2:
            print("Error: move requires at least one source and one destination.")
        else:
            sources = args.paths[:-1]
            dest = args.paths[-1]
            dest_remote, dest_path = parse_remote_path(dest)
            if not dest_path.startswith("/"):
                dest_path = "/" + dest_path
            
            src_paths = []
            for s in sources:
                r, p = parse_remote_path(s)
                if r != dest_remote:
                    print(f"Performing cross-remote move: {s} -> {dest}")
                    # Share for 1 day
                    link = share.share(p, remote_name=r, expired="1")
                    if link:
                        if save.save(link, remote_path=dest_path, remote_name=dest_remote):
                            print(f"Transfer successful, deleting source: {s}")
                            file_ops.delete([p], remote_name=r)
                    else:
                        print(f"Error: Failed to share {s}")
                else:
                    src_paths.append(p)
            
            if src_paths:
                file_ops.move(src_paths, dest_path, remote_name=dest_remote)

    elif args.command == "rename":
        remote, path = parse_remote_path(args.path)
        file_ops.rename(path, args.new_name, remote_name=remote)

    elif args.command == "delete":
        if args.include or args.exclude or args.ext:
            # Filtering delete
            for p_arg in args.paths:
                remote, dir_path = parse_remote_path(p_arg)
                items = list_module.list_files(dir_path, remote_name=remote)
                if items:
                    filtered = tb_filter.filter_items(items, include=args.include, exclude=args.exclude, ext=args.ext)
                    if filtered:
                        paths_to_del = [item['path'] for item in filtered]
                        file_ops.delete(paths_to_del, remote_name=remote)
                    else:
                        print("No items matched filters for deletion.")
        else:
            # Standard delete
            by_remote = {}
            for p_arg in args.paths:
                r, p = parse_remote_path(p_arg)
                if r not in by_remote:
                    by_remote[r] = []
                by_remote[r].append(p)
            
            for r, ps in by_remote.items():
                file_ops.delete(ps, remote_name=r)

    elif args.command == "share":
        if args.share_command == "create":
            remote, path = parse_remote_path(args.path)
            share.share(path, remote, expired=args.expired)
        elif args.share_command == "list":
            remote, _ = parse_remote_path(args.remote)
            share_manager.list_shares(remote)
        elif args.share_command == "delete":
            remote, _ = parse_remote_path(args.remote)
            share_manager.delete_shares(args.ids, remote)
        else:
            share_parser.print_help()

    elif args.command == "save":
        remote, path = parse_remote_path(args.dest)
        save.save(args.url, remote_path=path, remote_name=remote)

    elif args.command == "download":
        remote, path = parse_remote_path(args.remote)
        download.download(path, args.local, remote_name=remote)

    elif args.command == "upload":
        remote, path = parse_remote_path(args.remote_dir)
        upload.upload(args.local_path, path, check_exists=args.check_exists, remote_name=remote)

if __name__ == "__main__":
    main()

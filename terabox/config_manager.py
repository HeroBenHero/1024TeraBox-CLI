from . import config, fetch

def show_remotes():
    remotes = config.list_remotes()
    if not remotes:
        print("No remotes configured.")
    else:
        print("\n--- Configured Remotes ---")
        for r in remotes:
            data = config.get_remote(r)
            user = data.get("username")
            if not user or user == "Unknown":
                # Try to fetch it live
                user = fetch.get_user_info(r)
                if user and user != "Unknown":
                    data["username"] = user
                    config.save_remote(r, data)
            
            print(f" Name: {r:15} | User: {user}")
        print(f"Total: {len(remotes)}")

def create_remote(name):
    username = input(f"Enter username for '{name}': ")
    password = input(f"Enter password for '{name}': ")
    
    print(f"Creating remote '{name}'...")
    # This will log in and save the session, but we also want to save credentials for refresh
    fetch.login(name, username=username, password=password)
    
    # Update config with credentials for future refreshes
    data = config.get_remote(name)
    if data:
        data["username"] = username
        data["password"] = password
        config.save_remote(name, data)
        print(f"Done. Remote '{name}' is ready.")

def refresh_remote(name):
    data = config.get_remote(name)
    if not data:
        print(f"Error: Remote '{name}' not found.")
        return
        
    username = data.get("username")
    password = data.get("password")
    
    if not username or not password:
        print(f"Error: No credentials stored for '{name}'. Please use 'config edit' or re-create.")
        return
        
    print(f"Refreshing session for '{name}' using stored credentials...")
    fetch.login(name, username=username, password=password)
    
    # Ensure username/password are preserved in the new data
    new_data = config.get_remote(name)
    new_data["username"] = username
    new_data["password"] = password
    config.save_remote(name, new_data)
    print(f"Remote '{name}' refreshed.")

def delete_remote(name):
    if config.delete_remote(name):
        print(f"Remote '{name}' deleted.")
    else:
        print(f"Error: Remote '{name}' not found.")

def rename_remote(old_name, new_name):
    data = config.get_remote(old_name)
    if not data:
        print(f"Error: Remote '{old_name}' not found.")
        return
        
    config.save_remote(new_name, data)
    config.delete_remote(old_name)
    print(f"Remote '{old_name}' renamed to '{new_name}'.")

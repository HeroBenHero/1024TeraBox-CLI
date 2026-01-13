import fnmatch
import os

def filter_items(items, include=None, exclude=None, ext=None):
    """
    Filters a list of Terabox items (dictionaries).
    
    :param items: List of dictionaries from api/list or api/search
    :param include: Glob pattern to include (e.g. "*.mp4")
    :param exclude: Glob pattern to exclude (e.g. "*.txt")
    :param ext: Extension to include (e.g. ".jpg")
    :return: Filtered list of items
    """
    filtered = []
    for item in items:
        name = item.get("server_filename", "")
        path = item.get("path", "")
        
        # Extension filter
        if ext:
            if not name.lower().endswith(ext.lower()):
                continue
        
        # Include pattern (matches on filename)
        if include:
            if not fnmatch.fnmatch(name, include):
                continue
                
        # Exclude pattern (matches on filename)
        if exclude:
            if fnmatch.fnmatch(name, exclude):
                continue
                
        filtered.append(item)
    return filtered

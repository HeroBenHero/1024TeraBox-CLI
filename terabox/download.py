import json
import os
import requests
import time
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from . import auth

# List of User-Agents for rotation
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:139.0) Gecko/20100101 Firefox/139.0",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 10; SM-G973F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/100.0.4896.127 Mobile Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
]

MAX_WORKERS = 16
CHUNK_SIZE = 4 * 1024 * 1024  # 4MB

def fmt_size(n):
    for unit in ["B", "KB", "MB", "GB"]:
        if n < 1024:
            return f"{n:.2f} {unit}"
        n /= 1024
    return f"{n:.2f} TB"

def download_chunk(url, start, end, part_id, headers, output_file):
    """Download a specific range of bytes with a random User-Agent."""
    headers = headers.copy()
    headers['Range'] = f"bytes={start}-{end}"
    headers['User-Agent'] = random.choice(USER_AGENTS)  # Rotate UA per chunk
    
    for attempt in range(3):
        try:
            with requests.get(url, headers=headers, stream=True, timeout=30) as r:
                r.raise_for_status()
                with open(output_file, "r+b") as f:
                    f.seek(start)
                    f.write(r.content)
            return len(r.content)
        except Exception as e:
            time.sleep(1)
    raise Exception(f"Failed to download part {part_id}")

def download(remote_path, local_path, remote_name=None):
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    
    api_url = "https://dm.1024terabox.com/rest/2.0/pcs/file"
    params = {
        "method": "download",
        "app_id": "250528",
        "path": remote_path
    }
    
    print(f"Initializing download for: {remote_path}")
    
    # 1. Get Link & Size (using session's default UA first)
    try:
        with session.get(api_url, params=params, stream=True) as r:
            final_url = r.url
            total_size = int(r.headers.get('content-length', 0))
    except Exception as e:
        print(f"Failed to initialize download: {e}")
        return

    if total_size == 0:
        print("Error: File is empty or size unknown.")
        return

    print(f"Total Size: {fmt_size(total_size)}")
    print(f"Using parallel download ({MAX_WORKERS} threads) with UA rotation...")

    # 2. Prepare file
    with open(local_path, "wb") as f:
        f.truncate(total_size)

    # 3. Calculate Chunks
    chunks = []
    for i in range(0, total_size, CHUNK_SIZE):
        start = i
        end = min(i + CHUNK_SIZE - 1, total_size - 1)
        chunks.append((start, end))

    # 4. Download in Parallel
    start_time = time.time()
    downloaded_bytes = 0
    base_headers = session.headers.copy()

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = []
        for i, (start, end) in enumerate(chunks):
            futures.append(
                executor.submit(download_chunk, final_url, start, end, i, base_headers, local_path)
            )
        
        last_time = start_time
        last_bytes = 0
        
        for future in as_completed(futures):
            try:
                bytes_written = future.result()
                downloaded_bytes += bytes_written
                
                curr_time = time.time()
                if curr_time - last_time >= 0.5:
                    elapsed = curr_time - start_time
                    speed = downloaded_bytes / elapsed
                    
                    print(f"\rProgress: {fmt_size(downloaded_bytes)} / {fmt_size(total_size)} "
                          f"({(downloaded_bytes/total_size)*100:.1f}%) "
                          f"- Avg Speed: {fmt_size(speed)}/s   ", end="")
                    
                    last_time = curr_time
                    last_bytes = downloaded_bytes
            except Exception as e:
                print(f"\nChunk failed: {e}")

    total_time = time.time() - start_time
    avg_speed = total_size / total_time if total_time > 0 else 0
    
    print(f"\n\nDownload Complete: {local_path}")
    print(f"Total Time: {total_time:.2f}s")
    print(f"Average Speed: {fmt_size(avg_speed)}/s")
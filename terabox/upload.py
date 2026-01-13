import os
import json
import hashlib
import base64
import time
import mmap
import socket
import re
import sys
from typing import List, Tuple, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from . import auth, manager
from . import list as tb_list  # Import list module

# ============================ 
# CONSTANTS / CONFIG
# ============================
XPAN_BASE = "https://dm.1024terabox.com/rest/2.0/xpan/file"
# This will be chosen from PCS_HOST_CANDIDATES at runtime unless you force it.
# Based on traffic log, "szb-cdata.1024terabox.com" seems to be a common upload host.
PCS_HOST_CANDIDATES = [
    "szb-cdata.1024terabox.com",
    # "dm-c-all.terabox.com" # Removed as it causes 403 Forbidden
]
APP_ID = "250528"
CHUNK_SIZE = 4 * 1024 * 1024  # 4 MB — keep this
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"
)
MAX_RETRIES = 5
RETRY_BASE_SLEEP = 1.5
MAX_WORKERS = 8  # tune: 4–8 typical; raise if you have strong uplink

# Timeouts: (connect, read)
CONNECT_TIMEOUT = 10
READ_TIMEOUT = 180
TIMEOUT = (CONNECT_TIMEOUT, READ_TIMEOUT)

# Global session
SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": USER_AGENT,
    "Origin": "https://dm.1024terabox.com",
    "Referer": "https://dm.1024terabox.com/",
    "Connection": "keep-alive",
})

# Mount adapter with a larger pool to sustain concurrency
adapter = HTTPAdapter(
    pool_connections=MAX_WORKERS * 2,
    pool_maxsize=MAX_WORKERS * 2,
    max_retries=Retry(
        total=0,  # we implement our own per-chunk retry
        backoff_factor=0,
        status_forcelist=[],
        allowed_methods=None,
    ),
)
SESSION.mount("http://", adapter)
SESSION.mount("https://", adapter)

# ========================= 
# UTILS (logs + progress bar)
# =========================
_print_lock = threading.Lock()
_prog_lock = threading.Lock()

def log(msg: str):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    with _print_lock:
        print(f"[{ts}] {msg}")

def fmt_bytes(n: int) -> str:
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024 or unit == "TB":
            return f"{n:.2f} {unit}" if unit != "B" else f"{n} {unit}"
        n /= 1024

class Progress:
    def __init__(self, total_parts: int, width: int = 40, prefix: str = "Progress "):
        self.total = total_parts
        self.completed = 0
        self.width = width
        self.prefix = prefix
    def tick(self, n: int = 1):
        with _prog_lock:
            self.completed += n
            ratio = 0 if self.total == 0 else self.completed / self.total
            filled = int(self.width * ratio)
            bar = "█" * filled + "░" * (self.width - filled)
            with _print_lock:
                sys.stdout.write(f"\r{self.prefix}[{bar}] {self.completed}/{self.total} chunks ({ratio*100:5.1f}%)")
                sys.stdout.flush()
                if self.completed == self.total:
                    sys.stdout.write("\n")
                    sys.stdout.flush()

# ========================= 
# HOST SELECTION
# =========================

def _tcp_connect_time(host: str, port: int = 443, timeout: float = 2.5) -> Optional[float]:
    """Return connect time in seconds or None if failed."""
    t0 = time.time()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return time.time() - t0
    except Exception:
        return None

def choose_best_pcs_base(candidates: List[str]) -> str:
    # Try TCP connect timing to pick the nearest host
    timings = []
    for host in candidates:
        dt = _tcp_connect_time(host)
        if dt is not None:
            timings.append((dt, host))
    if not timings:
        # fallback to first candidate
        return f"https://{candidates[0]}/rest/2.0/pcs/superfile2"
    timings.sort()
    best_host = timings[0][1]
    return f"https://{best_host}/rest/2.0/pcs/superfile2"


# ========================= 
# CORE LOGIC
# =========================

def file_chunk_md5s_mm(mm: mmap.mmap, chunk_size: int) -> Tuple[List[str], int]:
    total = len(mm)
    md5s: List[str] = []
    log(f"Hashing file in {fmt_bytes(chunk_size)} chunks…")
    idx = 0
    for off in range(0, total, chunk_size):
        end = min(off + chunk_size, total)
        h = hashlib.md5(mm[off:end]).hexdigest()
        md5s.append(h)
        if idx % 64 == 0:
            log(f"  computed MD5 for chunk {idx} (offset {fmt_bytes(off)})")
        idx += 1
    log(f"Done hashing. Total size: {fmt_bytes(total)}, chunks: {len(md5s)}")
    return md5s, total


def precreate(
    remote_path: str,
    total_size: int,
    chunk_md5s: List[str],
    js_token: str,
    bdstoken: str # Added bdstoken here as it is required in subsequent steps
) -> dict:
    log("Pre-creating upload session (xpan precreate)…")
    # USE XPAN ENDPOINT
    url = "https://dm.1024terabox.com/rest/2.0/xpan/file"
    
    params = {
        "method": "precreate",
        "bdstoken": bdstoken,
    }
    
    data = {
        "path": remote_path,
        "size": str(total_size),
        "autoinit": "1",
        "block_list": json.dumps(chunk_md5s, separators=( ",", ":")),
        "rtype": "1",
        "jsToken": js_token
    }

    r = SESSION.post(url, params=params, data=data, timeout=TIMEOUT)
    r.raise_for_status()
    resp = r.json()
    if resp.get("errno") != 0:
        raise RuntimeError(f"precreate failed: {resp}")
    log(f"Precreate OK. uploadid: {resp.get('uploadid')}, server expects parts: {resp.get('block_list')}")
    return resp


def upload_part_bytes(
    partseq: int,
    uploadid: str,
    remote_path: str,
    pcs_base: str,
    chunk: bytes,
    js_token: str,
) -> dict:
    # logid from traffic log, derived from precreate dp-logid but fixed for upload
    # Using a fixed logid as seen in the traffic log.
    # The actual value might be dynamic but for now, we use the observed fixed one if it works.
    fixed_logid = base64.b64encode(f"{int(time.time()*1000)}.1234567890123".encode()).decode() # Dynamically generate a similar logid

    params = {
        "method": "upload",
        "app_id": APP_ID,
        "uploadid": uploadid,
        "path": remote_path,
        "partseq": str(partseq),
        "channel": "dubox",
        "clienttype": "0",
        "web": "1",
        "logid": fixed_logid, # From traffic log
        "uploadsign": "0", # From traffic log
    }
    attempt = 0
    while True:
        attempt += 1
        t0 = time.time()
        try:
            files = {"file": ("blob", chunk, "application/octet-stream")}
            r = SESSION.post(pcs_base, params=params, files=files, timeout=TIMEOUT)
            if r.status_code in (502, 503, 504):
                raise requests.RequestException(f"Server {r.status_code}")
            r.raise_for_status()
            took = time.time() - t0
            mb = len(chunk) / (1024 * 1024)
            speed = mb / took if took > 0 else 0
            log(f"  part {partseq} uploaded in {took:.2f}s @ {speed:.2f} MB/s")
            return r.json()
        except Exception as e:
            if attempt >= MAX_RETRIES:
                log(f"  part {partseq} FAILED after {attempt} attempts: {e}")
                raise
            sleep_s = RETRY_BASE_SLEEP * attempt
            log(f"  part {partseq} error ({type(e).__name__}: {e}). Retrying in {sleep_s:.1f}s…")
            time.sleep(sleep_s)


def create(
    remote_path: str,
    total_size: int,
    uploadid: str,
    md5_list_in_order: List[str],
    js_token: str,
    bdstoken: str,
) -> dict:
    log("Finalizing upload (xpan create)…")
    # USE XPAN ENDPOINT
    url = "https://dm.1024terabox.com/rest/2.0/xpan/file"

    params = {
        "method": "create",
        "bdstoken": bdstoken,
    }

    data = {
        "path": remote_path,
        "size": str(total_size),
        "uploadid": uploadid,
        "block_list": json.dumps(md5_list_in_order, separators=( ",", ":")),
        "isdir": "0",
        "rtype": "1",
        "jsToken": js_token
    }

    r = SESSION.post(url, params=params, data=data, timeout=TIMEOUT)
    r.raise_for_status()
    resp = r.json()
    if resp.get("errno") != 0:
        raise RuntimeError(f"create failed: {resp}")
    log("Create OK. File available in your TeraBox.")
    return resp


def terabox_upload(local_file: str, remote_dir: str = "/", force_pcs: Optional[str] = None, check_exists: bool = False, remote_name=None) -> dict:
    if not remote_dir.startswith("/"):
        remote_dir = "/" + remote_dir
    filename = os.path.basename(local_file)
    remote_path = (remote_dir.rstrip("/") + "/" + filename)

    log("Preparing to upload:")
    log(f"  local:  {local_file}")
    log(f"  remote: {remote_path} (Remote: {remote_name})")
    log(f"  chunk:  {fmt_bytes(CHUNK_SIZE)}")

    # Handle empty files gracefully
    file_size = os.path.getsize(local_file)
    if file_size == 0:
        log(f"Skipping empty file: {local_file}")
        return {"success": True, "size": 0, "path": remote_path, "skipped": True}

    # CHECK IF FILE EXISTS ON SERVER
    if check_exists:
        log(f"Checking if file exists in '{remote_dir}'...")
        try:
            existing_files = tb_list.list_files(remote_dir, remote_name=remote_name)
            if existing_files:
                for f in existing_files:
                    # Check for same name AND same size
                    if f['server_filename'] == filename and int(f['size']) == file_size:
                        log(f"File '{filename}' ({fmt_bytes(file_size)}) already exists on server. Skipping.")
                        return {"skipped": True, "fs_id": f['fs_id'], "path": remote_path, "exists": True}
        except Exception as e:
            log(f"Warning: Could not list files to check existence: {e}. Proceeding with upload.")

    # Get session and tokens
    local_session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    SESSION.cookies.update(local_session.cookies) # Update global session with auth cookies

    # Choose best PCS base (or force)
    if force_pcs:
        pcs_base = force_pcs.rstrip("/")
    else:
        pcs_base = choose_best_pcs_base(PCS_HOST_CANDIDATES)
    if not pcs_base.endswith("/rest/2.0/pcs/superfile2"):
        pcs_base = pcs_base.rstrip("/") + "/rest/2.0/pcs/superfile2"
    log(f"Using PCS endpoint: {pcs_base}")

    # Memory-map the file once
    with open(local_file, "rb") as f:
        mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        try:
            # 1) hash chunks (from mm)
            chunk_md5s, total_size = file_chunk_md5s_mm(mm, CHUNK_SIZE)
            total_parts = len(chunk_md5s)

            # 2) precreate
            pre = precreate(remote_path, total_size, chunk_md5s, js_token, bdstoken)
            uploadid = pre["uploadid"]
            # The server might already have some blocks.
            # `block_list` in precreate response means already existing blocks *on the server*.
            # The indices in `server_parts` are the blocks the server *needs* to receive.
            # If `server_parts` is empty, it means rapid upload was successful.
            server_parts_from_response = pre.get("block_list") 

            if server_parts_from_response is not None:
                # server_parts_from_response is a list of MD5s that already exist on the server
                # We need to find the indices of these MD5s in our chunk_md5s
                blocks_to_upload_indices = []
                for i, md5 in enumerate(chunk_md5s):
                    if md5 not in server_parts_from_response:
                        blocks_to_upload_indices.append(i)
                log(f"Server requested {len(blocks_to_upload_indices)}/{total_parts} parts.")
            else: # If pre.get("block_list") is None, it means no blocks need to be skipped
                blocks_to_upload_indices = list(range(total_parts))
                log(f"Server requested all {total_parts} parts.")


            # 3) parallel upload
            log("Uploading parts (parallel)…")
            returned_md5s = [None] * total_parts # This will store the md5 of *uploaded* parts, or precomputed if skipped
            
            prog = Progress(len(blocks_to_upload_indices)) # Progress for parts actually uploaded

            if not blocks_to_upload_indices:
                log("All parts already exist on server. Skipping upload.")
            else:
                def _task(i: int):
                    off = i * CHUNK_SIZE
                    end = min(off + CHUNK_SIZE, total_size)
                    chunk = mm[off:end]
                    # Pass js_token to upload_part_bytes
                    info = upload_part_bytes(i, uploadid, remote_path, pcs_base, chunk, js_token)
                    md5 = info.get("md5")
                    returned_md5s[i] = md5
                    prog.tick(1)
                    return i, md5

                with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
                    futures = [ex.submit(_task, i) for i in blocks_to_upload_indices]
                    # Ensure exceptions surface promptly
                    for fut in as_completed(futures):
                        # Re-raise any exceptions from the threads
                        fut.result()

            # Fill any skipped parts with their precomputed MD5s
            # (These are parts that were already on the server as per precreate response)
            final_md5_list_for_create = []
            for i, precomputed_md5 in enumerate(chunk_md5s):
                if returned_md5s[i] is None:
                    # This means the part was skipped, use its precomputed MD5
                    final_md5_list_for_create.append(precomputed_md5)
                else:
                    # This means the part was uploaded, use the MD5 returned by the server
                    final_md5_list_for_create.append(returned_md5s[i])
            
            # 4) finalize
            created = create(remote_path, total_size, uploadid, final_md5_list_for_create, js_token, bdstoken)
            log(f"Upload complete. fs_id: {created.get('fs_id', 'N/A')}, size: {fmt_bytes(total_size)}")
            return created
        finally:
            mm.close()



# ... remaining upload_folder and upload functions ...

def upload_folder(local_dir, remote_parent="/", check_exists: bool = False, remote_name=None):
    if not os.path.isdir(local_dir):
        print(f"Error: {local_dir} is not a directory.")
        return False

    local_dir = os.path.abspath(local_dir)
    folder_name = os.path.basename(local_dir)
    remote_dir = os.path.join(remote_parent, folder_name).replace("\\", "/")
    
    # Check if remote folder exists to avoid creating duplicate with timestamp
    exists = False
    try:
        # Check parent folder for the folder_name
        files = tb_list.list_files(remote_parent, remote_name=remote_name)
        if files:
            for f in files:
                if f['server_filename'] == folder_name and f.get('isdir') == 1:
                    exists = True
                    break
    except Exception:
        pass

    if exists:
         print(f"Folder '{remote_dir}' already exists. Using existing folder.")
    else:
         print(f"Uploading folder '{local_dir}' to '{remote_dir}'...")
         manager.mkdir(remote_dir, remote_name=remote_name)
    
    for item in os.listdir(local_dir):
        item_path = os.path.join(local_dir, item)
        if os.path.isfile(item_path):
            terabox_upload(item_path, remote_dir, check_exists=check_exists, remote_name=remote_name)
        elif os.path.isdir(item_path):
            upload_folder(item_path, remote_dir, check_exists=check_exists, remote_name=remote_name)
    return True

def upload(path, remote_dir="/", check_exists: bool = False, remote_name=None):
    if os.path.isfile(path):
        return terabox_upload(path, remote_dir, check_exists=check_exists, remote_name=remote_name)
    elif os.path.isdir(path):
        return upload_folder(path, remote_dir, check_exists=check_exists, remote_name=remote_name)
    else:
        print(f"Error: {path} not found.")
        return False
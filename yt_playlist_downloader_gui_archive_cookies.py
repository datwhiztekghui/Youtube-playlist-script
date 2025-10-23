#!/usr/bin/env python3
"""
yt_playlist_downloader_gui_archive_cookies.py

Robust GUI playlist downloader with:
 - download-archive (skip by video ID)
 - safe temp downloads (%(id)s) -> move to pretty final name
 - muxed 720p format (best[height<=720]) to avoid SABR/403 issues seen with separate streams
 - optional cookies.txt support for age-restricted / account-only videos
 - multithreaded workers and progress hooks
 - GUI logging that captures yt-dlp messages

Usage:
 - Ensure Python and yt-dlp are installed:
     python -m pip install -U yt-dlp
 - Optionally install ffmpeg for full merging support.
 - Run: python yt_playlist_downloader_gui_archive_cookies.py
"""

from __future__ import annotations
import os
import sys
import uuid
import shutil
import traceback
import threading
import concurrent.futures
import time
from typing import Dict, Any, Optional, List

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

# Attempt import
try:
    from yt_dlp import YoutubeDL
    import importlib.metadata as _importlib_metadata
    try:
        _YTDLP_VER = _importlib_metadata.version("yt-dlp")
    except Exception:
        _YTDLP_VER = "unknown"
except Exception:
    YoutubeDL = None
    _YTDLP_VER = None

# ---------- Config defaults ----------
PREFERRED_FORMAT = "best[height<=720]"   # reliable muxed 720p
WORKERS_DEFAULT = 3
TIMEOUT_DEFAULT = 300
MAX_WORKERS_CAP = 12
# -------------------------------------

def safe_makedirs(path: str):
    try:
        os.makedirs(path, exist_ok=True)
    except Exception:
        pass

def ffmpeg_available() -> bool:
    from shutil import which
    return which("ffmpeg") is not None

# ---------- GUI app ----------
class DownloaderApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("YouTube Playlist Downloader — archive + cookies")
        self.root.geometry("920x640")
        main = ttk.Frame(root, padding=8)
        main.pack(fill=tk.BOTH, expand=True)

        # URL
        row = ttk.Frame(main)
        row.pack(fill=tk.X, pady=4)
        ttk.Label(row, text="YouTube playlist/video URL:").pack(side=tk.LEFT)
        self.url_var = tk.StringVar()
        self.url_entry = ttk.Entry(row, textvariable=self.url_var)
        self.url_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)

        # Output folder
        row = ttk.Frame(main)
        row.pack(fill=tk.X, pady=4)
        ttk.Label(row, text="Output folder:").pack(side=tk.LEFT)
        self.output_var = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Downloads", "YouTube"))
        self.output_entry = ttk.Entry(row, textvariable=self.output_var)
        self.output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        ttk.Button(row, text="Browse...", command=self.choose_output).pack(side=tk.LEFT)

        # Archive file
        row = ttk.Frame(main)
        row.pack(fill=tk.X, pady=4)
        ttk.Label(row, text="Archive filename (kept inside output folder unless absolute):").pack(side=tk.LEFT)
        self.archive_var = tk.StringVar(value="downloaded_videos.txt")
        self.archive_entry = ttk.Entry(row, textvariable=self.archive_var, width=36)
        self.archive_entry.pack(side=tk.LEFT, padx=8)

        # Cookies file
        row = ttk.Frame(main)
        row.pack(fill=tk.X, pady=4)
        ttk.Label(row, text="Cookies file (optional):").pack(side=tk.LEFT)
        self.cookies_var = tk.StringVar(value="")
        self.cookies_entry = ttk.Entry(row, textvariable=self.cookies_var, width=36)
        self.cookies_entry.pack(side=tk.LEFT, padx=8)
        ttk.Button(row, text="Choose...", command=self.choose_cookies).pack(side=tk.LEFT, padx=6)

        # Options
        row = ttk.Frame(main)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Workers:").pack(side=tk.LEFT)
        self.workers_var = tk.IntVar(value=WORKERS_DEFAULT)
        self.workers_spin = ttk.Spinbox(row, from_=1, to=MAX_WORKERS_CAP, textvariable=self.workers_var, width=4)
        self.workers_spin.pack(side=tk.LEFT, padx=(6,12))

        ttk.Label(row, text="Per-video timeout (s):").pack(side=tk.LEFT)
        self.timeout_var = tk.IntVar(value=TIMEOUT_DEFAULT)
        self.timeout_spin = ttk.Spinbox(row, from_=30, to=1800, increment=30, textvariable=self.timeout_var, width=6)
        self.timeout_spin.pack(side=tk.LEFT, padx=(6,12))

        self.dry_run_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(row, text="Dry-run (don't write files)", variable=self.dry_run_var).pack(side=tk.LEFT, padx=(6,12))

        self.start_btn = ttk.Button(row, text="Start", command=self.start_downloads)
        self.start_btn.pack(side=tk.LEFT)
        ttk.Button(row, text="Clear Log", command=self.clear_log).pack(side=tk.RIGHT)

        # Status & log
        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(main, textvariable=self.status_var).pack(fill=tk.X, pady=(4,0))

        self.log = scrolledtext.ScrolledText(main, height=28, wrap=tk.WORD)
        self.log.pack(fill=tk.BOTH, expand=True, pady=(6,0))

        # Quick checks
        self.log_write("Initialized.\n")
        self.log_write(f"Python: {sys.version.replace(os.linesep,' ')}\n")
        self.log_write(f"Executable: {sys.executable}\n")
        if YoutubeDL is None:
            self.log_write("ERROR: yt-dlp not importable. Install with: python -m pip install -U yt-dlp\n")
            messagebox.showerror("Missing dependency", "yt-dlp not installed. Run:\n\npython -m pip install -U yt-dlp")
        else:
            self.log_write(f"yt-dlp available (pkg version: {_YTDLP_VER})\n")
        if not ffmpeg_available():
            self.log_write("WARNING: ffmpeg not found in PATH. Some formats may require ffmpeg.\n")
        self.log_write(f"Default format: {PREFERRED_FORMAT}\n\n")

    def choose_output(self):
        d = filedialog.askdirectory(initialdir=self.output_var.get() or os.path.expanduser("~"))
        if d:
            self.output_var.set(d)

    def choose_cookies(self):
        f = filedialog.askopenfilename(title="Select cookies.txt (optional)", filetypes=[("All files","*.*")])
        if f:
            self.cookies_var.set(f)

    def log_write(self, text: str):
        def append():
            try:
                self.log.insert(tk.END, text)
                self.log.see(tk.END)
            except Exception:
                pass
        self.root.after(0, append)

    def clear_log(self):
        self.log.delete("1.0", tk.END)

    def set_status(self, s: str):
        def upd():
            self.status_var.set(s)
        self.root.after(0, upd)

    def start_downloads(self):
        if YoutubeDL is None:
            messagebox.showerror("Missing dependency", "yt-dlp is not installed.")
            return

        url = self.url_var.get().strip()
        outdir = self.output_var.get().strip()
        archive_name = self.archive_var.get().strip()
        cookies_file = self.cookies_var.get().strip()
        workers = max(1, int(self.workers_var.get() or WORKERS_DEFAULT))
        timeout = max(10, int(self.timeout_var.get() or TIMEOUT_DEFAULT))
        dry_run = bool(self.dry_run_var.get())

        if not url:
            messagebox.showwarning("Missing URL", "Enter a playlist or video URL.")
            return
        if not outdir:
            messagebox.showwarning("Missing output folder", "Choose an output folder.")
            return

        # compute archive file path
        if os.path.isabs(archive_name) and archive_name:
            archive_path = archive_name
        else:
            safe_makedirs(outdir)
            archive_path = os.path.join(outdir, archive_name)

        self.log_write(f"\nRun starting:\n URL: {url}\n Output: {outdir}\n Archive: {archive_path}\n Cookies: {cookies_file or '(none)'}\n Workers: {workers}\n Timeout: {timeout}s\n Dry-run: {dry_run}\n\n")
        self.start_btn.config(state=tk.DISABLED)
        self.set_status("Scanning playlist...")
        thr = threading.Thread(target=self._scan_and_run, args=(url, outdir, archive_path, cookies_file, workers, timeout, dry_run), daemon=True)
        thr.start()

    def _scan_and_run(self, url: str, outdir: str, archive_path: str, cookies_file: str, workers: int, timeout: int, dry_run: bool):
        try:
            # metadata extraction
            ydl_info_opts = {
                "skip_download": True,
                "quiet": True,
                "format": PREFERRED_FORMAT,
                "outtmpl": os.path.join(outdir, "%(playlist_index)s - %(title)s [%(id)s].%(ext)s"),
            }
            self.log_write("Gathering playlist metadata...\n")
            with YoutubeDL(ydl_info_opts) as ydl_info:
                try:
                    info = ydl_info.extract_info(url, download=False)
                except Exception as e:
                    self.log_write(f"Metadata extraction failed: {e}\n{traceback.format_exc()}\n")
                    self.start_btn.config(state=tk.NORMAL)
                    self.set_status("Error")
                    return

                if isinstance(info, dict) and info.get("entries"):
                    entries = [e for e in info["entries"] if e]
                else:
                    entries = [info]

                self.log_write(f"Found {len(entries)} items.\n\n")

                tasks = []
                for i, e in enumerate(entries, start=1):
                    if not e:
                        continue
                    # final pretty filename
                    try:
                        final_name = ydl_info.prepare_filename(e)
                    except Exception:
                        safe_title = e.get("title", "video").replace("/", "_")
                        vid = e.get("id", "")
                        ext = e.get("ext", "mp4")
                        final_name = os.path.join(outdir, f"{i:03d} - {safe_title} [{vid}].{ext}")

                    tasks.append({
                        "index": i,
                        "title": e.get("title", "<no title>"),
                        "url": e.get("webpage_url") or e.get("url"),
                        "final_path": final_name,
                        "id": e.get("id"),
                    })

                if dry_run:
                    self.log_write("Dry-run: listing planned final filenames (no downloads):\n")
                    for t in tasks:
                        self.log_write(f"[{t['index']}] {t['title']}\n    -> {os.path.basename(t['final_path'])}\n")
                    self.start_btn.config(state=tk.NORMAL)
                    self.set_status("Ready")
                    return

            # safe temp dir
            tmp_root = os.path.join(outdir, "yt_tmp_" + str(uuid.uuid4()))
            safe_makedirs(tmp_root)
            self.log_write(f"Safe temp dir created: {tmp_root}\n")
            self.set_status("Downloading...")

            successes = 0
            failures = 0

            # worker function
            def worker(task: Dict[str, Any]):
                idx = task["index"]
                title = task["title"]
                url_item = task["url"]
                final_path = task["final_path"]
                vid = task.get("id")

                self.log_write(f"[{idx}] Processing: {title}\n    -> final: {os.path.basename(final_path)}\n")

                safe_outtmpl = os.path.join(tmp_root, "%(id)s.%(ext)s")

                def progress_hook(d):
                    try:
                        status = d.get("status")
                        if status == "downloading":
                            downloaded = d.get("downloaded_bytes") or 0
                            total = d.get("total_bytes") or d.get("total_bytes_estimate")
                            if total:
                                pct = downloaded / total * 100
                                self.log_write(f"[P{idx}] {title}: {pct:.1f}%  {downloaded}/{total}\n")
                            else:
                                self.log_write(f"[P{idx}] {title}: downloading... {downloaded} bytes\n")
                        elif status == "finished":
                            self.log_write(f"[P{idx}] {title}: finished writing temp file\n")
                        elif status == "error":
                            self.log_write(f"[P{idx}] {title}: progress hook error: {d}\n")
                    except Exception:
                        self.log_write(f"[P{idx}] progress hook exception:\n{traceback.format_exc()}\n")

                # Build yt-dlp options
                opts = {
                    "format": PREFERRED_FORMAT,
                    "outtmpl": safe_outtmpl,
                    "merge_output_format": "mp4",
                    "progress_hooks": [progress_hook],
                    "download_archive": archive_path,
                    "quiet": True,
                    "noprogress": True,
                }

                if cookies_file:
                    opts["cookiefile"] = cookies_file

                class GuiLogger:
                    def debug(self_inner, msg): self.log_write(f"[yt-dlp debug] {msg}\n")
                    def info(self_inner, msg): self.log_write(f"[yt-dlp info] {msg}\n")
                    def warning(self_inner, msg): self.log_write(f"[yt-dlp warning] {msg}\n")
                    def error(self_inner, msg): self.log_write(f"[yt-dlp error] {msg}\n")

                opts["logger"] = GuiLogger()

                try:
                    with YoutubeDL(opts) as ydl:
                        ydl.download([url_item])
                except Exception as e:
                    self.log_write(f"[{idx}] yt-dlp error: {e}\n{traceback.format_exc()}\n")
                    return False

                # find temp file
                try:
                    temp_candidates = []
                    if vid:
                        cand = os.path.join(tmp_root, f"{vid}.mp4")
                        if os.path.exists(cand):
                            temp_candidates = [cand]
                    if not temp_candidates:
                        all_files = [os.path.join(tmp_root, f) for f in os.listdir(tmp_root)]
                        if all_files:
                            all_files = sorted(all_files, key=lambda p: os.path.getmtime(p), reverse=True)
                            temp_candidates = all_files

                    if not temp_candidates:
                        # likely skipped by archive or final already exists
                        if os.path.exists(final_path):
                            self.log_write(f"[{idx}] Skipped or already present: {os.path.basename(final_path)}\n")
                            return True
                        else:
                            self.log_write(f"[{idx}] No temp file and final missing — assume skipped by archive or failure.\n")
                            return False

                    temp_file = temp_candidates[0]
                    safe_makedirs(os.path.dirname(final_path))
                    if os.path.exists(final_path):
                        try:
                            backup = final_path + ".old"
                            os.replace(final_path, backup)
                            self.log_write(f"[{idx}] Existing final moved to backup: {os.path.basename(backup)}\n")
                        except Exception:
                            try:
                                os.remove(final_path)
                            except Exception:
                                pass
                    try:
                        shutil.move(temp_file, final_path)
                        self.log_write(f"[{idx}] Moved temp -> final: {os.path.basename(final_path)}\n")
                        return True
                    except PermissionError as pe:
                        self.log_write(f"[{idx}] PermissionError during move: {pe}\nTrying copy fallback...\n")
                        try:
                            shutil.copy2(temp_file, final_path)
                            os.remove(temp_file)
                            self.log_write(f"[{idx}] Copied temp -> final and removed temp.\n")
                            return True
                        except Exception:
                            self.log_write(f"[{idx}] Copy fallback failed: {traceback.format_exc()}\n")
                            return False
                    except Exception:
                        self.log_write(f"[{idx}] Move failed: {traceback.format_exc()}\n")
                        return False
                except Exception:
                    self.log_write(f"[{idx}] Finalization error: {traceback.format_exc()}\n")
                    return False

            # run ThreadPoolExecutor
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, MAX_WORKERS_CAP)) as executor:
                futures = {executor.submit(worker, t): t for t in tasks}
                for fut in concurrent.futures.as_completed(futures):
                    t = futures[fut]
                    try:
                        ok = fut.result()
                        if ok:
                            successes += 1
                        else:
                            failures += 1
                    except Exception:
                        failures += 1
                        self.log_write("Worker exception:\n" + traceback.format_exc() + "\n")

            self.log_write(f"\nRun finished: successes={successes}, failures={failures}\n")
            self.set_status("Done")
        except Exception:
            self.log_write("Fatal error in scan+run:\n" + traceback.format_exc() + "\n")
            self.set_status("Error")
        finally:
            self.start_btn.config(state=tk.NORMAL)

def main():
    root = tk.Tk()
    app = DownloaderApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()

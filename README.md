yt_playlist_downloader_gui_archive_cookies.py

Description
-----------
A small Tkinter GUI wrapper around yt-dlp that downloads YouTube playlists or individual videos with convenient features:

- Uses yt-dlp for robust downloading and metadata extraction.
- Keeps a download-archive file so videos already downloaded (by ID) are skipped.
- Downloads to a safe temporary folder named `yt_tmp_<uuid>` using a temp filename based on the video ID, then moves the completed file into a pretty final filename (playlist_index - title [id].ext).
- Prefers a muxed 720p format ("best[height<=720]") to avoid issues with separate video/audio streams.
- Optional `cookies.txt` support for age-restricted or account-only videos.
- Multithreaded worker pool with per-video progress hooks and simple GUI logging.

Requirements
------------
- Python 3.7+
- yt-dlp (install with `python -m pip install -U yt-dlp`)
- Optional: ffmpeg in PATH for merging or some formats (recommended but not strictly required)

Installation
------------
1. Ensure Python is installed and on PATH.
2. Install yt-dlp:

   python -m pip install -U yt-dlp

3. (Optional) Install ffmpeg and add it to your PATH for better format support.

Usage
-----
Run the GUI script:

   python yt_playlist_downloader_gui_archive_cookies.py

In the GUI:
- Enter a YouTube playlist or video URL.
- Choose an output folder (defaults to Downloads/YouTube).
- Set an archive filename (relative to the output folder by default). The archive stores video IDs to avoid redownloading the same video.
- (Optional) Choose a cookies file (cookies.txt) to access age-restricted or account-only content.
- Configure workers (concurrent downloads) and per-video timeout.
- Toggle Dry-run to only list planned filenames without downloading.
- Click Start to begin.

Notes / Behavior
----------------
- The script prefers the format `best[height<=720]` to get a reliable muxed 720p file. You can modify the `PREFERRED_FORMAT` constant in the script if needed.
- Downloads are first written into a temporary folder inside the output directory. Completed files are moved to their final pretty filenames.
- The download archive file stores video IDs and prevents already-archived videos from being downloaded again.
- GUI logging captures yt-dlp messages and simple progress updates.

Troubleshooting
---------------
- If you see a message that yt-dlp is missing, run `python -m pip install -U yt-dlp`.
- If merging or some formats fail, ensure `ffmpeg` is installed and in your PATH.
- On Windows, if file moves fail due to permission errors, the script attempts a copy fallback.

License & Attribution
---------------------
This is a lightweight personal utility script. Use it responsibly and follow YouTube's Terms of Service.

Contact / Improvements
----------------------
You can edit the script to tweak defaults (workers, timeout, preferred format) or add features like per-item retries, richer logging, or a saved settings file.
YouTube Playlist Downloader (yt-dlp CLI)

A simple and reliable command-line setup to download entire YouTube playlists with resume, skip, and archive functionality using yt-dlp.

This guide explains how to:
- Download playlists in the best quality (up to 720p)
- Skip already downloaded videos automatically
- Resume incomplete downloads
- Start from any point in a playlist
- Keep a persistent archive of downloaded videos

------------------------------------------------------------
REQUIREMENTS
------------------------------------------------------------
- Python 3.8+ (recommended: Python 3.10+)
- yt-dlp (YouTube downloader tool)
- FFmpeg (for merging video/audio and embedding thumbnails)

Install Dependencies:
    python -m pip install -U yt-dlp

FFmpeg can be downloaded from: https://ffmpeg.org/download.html

------------------------------------------------------------
BASIC USAGE {BASH}
------------------------------------------------------------
Download an entire playlist at up to 720p quality:

    python -m yt_dlp -f "best[height<=720]" \
    --no-overwrites \
    --continue \
    --ignore-errors \
    --output "C:\Users\DELL\Downloads\Cyfri_Updraft\%(playlist_index)s - %(title)s.%(ext)s" \
    "https://youtube.com/playlist?list=PL2-Nvp2Kn0FPH2xU3IbKrrkae-VVXs1vk"

------------------------------------------------------------
FLAG EXPLANATIONS
------------------------------------------------------------
- -f "best[height<=720]" : downloads best available video up to 720p.
- --no-overwrites        : skips files that already exist.
- --continue             : resumes incomplete downloads.
- --ignore-errors        : skips problematic videos.
- --output               : sets output folder and naming format.

------------------------------------------------------------
SKIP ALREADY DOWNLOADED VIDEOS
------------------------------------------------------------
The most reliable way to skip already downloaded videos is to use the --download-archive flag.

Example:
    python -m yt_dlp -f "best[height<=720]" \
    --no-overwrites \
    --continue \
    --ignore-errors \
    --download-archive "C:\Users\DELL\Downloads\Cyfri_Updraft\archive.txt" \
    --output "C:\Users\DELL\Downloads\Cyfri_Updraft\%(playlist_index)s - %(title)s.%(ext)s" \
    "https://youtube.com/playlist?list=PL2-Nvp2Kn0FPH2xU3IbKrrkae-VVXs1vk"

------------------------------------------------------------
START FROM A SPECIFIC VIDEO
------------------------------------------------------------
If you want to start from a specific point (e.g., video #16), use:

    --playlist-start 16

Example:
    python -m yt_dlp -f "best[height<=720]" \
    --no-overwrites \
    --continue \
    --ignore-errors \
    --playlist-start 16 \
    --download-archive "C:\Users\DELL\Downloads\Cyfri_Updraft\archive.txt" \
    --output "C:\Users\DELL\Downloads\Cyfri_Updraft\%(playlist_index)s - %(title)s.%(ext)s" \
    "https://youtube.com/playlist?list=PL2-Nvp2Kn0FPH2xU3IbKrrkae-VVXs1vk"

------------------------------------------------------------
LIST PLAYLIST CONTENTS BEFORE DOWNLOADING
------------------------------------------------------------
To preview playlist videos (and their order):
    python -m yt_dlp --flat-playlist "https://youtube.com/playlist?list=YOUR_PLAYLIST_ID"

------------------------------------------------------------
OUTPUT FORMAT
------------------------------------------------------------
Videos are saved as:
    C:\Users\DELL\Downloads\Cyfri_Updraft\
    ├── 001 - Introduction.mp4
    ├── 002 - Getting Started.mp4
    ├── 003 - Smart Contracts Basics.mp4
    └── ...

------------------------------------------------------------
PRO TIPS
------------------------------------------------------------
- You can safely rerun the command anytime — yt-dlp will only download new or missing videos.
- Combine --download-archive with --playlist-start for precise control.
- Use quotes around paths if they contain spaces.

------------------------------------------------------------
OPTIONAL ENHANCEMENTS
------------------------------------------------------------
Embed thumbnails and metadata:
    --embed-thumbnail --add-metadata

Merge video/audio into MP4:
    --merge-output-format mp4

Use cookies for private or age-restricted videos:
    --cookies "C:\path\to\cookies.txt"

------------------------------------------------------------
FULL EXAMPLE COMMAND
------------------------------------------------------------
    python -m yt_dlp -f "best[height<=720]" \
    --no-overwrites \
    --continue \
    --ignore-errors \
    --embed-thumbnail \
    --add-metadata \
    --merge-output-format mp4 \
    --download-archive "C:\Users\DELL\Downloads\Cyfri_Updraft\archive.txt" \
    --output "C:\Users\DELL\Downloads\Cyfri_Updraft\%(playlist_index)s - %(title)s.%(ext)s" \
    "https://youtube.com/playlist?list=PL2-Nvp2Kn0FPH2xU3IbKrrkae-VVXs1vk"

------------------------------------------------------------
LICENSE
------------------------------------------------------------
This project uses yt-dlp, a fork of youtube-dl licensed under the Unlicense.

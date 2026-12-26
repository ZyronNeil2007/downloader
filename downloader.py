#!/usr/bin/env python3
"""Paste-a-link downloader.

Direct files (zip, pdf, images, mp4...) work with plain Python.
Video pages (YouTube, Bilibili, etc.) also need:  pip install -U yt-dlp
ffmpeg is needed for MP3 and for best-quality video.
"""
import hashlib
import mimetypes
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from email.message import Message
from pathlib import Path

try:
    import readline  # noqa: F401  (arrow keys, and very long pasted links)
except ImportError:
    pass

try:
    import yt_dlp
except ImportError:
    yt_dlp = None

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; paste-downloader/1.0)"}
MODES = ("auto", "file", "video", "audio")

HELP = """
Paste one or more links and press Enter.

Commands:
  mode auto    pick the right method for each link (default)
  mode file    save exactly what the link returns
  mode video   download the video from a page
  mode audio   download the audio only, as MP3
  folder PATH  change where files are saved
  help         show this message
  quit         exit
"""


def size_text(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def encode_url(url):
    """Allow links that contain Chinese or other non-ASCII characters."""
    p = urllib.parse.urlsplit(url)
    host = p.netloc if p.netloc.isascii() else p.netloc.encode("idna").decode()
    safe = "/%:=&?~#+!$,;'@()*[]-._"
    return urllib.parse.urlunsplit((
        p.scheme, host,
        urllib.parse.quote(p.path, safe=safe),
        urllib.parse.quote(p.query, safe=safe),
        "",
    ))


def file_name(response, url):
    """Choose a safe file name from the server's reply or the link."""
    msg = Message()
    msg["content-disposition"] = response.headers.get("Content-Disposition", "")
    name = msg.get_filename()
    if not name:
        path = urllib.parse.urlsplit(response.geturl()).path
        name = urllib.parse.unquote(path.rstrip("/").split("/")[-1])

    # Never let a server choose a folder or a hidden file.
    name = name.replace("\\", "/").split("/")[-1]
    name = re.sub(r'[<>:"|?*\x00-\x1f]', "_", name).strip(" .")
    if not name:
        name = "download_" + hashlib.sha1(url.encode()).hexdigest()[:8]

    stem, ext = os.path.splitext(name)
    if not ext:
        ext = mimetypes.guess_extension(response.headers.get_content_type()) or ""
    if re.fullmatch(r"(?i)con|prn|aux|nul|com\d|lpt\d", stem):
        stem = "_" + stem
    return stem[:80] + ext[:20]


def unused_path(folder, name):
    path = folder / name
    stem, ext = os.path.splitext(name)
    i = 1
    while path.exists():
        path = folder / f"{stem} ({i}){ext}"
        i += 1
    return path


def show_progress(done, total, start):
    speed = done / max(time.time() - start, 0.001)
    if total:
        frac = min(done / total, 1)
        bar = "#" * int(frac * 25)
        text = f"[{bar:<25}] {frac:6.1%}  {size_text(done)}  {size_text(speed)}/s"
    else:
        text = f"{size_text(done)}  {size_text(speed)}/s"
    print(f"\r  {text:<70}", end="", flush=True)


def save_response(response, url, folder):
    target = unused_path(folder, file_name(response, url))
    part = target.with_name(target.name + ".part")
    total = int(response.headers.get("Content-Length") or 0)
    done, start = 0, time.time()
    try:
        with open(part, "wb") as out:
            while chunk := response.read(64 * 1024):
                out.write(chunk)
                done += len(chunk)
                show_progress(done, total, start)
        if total and done < total:
            raise OSError("connection closed before the file was complete")
        part.replace(target)
    finally:
        part.unlink(missing_ok=True)  # remove half-finished files
    print(f"\n  Saved: {target}")


def download_media(url, folder, audio_only):
    if yt_dlp is None:
        raise RuntimeError("this needs yt-dlp. Run:  pip install -U yt-dlp")
    has_ffmpeg = shutil.which("ffmpeg") is not None
    options = {
        "paths": {"home": str(folder)},
        "outtmpl": "%(title).80s [%(id)s].%(ext)s",
        "noplaylist": True,
        "windowsfilenames": True,
    }
    if audio_only:
        if not has_ffmpeg:
            raise RuntimeError("MP3 needs ffmpeg. Please install it first.")
        options["format"] = "bestaudio/best"
        # A separate name, so a video saved earlier is never converted and deleted.
        options["outtmpl"] = "%(title).80s [%(id)s] audio.%(ext)s"
        options["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3"}
        ]
    elif has_ffmpeg:
        options["format"] = "bestvideo*+bestaudio/best"
    else:
        print("  (ffmpeg not found, so quality may be lower)")
        options["format"] = "best"
    with yt_dlp.YoutubeDL(options) as downloader:
        downloader.download([url])
    print(f"  Saved in: {folder}")


def download(url, folder, mode):
    folder.mkdir(parents=True, exist_ok=True)
    if mode in ("video", "audio"):
        download_media(url, folder, mode == "audio")
        return

    request = urllib.request.Request(encode_url(url), headers=HEADERS)
    try:
        response = urllib.request.urlopen(request, timeout=30)
    except urllib.error.HTTPError as error:
        # Some video sites block simple requests but work with yt-dlp.
        if mode == "auto" and yt_dlp and error.code in (403, 412, 429):
            download_media(url, folder, False)
            return
        raise

    with response:
        is_page = response.headers.get_content_type() == "text/html"
        if mode == "file" or not is_page:
            save_response(response, url, folder)
            return

        print("  This is a web page. Looking for a video...")
        try:
            download_media(url, folder, False)
        except Exception as error:
            print(f"  No video downloaded: {error}")
            if input("  Save the page itself instead? [y/N] ").strip().lower() == "y":
                save_response(response, url, folder)


def main():
    folder = Path.home() / "Downloads"
    mode = "auto"
    print("=== Paste-a-Link Downloader ===")
    print(HELP)
    if yt_dlp is None:
        print("Note: yt-dlp is not installed, so only direct file links will work.")
        print("For video sites run:  pip install -U yt-dlp\n")

    while True:
        try:
            line = input(f"\n[{mode}] {folder}\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            return

        if not line:
            continue
        command, _, value = line.partition(" ")
        command, value = command.lower(), value.strip()

        if command in ("quit", "exit", "q"):
            print("Bye!")
            return
        if command == "help":
            print(HELP)
            continue
        if command == "mode":
            if value.lower() in MODES:
                mode = value.lower()
            else:
                print("Choose one of: " + ", ".join(MODES))
            continue
        if command == "folder":
            if value:
                folder = Path(value.strip("\"'")).expanduser().resolve()
            print(f"Saving to: {folder}")
            continue

        # Also finds links inside copied "share" text from phone apps.
        links = re.findall(r"""https?://[^\s<>"'，。！】）]+""", line)
        if not links:
            print("No http:// or https:// link found. Type 'help' for commands.")
            continue

        for number, url in enumerate(links, 1):
            print(f"\n({number}/{len(links)}) {url}")
            try:
                download(url, folder, mode)
            except KeyboardInterrupt:
                print("\n  Cancelled.")
                break
            except Exception as error:  # keep the program running
                print(f"\n  Failed: {error}")


if __name__ == "__main__":
    if sys.version_info < (3, 8):
        sys.exit("Python 3.8 or newer is required.")
    main()
# Paste-a-Link Downloader

An interactive terminal program: paste a link, press Enter, and the file is saved to your computer.

## Features

- Downloads direct files (zip, PDF, images, MP4 and so on)
- Downloads video or MP3 audio from web pages, using yt-dlp
- Accepts several links at once, including links inside copied "share" text
- Handles Chinese and other non-English file names
- Never overwrites an existing file from a direct download
- Removes half-finished direct downloads after an error or Ctrl+C

## Requirements

| Software | Needed for |
|---|---|
| Python 3.8 or newer | everything |
| yt-dlp | video and audio from web pages |
| ffmpeg | MP3, and the best video quality |

Direct file downloads work with Python alone.

## Install

Install yt-dlp:

```bash
pip install -U yt-dlp
```

Install ffmpeg:

| System | Command |
|---|---|
| Windows | `winget install ffmpeg` |
| macOS | `brew install ffmpeg` |
| Ubuntu / Debian | `sudo apt install ffmpeg` |

## Run

Open a terminal in the folder that contains `downloader.py`:

```bash
python downloader.py
```

On macOS or Linux, use `python3` instead of `python`.

## Usage

Paste a link at the `>` prompt and press Enter. Files go to your `Downloads` folder.

```
[auto] /home/you/Downloads
> https://example.com/file.zip
```

### Commands

| Command | What it does |
|---|---|
| `mode auto` | Picks the method for each link (default) |
| `mode file` | Saves exactly what the link returns |
| `mode video` | Downloads the video from a page |
| `mode audio` | Downloads the audio only, as MP3 |
| `folder PATH` | Changes where files are saved |
| `help` | Shows the commands |
| `quit`, `exit` or `q` | Closes the program |

Press Ctrl+C during a download to cancel it, or at the prompt to exit.

The mode and folder reset each time you restart the program.

## Troubleshooting

| Problem | What to try |
|---|---|
| `this needs yt-dlp` | Run `pip install -U yt-dlp` |
| `MP3 needs ffmpeg` | Install ffmpeg, then open a new terminal |
| A video site stopped working | Update yt-dlp with `pip install -U yt-dlp` |
| `No http:// or https:// link found` | Check that the link starts with `http://` or `https://` |
| `externally-managed-environment` from pip | Use a virtual environment (below) |

To use a virtual environment on macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U yt-dlp
python downloader.py
```

## Limitations

- Only `http` and `https` links. Magnet and torrent downloads are not supported.
- DRM-protected video (for example Netflix) cannot be downloaded.
- There is no login option, so content behind a sign-in may fail.
- Interrupted direct downloads start again from the beginning.
- A playlist link that also points to one video downloads only that video.

## Fair use

Download only content you have permission to save, and follow each site's terms.

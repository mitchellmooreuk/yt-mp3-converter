# YT → MP3 Converter

A local-only Flask web app that extracts audio from YouTube videos and saves them as 192kbps MP3s.
No data leaves your machine.

---

## Prerequisites

### 1. Python 3.10+
Already on Fedora. Verify with:
```bash
python3 --version
```

### 2. ffmpeg (required for audio conversion)
```bash
sudo dnf install ffmpeg
```
> If ffmpeg is not in the default Fedora repos, enable RPM Fusion first:
> ```bash
> sudo dnf install https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-$(rpm -E %fedora).noarch.rpm
> sudo dnf install ffmpeg
> ```

---

## Setup

```bash
# Clone or copy the project folder, then:
cd yt-mp3

# Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt
```

---

## Running

```bash
source .venv/bin/activate   # if not already active
python app.py
```

Open your browser at: **http://localhost:5055**

Paste a YouTube URL, hit **Extract**, and download your MP3 when it's ready.

Downloaded files are saved temporarily to the `downloads/` folder inside the project directory.

---

## Keeping yt-dlp up to date

YouTube changes its internals frequently. If downloads stop working, update yt-dlp:

```bash
pip install -U yt-dlp
```

Or update it without the venv:
```bash
yt-dlp -U   # if installed globally
```

---

## Notes

- Output: 192kbps MP3 via FFmpeg post-processing
- Jobs are tracked in memory only — restarting the server clears job state
- The `downloads/` directory is not automatically cleaned up; clear it manually or add a cron job
- For personal use only — respect copyright and YouTube ToS

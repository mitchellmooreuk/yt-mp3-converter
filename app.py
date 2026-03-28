import os
import re
import uuid
import threading
from pathlib import Path
from flask import Flask, request, jsonify, send_file, render_template_string
import yt_dlp

app = Flask(__name__)

DOWNLOAD_DIR = Path("downloads")
DOWNLOAD_DIR.mkdir(exist_ok=True)

# Track job state in memory (sufficient for single-user local tool)
jobs = {}


def sanitize_filename(name: str) -> str:
    return re.sub(r'[^\w\s\-.]', '', name).strip()


def download_audio(job_id: str, url: str):
    output_template = str(DOWNLOAD_DIR / f"{job_id}.%(ext)s")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = info.get("title", "audio")
            jobs[job_id]["title"] = sanitize_filename(title)
            jobs[job_id]["status"] = "done"
    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["error"] = str(e)


HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>YT → MP3</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Bebas+Neue&display=swap');

  :root {
    --bg: #0a0a0a;
    --surface: #111;
    --border: #222;
    --accent: #e8ff00;
    --accent2: #ff4d4d;
    --text: #f0f0f0;
    --muted: #555;
  }

  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    background: var(--bg);
    color: var(--text);
    font-family: 'DM Mono', monospace;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 2rem;
    overflow-x: hidden;
  }

  body::before {
    content: '';
    position: fixed;
    inset: 0;
    background: radial-gradient(ellipse 60% 50% at 50% -10%, rgba(232,255,0,0.07) 0%, transparent 70%);
    pointer-events: none;
  }

  .container {
    width: 100%;
    max-width: 680px;
    position: relative;
  }

  .header {
    margin-bottom: 3rem;
  }

  .logo {
    font-family: 'Bebas Neue', sans-serif;
    font-size: clamp(3rem, 10vw, 6rem);
    letter-spacing: 0.02em;
    line-height: 0.9;
    color: var(--text);
  }

  .logo span { color: var(--accent); }

  .tagline {
    font-size: 0.7rem;
    color: var(--muted);
    letter-spacing: 0.15em;
    text-transform: uppercase;
    margin-top: 0.75rem;
  }

  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    padding: 2rem;
    position: relative;
  }

  .card::before {
    content: '';
    position: absolute;
    top: -1px; left: 0; right: 0;
    height: 2px;
    background: var(--accent);
  }

  .input-row {
    display: flex;
    gap: 0.75rem;
    flex-wrap: wrap;
  }

  input[type="text"] {
    flex: 1;
    min-width: 0;
    background: var(--bg);
    border: 1px solid var(--border);
    color: var(--text);
    font-family: 'DM Mono', monospace;
    font-size: 0.8rem;
    padding: 0.85rem 1rem;
    outline: none;
    transition: border-color 0.2s;
  }

  input[type="text"]:focus { border-color: var(--accent); }
  input[type="text"]::placeholder { color: var(--muted); }

  button {
    background: var(--accent);
    color: #000;
    border: none;
    font-family: 'DM Mono', monospace;
    font-size: 0.8rem;
    font-weight: 500;
    padding: 0.85rem 1.5rem;
    cursor: pointer;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    transition: background 0.15s, transform 0.1s;
    white-space: nowrap;
  }

  button:hover { background: #d4e800; }
  button:active { transform: scale(0.98); }
  button:disabled { background: var(--muted); color: #333; cursor: not-allowed; }

  .status-box {
    margin-top: 1.5rem;
    display: none;
  }

  .status-box.visible { display: block; }

  .status-label {
    font-size: 0.65rem;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 0.5rem;
  }

  .progress-bar {
    height: 2px;
    background: var(--border);
    margin-bottom: 1rem;
    overflow: hidden;
  }

  .progress-fill {
    height: 100%;
    background: var(--accent);
    width: 0%;
    transition: width 0.3s;
    animation: pulse-bar 1.5s ease-in-out infinite;
  }

  @keyframes pulse-bar {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.6; }
  }

  .progress-fill.done { animation: none; width: 100%; }
  .progress-fill.error { background: var(--accent2); animation: none; width: 100%; }

  .status-text {
    font-size: 0.75rem;
    color: var(--text);
  }

  .download-btn {
    display: none;
    margin-top: 1rem;
    width: 100%;
    background: transparent;
    border: 1px solid var(--accent);
    color: var(--accent);
    padding: 0.85rem;
    text-align: center;
    text-decoration: none;
    font-family: 'DM Mono', monospace;
    font-size: 0.8rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    transition: background 0.2s, color 0.2s;
    cursor: pointer;
  }

  .download-btn:hover { background: var(--accent); color: #000; }
  .download-btn.visible { display: block; }

  .footer {
    margin-top: 3rem;
    font-size: 0.6rem;
    color: var(--muted);
    letter-spacing: 0.12em;
    text-transform: uppercase;
    border-top: 1px solid var(--border);
    padding-top: 1rem;
  }

  .disclaimer {
    margin-top: 1.5rem;
    font-size: 0.65rem;
    color: var(--muted);
    line-height: 1.7;
    border-left: 2px solid var(--border);
    padding-left: 1rem;
  }
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <div class="logo">YT<span>→</span><br>MP3</div>
    <div class="tagline">Local audio extractor &bull; 192kbps &bull; No cloud</div>
  </div>

  <div class="card">
    <div class="input-row">
      <input type="text" id="url" placeholder="https://www.youtube.com/watch?v=..." autocomplete="off" spellcheck="false">
      <button id="go-btn" onclick="startDownload()">Extract</button>
    </div>

    <div class="status-box" id="status-box">
      <div class="status-label">Status</div>
      <div class="progress-bar"><div class="progress-fill" id="progress-fill"></div></div>
      <div class="status-text" id="status-text">Processing…</div>
    </div>

    <a class="download-btn" id="download-btn" href="#">⬇ Download MP3</a>
  </div>

  <div class="disclaimer">
    For personal use on content you own or that is licensed for download.
    Respect copyright law and YouTube's Terms of Service.
  </div>

  <div class="footer">Runs entirely on your machine &mdash; no data leaves localhost</div>
</div>

<script>
  let pollInterval = null;

  async function startDownload() {
    const url = document.getElementById('url').value.trim();
    if (!url) return;

    const btn = document.getElementById('go-btn');
    const statusBox = document.getElementById('status-box');
    const statusText = document.getElementById('status-text');
    const progressFill = document.getElementById('progress-fill');
    const downloadBtn = document.getElementById('download-btn');

    btn.disabled = true;
    downloadBtn.classList.remove('visible');
    progressFill.className = 'progress-fill';
    progressFill.style.width = '30%';
    statusText.textContent = 'Fetching video info…';
    statusBox.classList.add('visible');

    try {
      const res = await fetch('/convert', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url })
      });
      const data = await res.json();

      if (!res.ok) {
        showError(data.error || 'Unknown error');
        return;
      }

      statusText.textContent = 'Downloading & converting…';
      progressFill.style.width = '60%';

      pollInterval = setInterval(() => pollStatus(data.job_id), 1500);
    } catch (e) {
      showError('Failed to contact server');
    }
  }

  async function pollStatus(jobId) {
    try {
      const res = await fetch(`/status/${jobId}`);
      const data = await res.json();

      if (data.status === 'done') {
        clearInterval(pollInterval);
        document.getElementById('progress-fill').className = 'progress-fill done';
        document.getElementById('status-text').textContent = `Ready: ${data.title}.mp3`;
        const dlBtn = document.getElementById('download-btn');
        dlBtn.href = `/download/${jobId}`;
        dlBtn.classList.add('visible');
        document.getElementById('go-btn').disabled = false;
      } else if (data.status === 'error') {
        clearInterval(pollInterval);
        showError(data.error);
      }
    } catch (e) {
      // network blip, keep polling
    }
  }

  function showError(msg) {
    clearInterval(pollInterval);
    document.getElementById('progress-fill').className = 'progress-fill error';
    document.getElementById('status-text').textContent = `Error: ${msg}`;
    document.getElementById('go-btn').disabled = false;
  }

  document.getElementById('url').addEventListener('keydown', e => {
    if (e.key === 'Enter') startDownload();
  });
</script>
</body>
</html>"""


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/convert", methods=["POST"])
def convert():
    data = request.get_json(force=True)
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify({"error": "No URL provided"}), 400

    job_id = str(uuid.uuid4())
    jobs[job_id] = {"status": "processing", "title": None, "error": None}

    thread = threading.Thread(target=download_audio, args=(job_id, url), daemon=True)
    thread.start()

    return jsonify({"job_id": job_id})


@app.route("/status/<job_id>")
def status(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "Unknown job"}), 404
    return jsonify(job)


@app.route("/download/<job_id>")
def download(job_id):
    job = jobs.get(job_id)
    if not job or job["status"] != "done":
        return jsonify({"error": "Not ready"}), 404

    mp3_path = DOWNLOAD_DIR / f"{job_id}.mp3"
    if not mp3_path.exists():
        return jsonify({"error": "File not found"}), 404

    filename = f"{job['title']}.mp3"
    return send_file(mp3_path, as_attachment=True, download_name=filename)


if __name__ == "__main__":
    app.run(debug=False, port=5055)

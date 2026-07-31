"""Download a YouTube video's audio as mp3 using yt-dlp."""

import subprocess
import sys
from pathlib import Path

DOWNLOADS_DIR = Path(__file__).parent / "downloads"


def download_audio(url: str) -> Path:
    """Download `url` as mp3 into downloads/ and return the resulting file path."""
    DOWNLOADS_DIR.mkdir(exist_ok=True)

    cmd = [
        sys.executable, "-m", "yt_dlp",
        "-x", "--audio-format", "mp3",
        "--no-playlist",
        "-o", str(DOWNLOADS_DIR / "%(id)s.%(ext)s"),
        "--print", "after_move:filepath",
        url,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"yt-dlp failed:\n{result.stderr}")

    filepath = result.stdout.strip().splitlines()[-1]
    return Path(filepath)

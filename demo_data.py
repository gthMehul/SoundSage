"""
demo_data.py
────────────
Built-in track library for SoundSage DEMO_MODE.
Enables full audio analysis (Mel Spectrogram + MFCCs + Cosine Similarity)
without any Spotify API credentials.

Audio Sources:
  • Bensound.com — free Creative Commons music (attribution required)
    License: https://www.bensound.com/licensing
  • Local files in demo_audio/ directory (most reliable — add your own MP3s)

HOW TO ADD YOUR OWN TRACKS (recommended for offline use):
  1. Create a folder called  demo_audio/  in the project root
  2. Drop any MP3 / WAV / OGG / FLAC files inside
  3. Name them  "Artist - Title.mp3"  for best metadata parsing
  4. Restart the app — SoundSage will auto-detect them
"""

import os
import logging

log = logging.getLogger(__name__)

# Path to optional local audio files folder
DEMO_AUDIO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_audio")

# ── Hardcoded Remote Tracks ────────────────────────────────────────────────────
# These use direct MP3 links from Bensound.com (free CC tier).
# If a URL fails to download, it is silently skipped by the recommendation engine.

_HARDCODED_TRACKS: list[dict] = [

    # ── Electronic / Ambient ───────────────────────────────────────────────────
    {
        "id": "demo_001",
        "name": "Dreams",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Electronic",
        "album_art": "https://picsum.photos/seed/ssdem001/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-dreams.mp3",
        "external_url": "https://www.bensound.com/royalty-free-music/track/dreams",
        "duration_ms": 206000,
        "popularity": 88,
    },
    {
        "id": "demo_002",
        "name": "Creative Minds",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Electronic",
        "album_art": "https://picsum.photos/seed/ssdem002/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-creativeminds.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 213000,
        "popularity": 76,
    },
    {
        "id": "demo_003",
        "name": "Evolution",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Electronic",
        "album_art": "https://picsum.photos/seed/ssdem003/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-evolution.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 180000,
        "popularity": 79,
    },
    {
        "id": "demo_004",
        "name": "Dubstep",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Electronic",
        "album_art": "https://picsum.photos/seed/ssdem004/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-dubstep.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 232000,
        "popularity": 74,
    },

    # ── Jazz ───────────────────────────────────────────────────────────────────
    {
        "id": "demo_005",
        "name": "Jazzy Frenchy",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Jazz",
        "album_art": "https://picsum.photos/seed/ssdem005/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-jazzyfrenchy.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 155000,
        "popularity": 81,
    },
    {
        "id": "demo_006",
        "name": "The Jazz Piano",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Jazz",
        "album_art": "https://picsum.photos/seed/ssdem006/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-thejazzpiano.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 152000,
        "popularity": 77,
    },
    {
        "id": "demo_007",
        "name": "The Lounge",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Jazz",
        "album_art": "https://picsum.photos/seed/ssdem007/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-thelounge.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 148000,
        "popularity": 72,
    },
    {
        "id": "demo_008",
        "name": "Moose",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Jazz",
        "album_art": "https://picsum.photos/seed/ssdem008/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-moose.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 167000,
        "popularity": 68,
    },

    # ── Acoustic / Folk ────────────────────────────────────────────────────────
    {
        "id": "demo_009",
        "name": "Ukulele",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Acoustic",
        "album_art": "https://picsum.photos/seed/ssdem009/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-ukulele.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 186000,
        "popularity": 90,
    },
    {
        "id": "demo_010",
        "name": "Acoustic Breeze",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Acoustic",
        "album_art": "https://picsum.photos/seed/ssdem010/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-acousticbreeze.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 200000,
        "popularity": 84,
    },
    {
        "id": "demo_011",
        "name": "Tenderness",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Acoustic",
        "album_art": "https://picsum.photos/seed/ssdem011/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-tenderness.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 198000,
        "popularity": 71,
    },
    {
        "id": "demo_012",
        "name": "Clear Day",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Acoustic",
        "album_art": "https://picsum.photos/seed/ssdem012/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-clearday.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 192000,
        "popularity": 73,
    },

    # ── Cinematic / Orchestral ─────────────────────────────────────────────────
    {
        "id": "demo_013",
        "name": "Epic",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Cinematic",
        "album_art": "https://picsum.photos/seed/ssdem013/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-epic.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 155000,
        "popularity": 89,
    },
    {
        "id": "demo_014",
        "name": "Slow Motion",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Cinematic",
        "album_art": "https://picsum.photos/seed/ssdem014/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-slowmotion.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 216000,
        "popularity": 82,
    },
    {
        "id": "demo_015",
        "name": "Adventure",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Cinematic",
        "album_art": "https://picsum.photos/seed/ssdem015/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-adventure.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 179000,
        "popularity": 85,
    },
    {
        "id": "demo_016",
        "name": "Better Days",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Cinematic",
        "album_art": "https://picsum.photos/seed/ssdem016/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-betterdays.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 185000,
        "popularity": 80,
    },

    # ── Pop / Rock ─────────────────────────────────────────────────────────────
    {
        "id": "demo_017",
        "name": "Sunny",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Pop",
        "album_art": "https://picsum.photos/seed/ssdem017/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-sunny.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 201000,
        "popularity": 86,
    },
    {
        "id": "demo_018",
        "name": "Happy Rock",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Rock",
        "album_art": "https://picsum.photos/seed/ssdem018/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-happyrock.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 134000,
        "popularity": 78,
    },
    {
        "id": "demo_019",
        "name": "A New Beginning",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Pop",
        "album_art": "https://picsum.photos/seed/ssdem019/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-anewbeginning.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 226000,
        "popularity": 75,
    },
    {
        "id": "demo_020",
        "name": "Memories",
        "artists": "Benjamin Tissot (Bensound)",
        "album": "Bensound Free · Pop",
        "album_art": "https://picsum.photos/seed/ssdem020/300/300",
        "preview_url": "https://www.bensound.com/bensound-music/bensound-memories.mp3",
        "external_url": "https://www.bensound.com",
        "duration_ms": 213000,
        "popularity": 77,
    },
]


# ── Local File Scanner ─────────────────────────────────────────────────────────
def _scan_local_audio() -> list[dict]:
    """
    Scan the demo_audio/ directory for audio files and build track objects.
    Filename convention:  "Artist - Title.mp3"
    Falls back to using the filename as the title if no dash separator found.
    """
    supported = {".mp3", ".wav", ".ogg", ".flac", ".m4a"}
    tracks = []

    if not os.path.isdir(DEMO_AUDIO_DIR):
        return tracks

    files = sorted(
        f for f in os.listdir(DEMO_AUDIO_DIR)
        if os.path.splitext(f)[1].lower() in supported
    )

    for i, filename in enumerate(files):
        stem = os.path.splitext(filename)[0]
        parts = stem.split(" - ", 1)
        artist = parts[0].strip() if len(parts) == 2 else "Unknown Artist"
        title  = parts[1].strip() if len(parts) == 2 else stem

        local_path = os.path.abspath(os.path.join(DEMO_AUDIO_DIR, filename))
        track_id   = f"local_{i:03d}"

        tracks.append({
            "id":           track_id,
            "name":         title,
            "artists":      artist,
            "album":        "Local Audio Library",
            "album_art":    f"https://picsum.photos/seed/local{i:03d}/300/300",
            # Use a Flask-served HTTP path so the browser can load it
            # (file:// URLs are blocked by browsers for security)
            "preview_url":  f"/api/local-audio/{filename}",
            "external_url": "",
            "duration_ms": 0,
            "popularity":  75,
            "_is_local":   True,
            "_local_path": local_path,
        })
        log.info("Demo: found local audio '%s'", filename)

    return tracks


# ── Public API ─────────────────────────────────────────────────────────────────
def get_all_tracks() -> list[dict]:
    """
    Return all available demo tracks.
    Local files (from demo_audio/) are prepended so they appear first.
    """
    local = _scan_local_audio()
    if local:
        log.info("Demo: %d local file(s) found — listed first", len(local))
    return local + _HARDCODED_TRACKS


def search_demo_tracks(query: str, limit: int = 12) -> list[dict]:
    """
    Fuzzy search demo tracks by name, artist, or album.
    If no matches, returns the full library (so the demo is always usable).
    """
    all_tracks = get_all_tracks()
    q = query.lower().strip()

    if not q:
        return all_tracks[:limit]

    scored = []
    for track in all_tracks:
        score = 0
        if q in track["name"].lower():    score += 3
        if q in track["artists"].lower(): score += 2
        if q in track.get("album", "").lower(): score += 1
        if score:
            scored.append((score, track))

    if not scored:
        # No keyword match — return full library (query acts as genre hint)
        return all_tracks[:limit]

    scored.sort(key=lambda x: x[0], reverse=True)
    return [t for _, t in scored[:limit]]


def get_demo_track(track_id: str) -> dict | None:
    """Return a single demo track by its ID, or None if not found."""
    for track in get_all_tracks():
        if track["id"] == track_id:
            return track
    return None


def get_demo_candidates(track_id: str, limit: int = 15) -> list[dict]:
    """
    Return demo tracks to use as recommendation candidates.
    Excludes the target track itself.
    Only returns tracks that have a preview_url.
    """
    candidates = [
        t for t in get_all_tracks()
        if t["id"] != track_id and t.get("preview_url")
    ]
    return candidates[:limit]

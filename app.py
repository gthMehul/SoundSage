"""
app.py
──────
SoundSage Flask backend.

Routes:
  GET  /                  → serve the single-page dashboard
  POST /api/search        → search tracks (Spotify or demo library)
  POST /api/recommend     → MFCC extraction + cosine similarity ranking
  POST /api/spectrogram   → return Mel spectrogram matrix for a preview URL

Modes:
  DEMO_MODE=false (default) — requires SPOTIFY_CLIENT_ID + SPOTIFY_CLIENT_SECRET
  DEMO_MODE=true            — uses built-in Bensound track library, no API key needed

Audio processing pipeline (for /api/recommend and /api/spectrogram):
  1. Fetch audio bytes: HTTP URL via requests, or local file:// path directly
  2. librosa.load(duration=30) → waveform + sample rate (capped at 30 s)
  3. librosa.feature.melspectrogram() → power spectrogram
  4. librosa.power_to_db() → log-scale dB spectrogram
  5. librosa.feature.mfcc(n_mfcc=13) → 13 coefficient time-series
  6. np.mean(axis=1) → 1D feature vector (shape: [13])
  7. sklearn cosine_similarity() → ranked similarity scores
"""

import io
import os
import logging
import numpy as np
import librosa
import requests

from flask import Flask, jsonify, render_template, request, Response, send_file
from flask import stream_with_context
from urllib.parse import urlparse
from sklearn.metrics.pairwise import cosine_similarity
from dotenv import load_dotenv

import spotify_client as sp

# ── Setup ──────────────────────────────────────────────────────────────────────
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "soundsage-dev-secret")

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger(__name__)

# ── Demo Mode ──────────────────────────────────────────────────────────────────
# Set DEMO_MODE=true in .env to run without Spotify API credentials.
DEMO_MODE: bool = os.environ.get("DEMO_MODE", "false").lower() in ("1", "true", "yes")

if DEMO_MODE:
    import demo_data as _demo
    log.info("🎭 DEMO MODE active — Spotify API credentials not required")
else:
    log.info("🟢 Spotify API mode active")

# ── Audio Processing Constants ─────────────────────────────────────────────────
SAMPLE_RATE = 22050    # Hz — librosa default
N_MFCC = 13            # Number of MFCC coefficients to extract
N_MELS = 128           # Mel filter banks for spectrogram
HOP_LENGTH = 512       # Frames between STFT windows
N_FFT = 2048           # FFT window size
DOWNLOAD_TIMEOUT = 15  # seconds
AUDIO_DURATION = 30.0  # Load at most 30 seconds of audio (speeds up long demo files)


# ── Helper Functions ───────────────────────────────────────────────────────────
# Base directory of this file (project root)
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_DEMO_AUDIO_DIR = os.path.join(_BASE_DIR, "demo_audio")

def download_preview(preview_url: str) -> bytes:
    """
    Fetch audio bytes from:
      • An HTTP/HTTPS URL (Spotify preview or Bensound remote)
      • A local file served via  /api/local-audio/<filename>  (demo_audio/ files)
      • A legacy  file://  path (kept for backward compatibility)
    """
    if preview_url.startswith("file://"):
        # Legacy: strip scheme and read directly
        local_path = preview_url[7:]
        with open(local_path, "rb") as fh:
            return fh.read()

    if preview_url.startswith("/api/local-audio/"):
        # Extract filename, resolve safely within demo_audio/
        filename = preview_url[len("/api/local-audio/"):]
        safe = os.path.realpath(os.path.join(_DEMO_AUDIO_DIR, filename))
        if not safe.startswith(os.path.realpath(_DEMO_AUDIO_DIR)):
            raise PermissionError(f"Path traversal blocked: {filename}")
        with open(safe, "rb") as fh:
            return fh.read()

    resp = requests.get(preview_url, timeout=DOWNLOAD_TIMEOUT, stream=True)
    resp.raise_for_status()
    return resp.content


def extract_mfcc_vector(audio_bytes: bytes) -> np.ndarray:
    """
    Given raw audio bytes (MP3/OGG/etc.), return a 1D MFCC feature vector.

    Steps:
      1. Load audio from in-memory buffer via soundfile/librosa
      2. Compute Mel Frequency Cepstral Coefficients (13 coefficients)
      3. Average over time axis → fixed-length 1D vector
    """
    audio_buffer = io.BytesIO(audio_bytes)
    y, sr = librosa.load(audio_buffer, sr=SAMPLE_RATE, mono=True, duration=AUDIO_DURATION)

    mfccs = librosa.feature.mfcc(
        y=y,
        sr=sr,
        n_mfcc=N_MFCC,
        n_fft=N_FFT,
        hop_length=HOP_LENGTH,
        n_mels=N_MELS,
    )
    # Shape: (N_MFCC, time_frames) → mean over time → (N_MFCC,)
    return np.mean(mfccs, axis=1)


def compute_mel_spectrogram(audio_bytes: bytes) -> list[list[float]]:
    """
    Compute a Mel spectrogram (in dB) from raw audio bytes.
    Returns a 2D list suitable for JSON serialization (rows × columns).
    The matrix is transposed so rows = time frames, cols = mel bands.
    """
    audio_buffer = io.BytesIO(audio_bytes)
    y, sr = librosa.load(audio_buffer, sr=SAMPLE_RATE, mono=True, duration=AUDIO_DURATION)

    mel_spec = librosa.feature.melspectrogram(
        y=y,
        sr=sr,
        n_mels=N_MELS,
        n_fft=N_FFT,
        hop_length=HOP_LENGTH,
    )
    # Convert power spectrogram to dB scale
    mel_db = librosa.power_to_db(mel_spec, ref=np.max)

    # Downsample time axis for faster JSON transfer (keep every 4th frame)
    mel_db_downsampled = mel_db[:, ::4]

    # Return as list[list[float]] — shape: (n_mels, time)
    return mel_db_downsampled.tolist()


def rank_by_similarity(target_vector: np.ndarray, candidates: list[dict]) -> list[dict]:
    """
    Given a target MFCC vector and a list of candidate tracks (each with a
    'preview_url'), extract features from each candidate and rank by cosine
    similarity to the target.

    Returns the candidate list augmented with 'similarity_score' and
    'match_percent' fields, sorted descending by similarity.
    """
    results = []

    for track in candidates:
        preview_url = track.get("preview_url")
        if not preview_url:
            continue

        try:
            audio_bytes = download_preview(preview_url)
            candidate_vector = extract_mfcc_vector(audio_bytes)

            # cosine_similarity expects 2D arrays
            score = cosine_similarity(
                target_vector.reshape(1, -1),
                candidate_vector.reshape(1, -1),
            )[0][0]

            # Clamp to [0, 1] (cosine similarity can be slightly negative for
            # very dissimilar tracks; we floor at 0 for UX clarity)
            score = float(max(0.0, score))
            match_percent = round(score * 100, 1)

            results.append({
                **track,
                "similarity_score": score,
                "match_percent": match_percent,
            })

            log.info("  ✓ %s — %.1f%%", track["name"], match_percent)

        except Exception as exc:
            log.warning("Skipping '%s': %s", track.get("name", "?"), exc)
            continue

    results.sort(key=lambda t: t["similarity_score"], reverse=True)
    return results


# ── Routes ─────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    """Serve the SoundSage single-page application."""
    return render_template("index.html", demo_mode=DEMO_MODE)


@app.route("/api/search", methods=["POST"])
def api_search():
    """
    Search for tracks.
    In DEMO_MODE: fuzzy-searches the built-in demo library.
    Otherwise:    queries the Spotify Web API.
    Body: { "query": "string" }
    Returns: { "tracks": [ ... ], "demo_mode": bool }
    """
    body = request.get_json(silent=True) or {}
    query = (body.get("query") or "").strip()

    if not query:
        return jsonify({"error": "query is required"}), 400

    # ── Demo mode path ────────────────────────────────────────────────────────
    if DEMO_MODE:
        tracks = _demo.search_demo_tracks(query, limit=12)
        return jsonify({"tracks": tracks, "demo_mode": True})

    # ── Spotify path ──────────────────────────────────────────────────────────
    try:
        tracks = sp.search_tracks(query, limit=12)
        return jsonify({"tracks": tracks, "demo_mode": False})
    except EnvironmentError as e:
        return jsonify({"error": str(e)}), 503
    except requests.HTTPError as e:
        log.error("Spotify search error: %s", e)
        return jsonify({"error": "Spotify API error. Check credentials."}), 502
    except Exception as e:
        log.exception("Unexpected error in /api/search")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/spectrogram", methods=["POST"])
def api_spectrogram():
    """
    Compute and return a Mel spectrogram for a given preview URL.
    Body: { "preview_url": "string", "track_id": "string" }
    Returns: {
        "spectrogram": [[...], ...],  // 2D array (n_mels × time)
        "track": { ... }
    }
    """
    body = request.get_json(silent=True) or {}
    preview_url = (body.get("preview_url") or "").strip()
    track_id = (body.get("track_id") or "").strip()

    if not preview_url:
        return jsonify({"error": "preview_url is required"}), 400

    try:
        log.info("Computing spectrogram for track %s", track_id)
        audio_bytes = download_preview(preview_url)
        spectrogram = compute_mel_spectrogram(audio_bytes)

        track_data = {}
        if track_id:
            try:
                if DEMO_MODE:
                    track_data = _demo.get_demo_track(track_id) or {}
                else:
                    track_data = sp.get_track(track_id)
            except Exception:
                pass  # Non-critical; spectrogram data is still returned

        return jsonify({
            "spectrogram": spectrogram,
            "track": track_data,
            "n_mels": N_MELS,
            "sample_rate": SAMPLE_RATE,
        })

    except requests.HTTPError as e:
        return jsonify({"error": f"Failed to download preview: {e}"}), 502
    except Exception as e:
        log.exception("Error computing spectrogram")
        return jsonify({"error": str(e)}), 500


@app.route("/api/recommend", methods=["POST"])
def api_recommend():
    """
    Generate content-based recommendations for a target track.

    Pipeline:
      1. Resolve target track + preview URL (demo library or Spotify)
      2. Extract 13-MFCC feature vector from the target audio
      3. Resolve candidate pool (rest of demo library or Spotify recommendations)
      4. Extract MFCC vectors for each candidate with a preview URL
      5. Rank all candidates by cosine similarity to target
      6. Return sorted results with match_percent scores

    Body: { "track_id": "string" }
    Returns: {
        "target_track": { ... },
        "recommendations": [ { ...track, similarity_score, match_percent }, ... ],
        "demo_mode": bool
    }
    """
    body = request.get_json(silent=True) or {}
    track_id = (body.get("track_id") or "").strip()

    if not track_id:
        return jsonify({"error": "track_id is required"}), 400

    try:
        # ── Step 1 — Resolve target track ─────────────────────────────────────
        if DEMO_MODE:
            log.info("[DEMO] Fetching target track: %s", track_id)
            target_track = _demo.get_demo_track(track_id)
            if not target_track:
                return jsonify({"error": f"Track '{track_id}' not found in demo library"}), 404
        else:
            log.info("Fetching target track: %s", track_id)
            target_track = sp.get_track(track_id)

        target_preview_url = target_track.get("preview_url")
        if not target_preview_url:
            return jsonify({
                "error": (
                    "This track has no audio preview. "
                    "In demo mode, add your own MP3s to the demo_audio/ folder."
                    if DEMO_MODE else
                    "This track doesn't have a 30-second preview available on Spotify. "
                    "Please try another track."
                )
            }), 422

        # ── Step 2 — Extract target MFCC vector ───────────────────────────────
        log.info("Downloading & processing target preview…")
        target_audio = download_preview(target_preview_url)
        target_vector = extract_mfcc_vector(target_audio)

        # ── Step 3 — Resolve candidate pool ───────────────────────────────────
        if DEMO_MODE:
            log.info("[DEMO] Loading demo candidate tracks…")
            candidates = _demo.get_demo_candidates(track_id, limit=15)
        else:
            log.info("Fetching candidate tracks from Spotify…")
            candidates = sp.get_candidate_tracks(track_id, limit=20)

        if not candidates:
            return jsonify({
                "target_track": target_track,
                "recommendations": [],
                "demo_mode": DEMO_MODE,
                "message": (
                    "No candidate tracks found. Add MP3s to demo_audio/ for more variety."
                    if DEMO_MODE else
                    "No previewable candidate tracks found for comparison."
                ),
            })

        # ── Steps 4 & 5 — Extract features and rank ───────────────────────────
        log.info("Ranking %d candidates by MFCC cosine similarity…", len(candidates))
        ranked = rank_by_similarity(target_vector, candidates)

        return jsonify({
            "target_track": target_track,
            "recommendations": ranked,
            "processed_count": len(candidates),
            "demo_mode": DEMO_MODE,
        })

    except EnvironmentError as e:
        return jsonify({"error": str(e)}), 503
    except requests.HTTPError as e:
        log.error("Spotify/network error: %s", e)
        return jsonify({"error": "Network error fetching audio. Check your connection."}), 502
    except Exception as e:
        log.exception("Error in /api/recommend")
        return jsonify({"error": str(e)}), 500


# ── Local Audio File Server ────────────────────────────────────────────────────
@app.route("/api/local-audio/<path:filename>")
def serve_local_audio(filename):
    """
    Serve audio files from the demo_audio/ directory.
    This allows the browser to load local MP3/WAV/OGG files without
    hitting file:// restrictions. Path traversal is blocked.
    """
    safe = os.path.realpath(os.path.join(_DEMO_AUDIO_DIR, filename))
    demo_dir = os.path.realpath(_DEMO_AUDIO_DIR)

    # Security: reject any path that escapes demo_audio/
    if not safe.startswith(demo_dir + os.sep) and safe != demo_dir:
        return jsonify({"error": "Access denied"}), 403

    if not os.path.isfile(safe):
        return jsonify({"error": "Audio file not found"}), 404

    return send_file(safe)


# ── Audio Stream Proxy ───────────────────────────────────────────────────────────
@app.route("/api/stream")
def api_stream():
    """
    Audio streaming proxy — fetches a remote audio URL server-side and streams
    the bytes back to the browser, bypassing browser CORS restrictions.

    Query params:
      url=<encoded remote audio URL>

    Security: only whitelisted audio CDN domains are accepted.
    """
    url = request.args.get("url", "").strip()
    if not url:
        return jsonify({"error": "url parameter required"}), 400

    # ── Domain whitelist ─────────────────────────────────────────────────────────
    ALLOWED = {
        "www.bensound.com", "bensound.com",
        "p.scdn.co",                      # Spotify preview CDN
        "audio-ssl.itunes.apple.com",
        "incompetech.com", "www.incompetech.com",
        "files.freemusicarchive.org",
        "archive.org", "www.archive.org",
    }

    parsed = urlparse(url)
    host = parsed.netloc.lower()
    if not parsed.scheme.startswith("http"):
        return jsonify({"error": "Only http/https URLs supported"}), 400
    if not any(host == h or host.endswith("." + h) for h in ALLOWED):
        log.warning("Stream proxy blocked untrusted host: %s", host)
        return jsonify({"error": f"Audio source not in whitelist: {host}"}), 403

    try:
        upstream = requests.get(
            url,
            timeout=DOWNLOAD_TIMEOUT,
            stream=True,
            headers={
                # Some CDNs require a browser-like User-Agent
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/126.0.0.0 Safari/537.36"
                ),
                "Accept": "audio/mpeg, audio/*;q=0.9, */*;q=0.8",
                "Referer": f"{parsed.scheme}://{parsed.netloc}/",
            },
        )
        upstream.raise_for_status()

        content_type   = upstream.headers.get("Content-Type", "audio/mpeg")
        content_length = upstream.headers.get("Content-Length")

        resp_headers = {
            "Content-Type":               content_type,
            "Accept-Ranges":              "none",
            "Cache-Control":              "public, max-age=3600",
            "Access-Control-Allow-Origin": "*",
        }
        if content_length:
            resp_headers["Content-Length"] = content_length

        def _stream():
            try:
                for chunk in upstream.iter_content(chunk_size=8192):
                    if chunk:
                        yield chunk
            finally:
                upstream.close()

        return Response(stream_with_context(_stream()), headers=resp_headers)

    except requests.HTTPError as e:
        log.warning("Stream proxy HTTP error for %s: %s", url, e)
        return jsonify({"error": f"Could not fetch audio: {e}"}), 502
    except Exception as e:
        log.exception("Stream proxy failed")
        return jsonify({"error": str(e)}), 500


# ── Dev Server ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)

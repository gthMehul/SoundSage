"""
spotify_client.py
─────────────────
Helper module for all Spotify Web API interactions.
Handles OAuth 2.0 Client Credentials flow with automatic token caching/refresh,
and exposes clean methods for search, track lookup, and recommendation fetching.
"""

import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

# ── Constants ─────────────────────────────────────────────────────────────────
SPOTIFY_AUTH_URL = "https://accounts.spotify.com/api/token"
SPOTIFY_BASE_URL = "https://api.spotify.com/v1"

# ── Token cache (module-level, persists per Flask process) ────────────────────
_token_cache: dict = {
    "access_token": None,
    "expires_at": 0,
}


# ── Authentication ─────────────────────────────────────────────────────────────
def get_access_token() -> str:
    """
    Returns a valid Spotify access token using the Client Credentials flow.
    Automatically refreshes the token when it is about to expire.
    """
    global _token_cache

    # Return cached token if still valid (with 60-second buffer)
    if _token_cache["access_token"] and time.time() < _token_cache["expires_at"] - 60:
        return _token_cache["access_token"]

    client_id = os.environ.get("SPOTIFY_CLIENT_ID", "")
    client_secret = os.environ.get("SPOTIFY_CLIENT_SECRET", "")

    if not client_id or not client_secret:
        raise EnvironmentError(
            "SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET must be set in your .env file."
        )

    response = requests.post(
        SPOTIFY_AUTH_URL,
        data={"grant_type": "client_credentials"},
        auth=(client_id, client_secret),
        timeout=10,
    )
    response.raise_for_status()

    data = response.json()
    _token_cache["access_token"] = data["access_token"]
    _token_cache["expires_at"] = time.time() + data["expires_in"]

    return _token_cache["access_token"]


def _auth_headers() -> dict:
    """Returns HTTP headers with a valid Bearer token."""
    return {"Authorization": f"Bearer {get_access_token()}"}


# ── API Methods ────────────────────────────────────────────────────────────────
def search_tracks(query: str, limit: int = 12) -> list[dict]:
    """
    Search Spotify for tracks matching the given query string.

    Returns a list of simplified track objects:
      { id, name, artists, album, album_art, preview_url, external_url }
    """
    if not query.strip():
        return []

    response = requests.get(
        f"{SPOTIFY_BASE_URL}/search",
        headers=_auth_headers(),
        params={"q": query, "type": "track", "limit": limit, "market": "US"},
        timeout=10,
    )
    response.raise_for_status()

    items = response.json().get("tracks", {}).get("items", [])
    return [_simplify_track(t) for t in items if t]


def get_track(track_id: str) -> dict:
    """
    Fetch metadata for a single Spotify track by ID.
    Returns a simplified track object.
    """
    response = requests.get(
        f"{SPOTIFY_BASE_URL}/tracks/{track_id}",
        headers=_auth_headers(),
        params={"market": "US"},
        timeout=10,
    )
    response.raise_for_status()
    return _simplify_track(response.json())


def get_candidate_tracks(seed_track_id: str, limit: int = 20) -> list[dict]:
    """
    Fetch candidate tracks for similarity comparison using Spotify's
    recommendations endpoint seeded with the given track ID.

    Returns a list of simplified track objects that have preview URLs.
    """
    response = requests.get(
        f"{SPOTIFY_BASE_URL}/recommendations",
        headers=_auth_headers(),
        params={
            "seed_tracks": seed_track_id,
            "limit": limit,
            "market": "US",
        },
        timeout=10,
    )
    response.raise_for_status()

    tracks = response.json().get("tracks", [])
    # Only return tracks that have a 30-second preview URL for audio processing
    return [_simplify_track(t) for t in tracks if t and t.get("preview_url")]


# ── Private Helpers ────────────────────────────────────────────────────────────
def _simplify_track(track: dict) -> dict:
    """
    Reduce a raw Spotify track object to the fields SoundSage needs.
    Safely handles missing fields with defaults.
    """
    artists = track.get("artists") or []
    artist_names = ", ".join(a.get("name", "") for a in artists)

    album = track.get("album") or {}
    images = album.get("images") or []
    # Prefer medium image (index 1), fall back to first available
    album_art = ""
    if len(images) > 1:
        album_art = images[1].get("url", "")
    elif images:
        album_art = images[0].get("url", "")

    external_urls = track.get("external_urls") or {}

    return {
        "id": track.get("id", ""),
        "name": track.get("name", "Unknown Track"),
        "artists": artist_names or "Unknown Artist",
        "album": album.get("name", "Unknown Album"),
        "album_art": album_art,
        "preview_url": track.get("preview_url"),  # May be None
        "external_url": external_urls.get("spotify", ""),
        "duration_ms": track.get("duration_ms", 0),
        "popularity": track.get("popularity", 0),
    }

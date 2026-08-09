/**
 * script.js — SoundSage Frontend Logic
 * ──────────────────────────────────────
 * Handles:
 *  - Debounced track search via Fetch API
 *  - Track selection & spectrogram heatmap rendering (Canvas API)
 *  - Recommendation request + animated result cards
 *  - Audio playback with play/pause/seek + waveform animation
 *  - Toast notification system
 *  - Loading / skeleton states
 */

'use strict';

/* ── State ────────────────────────────────────────────────────────────────── */
const state = {
  selectedTrack: null,
  isSearching: false,
  isAnalyzing: false,
  searchDebounceTimer: null,
};

/* ── Audio Player ─────────────────────────────────────────────────────────── */
const player = {
  audio: new Audio(),
  currentTrackId: null,
  seekingManually: false,

  /** Play a track preview. Calling with the same ID toggles pause. */
  play(trackId, url) {
    if (!url) {
      showToast('No Preview', 'This track has no audio preview.', 'warning', 3000);
      return;
    }

    // Toggle pause if same track
    if (this.currentTrackId === trackId) {
      if (this.audio.paused) { this._doPlay(); }
      else                   { this.audio.pause(); }
      return;
    }

    // Switch to new track
    this._clearActive();
    this.currentTrackId = trackId;
    this.audio.src = url;
    this.audio.load();
    this._doPlay();
  },

  stop() {
    this.audio.pause();
    this.audio.currentTime = 0;
    this._clearActive();
    this.currentTrackId = null;
  },

  _doPlay() {
    const promise = this.audio.play();
    if (promise !== undefined) {
      promise.catch(err => {
        console.warn('Playback error:', err);
        showToast('Playback Failed', 'Could not stream this preview. Try another track.', 'warning');
        this._clearActive();
      });
    }
  },

  /** Remove playing state from all UI elements */
  _clearActive() {
    document.querySelectorAll('.track-card.is-playing').forEach(c => c.classList.remove('is-playing'));
    document.querySelectorAll('.play-icon').forEach(i => { i.textContent = '▶'; });
    this._setMiniPlayer(false, 0, 0);
  },

  /** Update mini-player bar progress + button icon */
  _setMiniPlayer(playing, currentTime, duration) {
    const btn      = document.getElementById('mini-play-btn');
    const fill     = document.getElementById('mini-progress-fill');
    const seek     = document.getElementById('mini-seek');
    const timeEl   = document.getElementById('mini-time');
    const miniWrap = document.getElementById('mini-player');

    if (!btn) return;
    btn.textContent = playing ? '⏸' : '▶';

    const pct = duration > 0 ? (currentTime / duration) * 100 : 0;
    if (fill) fill.style.width = `${pct}%`;
    if (seek && !this.seekingManually) seek.value = pct;

    const fmt = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
    if (timeEl) timeEl.textContent = duration ? `${fmt(currentTime)} / ${fmt(duration)}` : '0:00';
    if (miniWrap) miniWrap.classList.toggle('is-playing', playing);
  },
};

/* Wire up audio events */
player.audio.addEventListener('play', () => {
  const card = document.getElementById(`track-card-${player.currentTrackId}`);
  if (card) {
    card.classList.add('is-playing');
    const icon = card.querySelector('.play-icon');
    if (icon) icon.textContent = '⏸';
  }
  player._setMiniPlayer(true, player.audio.currentTime, player.audio.duration || 0);
});

player.audio.addEventListener('pause', () => {
  const card = document.getElementById(`track-card-${player.currentTrackId}`);
  if (card) {
    card.classList.remove('is-playing');
    const icon = card.querySelector('.play-icon');
    if (icon) icon.textContent = '▶';
  }
  player._setMiniPlayer(false, player.audio.currentTime, player.audio.duration || 0);
});

player.audio.addEventListener('timeupdate', () => {
  if (!player.seekingManually) {
    player._setMiniPlayer(!player.audio.paused, player.audio.currentTime, player.audio.duration || 0);
  }
});

player.audio.addEventListener('ended', () => {
  player._clearActive();
});

player.audio.addEventListener('error', () => {
  player._clearActive();
  showToast('Stream Error', 'Could not load audio. URL may be unavailable.', 'warning');
});

/* ── DOM References ───────────────────────────────────────────────────────── */
const dom = {
  searchInput:          document.getElementById('search-input'),
  searchBtn:            document.getElementById('search-btn'),
  searchResultsSection: document.getElementById('search-results-section'),
  tracksGrid:           document.getElementById('tracks-grid'),
  trackCount:           document.getElementById('track-count'),

  activeTrackSection:   document.getElementById('active-track-section'),
  activeAlbumArt:       document.getElementById('active-album-art'),
  activeTrackName:      document.getElementById('active-track-name'),
  activeArtistName:     document.getElementById('active-artist-name'),
  activeAlbum:          document.getElementById('active-album'),
  activePopularity:     document.getElementById('active-popularity'),
  activePreviewStatus:  document.getElementById('active-preview-status'),
  analyzeBtn:           document.getElementById('analyze-btn'),

  spectrogramSection:   document.getElementById('spectrogram-section'),
  spectrogramCanvas:    document.getElementById('spectrogram-canvas'),
  specSampleRate:       document.getElementById('spec-sample-rate'),
  specNMels:            document.getElementById('spec-n-mels'),

  recommendationsSection: document.getElementById('recommendations-section'),
  recList:              document.getElementById('rec-list'),
  recCount:             document.getElementById('rec-count'),

  processingBanner:     document.getElementById('processing-banner'),
  processingText:       document.getElementById('processing-text'),
  toastContainer:       document.getElementById('toast-container'),
};

/* ── Utility Functions ────────────────────────────────────────────────────── */

/** Debounce: delay fn execution until after `wait` ms of silence */
function debounce(fn, wait) {
  return (...args) => {
    clearTimeout(state.searchDebounceTimer);
    state.searchDebounceTimer = setTimeout(() => fn(...args), wait);
  };
}

/** Format milliseconds to M:SS */
function formatDuration(ms) {
  if (!ms) return '—';
  const s = Math.floor(ms / 1000);
  const min = Math.floor(s / 60);
  const sec = String(s % 60).padStart(2, '0');
  return `${min}:${sec}`;
}

/** Clamp a number between min and max */
function clamp(val, min, max) { return Math.max(min, Math.min(max, val)); }

/**
 * toStreamUrl — rewrites remote audio URLs to go through the Flask proxy.
 * This bypasses browser CORS restrictions on third-party audio CDNs.
 * Local file:// paths (from demo_audio/) are returned unchanged.
 */
function toStreamUrl(url) {
  if (!url) return url;
  // Local files and already-proxied paths need no wrapping
  if (url.startsWith('file://') || url.startsWith('/') || url.startsWith('blob:')) return url;
  return `/api/stream?url=${encodeURIComponent(url)}`;
}

/* ── Toast System ─────────────────────────────────────────────────────────── */
const TOAST_ICONS = {
  success: '✅',
  error:   '❌',
  warning: '⚠️',
  info:    '💡',
};

/**
 * Show a toast notification.
 * @param {string} title   - Bold heading
 * @param {string} message - Detail text
 * @param {'success'|'error'|'warning'|'info'} type
 * @param {number} duration - Auto-dismiss in ms (default 4500)
 */
function showToast(title, message = '', type = 'info', duration = 4500) {
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `
    <span class="toast-icon">${TOAST_ICONS[type] || 'ℹ️'}</span>
    <div class="toast-body">
      <div class="toast-title">${title}</div>
      ${message ? `<div class="toast-msg">${message}</div>` : ''}
    </div>
  `;
  dom.toastContainer.appendChild(toast);

  setTimeout(() => {
    toast.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(100%)';
    setTimeout(() => toast.remove(), 320);
  }, duration);
}

/* ── Skeleton Loaders ─────────────────────────────────────────────────────── */
function showSearchSkeletons(count = 6) {
  dom.tracksGrid.innerHTML = Array(count).fill(0).map(() => `
    <div class="skeleton-track-card">
      <div class="skeleton skeleton-art"></div>
      <div class="skeleton-info">
        <div class="skeleton skeleton-line" style="width:80%"></div>
        <div class="skeleton skeleton-line short"></div>
      </div>
    </div>
  `).join('');
}

function showRecSkeletons(count = 5) {
  dom.recList.innerHTML = Array(count).fill(0).map(() =>
    `<div class="skeleton skeleton-rec"></div>`
  ).join('');
}

/* ── Processing Banner ────────────────────────────────────────────────────── */
function setProcessing(visible, message = 'Analyzing audio features…') {
  dom.processingBanner.classList.toggle('visible', visible);
  if (dom.processingText) dom.processingText.textContent = message;
}

/* ── Search ───────────────────────────────────────────────────────────────── */
async function searchTracks(query) {
  if (!query.trim()) {
    dom.searchResultsSection.hidden = true;
    return;
  }

  state.isSearching = true;
  dom.searchBtn.classList.add('loading');
  dom.searchBtn.disabled = true;

  dom.searchResultsSection.hidden = false;
  showSearchSkeletons(8);

  try {
    const res = await fetch('/api/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query }),
    });

    const data = await res.json();

    if (!res.ok) {
      throw new Error(data.error || 'Search failed');
    }

    renderSearchResults(data.tracks || []);

  } catch (err) {
    showToast('Search Failed', err.message, 'error');
    dom.tracksGrid.innerHTML = `
      <div class="empty-state" style="grid-column:1/-1">
        <span class="empty-icon">🔍</span>
        <div class="empty-title">Search Error</div>
        <div class="empty-sub">${err.message}</div>
      </div>`;
  } finally {
    state.isSearching = false;
    dom.searchBtn.classList.remove('loading');
    dom.searchBtn.disabled = false;
  }
}

function renderSearchResults(tracks) {
  if (!tracks.length) {
    dom.tracksGrid.innerHTML = `
      <div class="empty-state" style="grid-column:1/-1">
        <span class="empty-icon">🎵</span>
        <div class="empty-title">No tracks found</div>
        <div class="empty-sub">Try a different search term</div>
      </div>`;
    dom.trackCount.textContent = '';
    return;
  }

  dom.trackCount.textContent = `${tracks.length} tracks`;

  dom.tracksGrid.innerHTML = tracks.map((track, i) => {
    const artHtml = track.album_art
      ? `<img class="track-art" src="${escapeHtml(track.album_art)}" alt="${escapeHtml(track.name)}" loading="lazy">`
      : `<div class="track-art-placeholder">🎵</div>`;

    const noPreview = !track.preview_url
      ? `<span class="track-no-preview">⚡ No preview</span>`
      : '';

    const playOverlay = track.preview_url ? `
      <button class="track-play-overlay"
              id="play-overlay-${escapeHtml(track.id)}"
              aria-label="Play preview of ${escapeHtml(track.name)}"
              onclick="event.stopPropagation(); player.play('${escapeHtml(track.id)}', toStreamUrl('${escapeHtml(track.preview_url)}'))"
              title="Play preview">
        <span class="play-icon">▶</span>
      </button>` : '';

    return `
      <div class="track-card ${state.selectedTrack?.id === track.id ? 'selected' : ''}"
           id="track-card-${escapeHtml(track.id)}"
           style="animation-delay:${i * 0.05}s"
           onclick="selectTrack(${JSON.stringify(JSON.stringify(track))})"
           title="${escapeHtml(track.name)} by ${escapeHtml(track.artists)}">
        <div class="track-art-wrap">
          ${artHtml}
          ${playOverlay}
        </div>
        <div class="track-info">
          <div class="track-name">${escapeHtml(track.name)}</div>
          <div class="track-artist">${escapeHtml(track.artists)}</div>
          ${noPreview}
        </div>
      </div>`;
  }).join('');
}

/* ── Track Selection ──────────────────────────────────────────────────────── */
function selectTrack(trackJson) {
  const track = JSON.parse(trackJson);
  state.selectedTrack = track;

  // Deselect all cards, select this one
  document.querySelectorAll('.track-card').forEach(c => c.classList.remove('selected'));
  const card = document.getElementById(`track-card-${track.id}`);
  if (card) card.classList.add('selected');

  renderActiveTrack(track);

  // Auto-play preview when a track is selected
  if (track.preview_url) {
    player.play(track.id, toStreamUrl(track.preview_url));
  } else {
    player.stop();
  }

  // Auto-fetch spectrogram if preview available
  if (track.preview_url) {
    fetchSpectrogram(track.preview_url, track.id);
  } else {
    dom.spectrogramSection.hidden = true;
  }

  // Reset recommendations
  dom.recommendationsSection.hidden = true;
  dom.recList.innerHTML = '';

  // Scroll to active track section smoothly
  setTimeout(() => {
    dom.activeTrackSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, 100);
}

function renderActiveTrack(track) {
  dom.activeTrackSection.hidden = false;

  // Album art
  if (track.album_art) {
    dom.activeAlbumArt.innerHTML =
      `<img class="active-album-art" src="${escapeHtml(track.album_art)}" alt="${escapeHtml(track.name)}">`;
  } else {
    dom.activeAlbumArt.innerHTML = `<div class="active-art-placeholder">🎵</div>`;
  }

  dom.activeTrackName.textContent = track.name;
  dom.activeArtistName.textContent = track.artists;
  dom.activeAlbum.textContent = track.album;
  dom.activePopularity.textContent = track.popularity ? `${track.popularity}/100` : '—';

  // ── Build mini player HTML ────────────────────────────────────────────────
  const waveBars = Array(12).fill(0).map((_, i) =>
    `<span class="wave-bar" style="animation-delay:${i * 0.08}s"></span>`
  ).join('');

  const miniHtml = track.preview_url ? `
    <div class="mini-player" id="mini-player" role="region" aria-label="Audio preview player">
      <button id="mini-play-btn"
              class="mini-play-btn"
              aria-label="Play or pause preview"
              onclick="player.play('${escapeHtml(track.id)}', toStreamUrl('${escapeHtml(track.preview_url)}'))">&#9654;</button>
      <div class="mini-player-track">
        <div class="mini-progress-wrap">
          <div class="mini-progress-bg">
            <div class="mini-progress-fill" id="mini-progress-fill"></div>
          </div>
          <input type="range" id="mini-seek" class="mini-seek"
                 min="0" max="100" value="0" step="0.1"
                 aria-label="Seek audio position"
                 oninput="player.seekingManually=true"
                 onchange="if(player.audio.duration){player.audio.currentTime=this.value/100*player.audio.duration;}player.seekingManually=false;">
        </div>
        <span id="mini-time" class="mini-time">0:00</span>
      </div>
      <div class="mini-waveform" aria-hidden="true">${waveBars}</div>
    </div>` : `
    <div class="mini-player mini-player--no-preview">
      <span style="color:var(--accent-amber);font-size:0.82rem">⚡ No audio preview available</span>
    </div>`;

  // Inject (replace any existing mini player)
  const existing = document.getElementById('mini-player');
  if (existing) existing.remove();
  dom.analyzeBtn.insertAdjacentHTML('beforebegin', miniHtml);

  if (track.preview_url) {
    dom.activePreviewStatus.innerHTML =
      `<span style="color:var(--accent-green)">✔ Preview available</span>`;
    dom.analyzeBtn.disabled = false;
    dom.analyzeBtn.title = 'Generate audio-based recommendations';
  } else {
    dom.activePreviewStatus.innerHTML =
      `<span style="color:var(--accent-amber)">⚡ No preview — recommendations unavailable</span>`;
    dom.analyzeBtn.disabled = true;
    dom.analyzeBtn.title = 'No audio preview available for this track';
  }
}


/* ── Spectrogram ──────────────────────────────────────────────────────────── */
async function fetchSpectrogram(previewUrl, trackId) {
  dom.spectrogramSection.hidden = false;

  // Clear canvas while loading
  const canvas = dom.spectrogramCanvas;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  try {
    const res = await fetch('/api/spectrogram', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ preview_url: previewUrl, track_id: trackId }),
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Failed to compute spectrogram');

    renderSpectrogramCanvas(data.spectrogram);

    if (data.sample_rate && dom.specSampleRate) {
      dom.specSampleRate.textContent = `${(data.sample_rate / 1000).toFixed(1)} kHz`;
    }
    if (data.n_mels && dom.specNMels) {
      dom.specNMels.textContent = `${data.n_mels} mel bands`;
    }

  } catch (err) {
    // Non-critical — just hide the section
    dom.spectrogramSection.hidden = true;
    console.warn('Spectrogram error:', err.message);
  }
}

/**
 * Render a 2D Mel spectrogram (dB values) as a heatmap on canvas.
 * Color map: dark blue (quiet) → violet → magenta → amber (loud).
 * @param {number[][]} matrix  - Shape: [n_mels][time_frames]
 */
function renderSpectrogramCanvas(matrix) {
  const canvas = dom.spectrogramCanvas;
  const ctx = canvas.getContext('2d');

  if (!matrix || !matrix.length) return;

  const nMels = matrix.length;
  const nFrames = matrix[0].length;

  // Set canvas resolution to match display size
  const displayW = canvas.clientWidth || 800;
  const displayH = canvas.clientHeight || 180;
  canvas.width  = displayW;
  canvas.height = displayH;

  // Find global min/max for normalization
  let minVal = Infinity, maxVal = -Infinity;
  for (let m = 0; m < nMels; m++) {
    for (let t = 0; t < nFrames; t++) {
      const v = matrix[m][t];
      if (v < minVal) minVal = v;
      if (v > maxVal) maxVal = v;
    }
  }
  const range = maxVal - minVal || 1;

  const cellW = displayW / nFrames;
  const cellH = displayH / nMels;

  for (let t = 0; t < nFrames; t++) {
    for (let m = 0; m < nMels; m++) {
      const norm = (matrix[m][t] - minVal) / range; // 0..1
      ctx.fillStyle = dbToColor(norm);
      // Draw from bottom (low freq) to top (high freq)
      ctx.fillRect(
        Math.floor(t * cellW),
        Math.floor((nMels - 1 - m) * cellH),
        Math.ceil(cellW) + 1,
        Math.ceil(cellH) + 1,
      );
    }
  }
}

/**
 * Map a normalized dB value (0..1) to a color.
 * Palette: dark navy → indigo → violet → pink → amber
 */
function dbToColor(t) {
  // Control points: [t_stop, r, g, b]
  const stops = [
    [0.00,   4,   8,  30],   // near-black navy
    [0.20,  20,  10,  80],   // deep indigo
    [0.40,  80,  20, 160],   // violet
    [0.60, 150,  30, 200],   // mid violet
    [0.75, 220,  60, 170],   // magenta-pink
    [0.88, 240, 120,  60],   // orange
    [1.00, 255, 220,  80],   // amber yellow
  ];

  for (let i = 1; i < stops.length; i++) {
    const [t0, r0, g0, b0] = stops[i - 1];
    const [t1, r1, g1, b1] = stops[i];
    if (t <= t1) {
      const f = (t - t0) / (t1 - t0);
      const r = Math.round(r0 + f * (r1 - r0));
      const g = Math.round(g0 + f * (g1 - g0));
      const b = Math.round(b0 + f * (b1 - b0));
      return `rgb(${r},${g},${b})`;
    }
  }
  return 'rgb(255,220,80)';
}

/* ── Recommendations ──────────────────────────────────────────────────────── */
async function fetchRecommendations() {
  if (!state.selectedTrack) return;
  if (!state.selectedTrack.preview_url) {
    showToast('No Preview', 'This track has no audio preview. Try another track.', 'warning');
    return;
  }
  if (state.isAnalyzing) return;

  state.isAnalyzing = true;
  dom.analyzeBtn.disabled = true;
  dom.analyzeBtn.innerHTML = `
    <div class="btn-spinner" style="display:block;width:16px;height:16px;border:2px solid rgba(255,255,255,0.3);border-top-color:#fff;border-radius:50%;animation:spin 0.7s linear infinite"></div>
    Analyzing…`;

  dom.recommendationsSection.hidden = false;
  showRecSkeletons(5);
  setProcessing(true, '🎧 Downloading audio previews & extracting MFCC features…');

  try {
    const res = await fetch('/api/recommend', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ track_id: state.selectedTrack.id }),
    });

    const data = await res.json();

    if (!res.ok) {
      throw new Error(data.error || 'Recommendation failed');
    }

    const recs = data.recommendations || [];
    renderRecommendations(recs, data.processed_count);

    if (recs.length > 0) {
      showToast(
        'Recommendations Ready!',
        `Analyzed ${data.processed_count || recs.length} tracks · Ranked by MFCC cosine similarity`,
        'success',
      );
    } else {
      showToast('No Results', data.message || 'No recommendations found.', 'warning');
    }

  } catch (err) {
    dom.recList.innerHTML = `
      <div class="empty-state">
        <span class="empty-icon">⚠️</span>
        <div class="empty-title">Analysis Failed</div>
        <div class="empty-sub">${escapeHtml(err.message)}</div>
      </div>`;
    showToast('Error', err.message, 'error');
  } finally {
    state.isAnalyzing = false;
    dom.analyzeBtn.disabled = false;
    dom.analyzeBtn.innerHTML = `<span>🔬</span> Find Similar Tracks`;
    setProcessing(false);
  }
}

function renderRecommendations(recs, processedCount) {
  dom.recommendationsSection.hidden = false;

  if (processedCount !== undefined) {
    dom.recCount.textContent = `${recs.length} of ${processedCount} analyzed`;
  }

  if (!recs.length) {
    dom.recList.innerHTML = `
      <div class="empty-state">
        <span class="empty-icon">🎼</span>
        <div class="empty-title">No matches found</div>
        <div class="empty-sub">All candidate tracks lacked previewable audio</div>
      </div>`;
    return;
  }

  dom.recList.innerHTML = recs.map((track, i) => {
    const rank = i + 1;
    const rankClass = rank <= 3 ? `top-${rank}` : '';

    const artHtml = track.album_art
      ? `<img class="rec-art" src="${escapeHtml(track.album_art)}" alt="${escapeHtml(track.name)}" loading="lazy">`
      : `<div class="rec-art-placeholder">🎵</div>`;

    const externalUrl = track.external_url || '#';

    return `
      <a class="rec-card"
         href="${escapeHtml(externalUrl)}"
         target="_blank"
         rel="noopener noreferrer"
         style="animation-delay:${i * 0.06}s"
         id="rec-card-${i}"
         title="Open in Spotify">
        <div class="rec-rank ${rankClass}">${rank}</div>
        ${artHtml}
        <div class="rec-info">
          <div class="rec-name">${escapeHtml(track.name)}</div>
          <div class="rec-artist">${escapeHtml(track.artists)}</div>
          <div class="rec-bar-wrap">
            <div class="rec-bar-bg">
              <div class="rec-bar-fill" id="bar-${i}" style="width:0%"></div>
            </div>
          </div>
        </div>
        <div class="rec-score">
          <span class="rec-percent">${track.match_percent.toFixed(1)}%</span>
          <span class="rec-percent-label">match</span>
        </div>
        <span class="rec-open-btn">↗</span>
      </a>`;
  }).join('');

  // Animate bars after DOM paint
  requestAnimationFrame(() => {
    setTimeout(() => {
      recs.forEach((track, i) => {
        const bar = document.getElementById(`bar-${i}`);
        if (bar) bar.style.width = `${clamp(track.match_percent, 0, 100)}%`;
      });
    }, 100);
  });
}

/* ── Security Helpers ─────────────────────────────────────────────────────── */
function escapeHtml(str) {
  if (str == null) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

/* ── Event Listeners ──────────────────────────────────────────────────────── */
const debouncedSearch = debounce((q) => searchTracks(q), 420);

dom.searchInput.addEventListener('input', (e) => {
  const q = e.target.value.trim();
  if (q.length >= 2) {
    debouncedSearch(q);
  } else if (!q) {
    dom.searchResultsSection.hidden = true;
  }
});

dom.searchInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    clearTimeout(state.searchDebounceTimer);
    searchTracks(dom.searchInput.value.trim());
  }
});

dom.searchBtn.addEventListener('click', () => {
  searchTracks(dom.searchInput.value.trim());
});

dom.analyzeBtn.addEventListener('click', fetchRecommendations);

// Space bar = play/pause current track (when not typing in search)
document.addEventListener('keydown', (e) => {
  if (e.code === 'Space' && e.target !== dom.searchInput) {
    e.preventDefault();
    if (player.currentTrackId && state.selectedTrack?.preview_url) {
      player.play(player.currentTrackId, state.selectedTrack.preview_url);
    }
  }
});

// Resize spectrogram canvas on window resize
window.addEventListener('resize', () => {
  if (state.selectedTrack?.preview_url && !dom.spectrogramSection.hidden) {
    // Re-fetch will be triggered by the user; just clear old canvas
    const ctx = dom.spectrogramCanvas.getContext('2d');
    ctx.clearRect(0, 0, dom.spectrogramCanvas.width, dom.spectrogramCanvas.height);
  }
});

/* ── Init ─────────────────────────────────────────────────────────────────── */
(function init() {
  dom.searchResultsSection.hidden = true;
  dom.activeTrackSection.hidden = true;
  dom.spectrogramSection.hidden = true;
  dom.recommendationsSection.hidden = true;

  // Focus search on load
  setTimeout(() => dom.searchInput.focus(), 300);

  showToast(
    'Welcome to SoundSage 🎵',
    'Search for any song to discover audio-similar tracks via MFCC analysis.',
    'info',
    5000,
  );
})();

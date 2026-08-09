# SoundSage 🎵

> **Content-based music recommendation engine** powered by Mel Spectrogram analysis, MFCC feature extraction, and Cosine Similarity — connecting you to music that genuinely *sounds* similar, not just shares genres.

[![Live Demo](https://img.shields.io/badge/Live%20Demo-SoundSage-7c3aed?style=for-the-badge&logo=render&logoColor=white)](https://soundsage.onrender.com)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Framework-Flask-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)

> 🚀 **[Try SoundSage Live Demo](https://soundsage.onrender.com)** — Explore Mel Spectrogram analysis & audio-similarity recommendations live in your browser!

---

## ✨ Key Features

- **🎧 Audio Signal Processing**: Converts audio into 128-band Mel Spectrograms and extracts 13 Mel-Frequency Cepstral Coefficients (MFCCs).
- **📐 Timbral Vector Similarity**: Ranks candidate tracks using Scikit-Learn Cosine Similarity on aggregated 1D timbral feature vectors.
- **📊 Real-time Heatmap Visualizer**: Renders interactive log-scale dB Mel Spectrograms directly in the web UI using HTML5 Canvas.
- **🔊 Built-In Audio Player & Waveform**: Integrated player with play/pause controls, interactive seekbar, and animated equalizer waveform.
- **🎭 Dual Mode Execution**:
  - **Spotify Mode**: Connects to the Spotify Web API for full search and candidates.
  - **Demo Mode**: Runs standalone without any API credentials using built-in CC-licensed tracks or your own local MP3s!
- **🌐 Audio Streaming Proxy**: Features a server-side proxy (`/api/stream`) and local static audio router (`/api/local-audio`) to bypass browser CORS restrictions.

---

## 🖼️ How It Works

```
User searches song (or browses Demo Library)
       ↓
Backend loads track metadata
       ↓
User selects a track & hits Play / Analyze
       ↓
Librosa downloads preview / reads local MP3 → computes Mel Spectrogram → extracts 13 MFCCs → 1D feature vector
       ↓
Candidates retrieved (Spotify API or Demo Library)
       ↓
Librosa processes candidate audio streams → 13-MFCC feature vectors
       ↓
Scikit-Learn cosine_similarity() → ranked list (% match score)
       ↓
Frontend renders Mel Spectrogram heatmap + sorted recommendation cards
```

---

## ⚙️ Tech Stack

| Layer         | Technology |
|---------------|------------|
| **Backend**       | Python 3.10+, Flask 2.x |
| **Audio DSP**     | Librosa 0.10, NumPy |
| **ML / Math**     | Scikit-Learn (Cosine Similarity) |
| **API Layer**     | Spotify Web API (OAuth 2.0 Client Credentials) |
| **HTTP / Proxy**  | Requests, Flask Streaming Proxy, python-dotenv |
| **Frontend**      | HTML5, Vanilla CSS (Glassmorphism), Vanilla JS |
| **Audio & Viz**   | HTML5 Web Audio API, Canvas API (Mel Spectrogram renderer) |

---

## 🚀 Quick Start

### 1. Clone / Navigate to Project

```powershell
cd SoundSage
```

### 2. Create a Virtual Environment

```powershell
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
```

### 3. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure Environment (`.env`)

Copy the example environment template:

```powershell
copy .env.example .env
```

#### Option A: Demo Mode (No API Key Required 🎭)
Set `DEMO_MODE=true` in your `.env` file:
```env
DEMO_MODE=true
```
- Works immediately with 20 built-in high-quality tracks.
- Drop your own `.mp3`, `.wav`, or `.flac` files into the [`demo_audio/`](demo_audio/) folder to analyze your local music library!

#### Option B: Full Spotify Mode 🟢
Set `DEMO_MODE=false` and provide your Spotify Developer credentials:
1. Create an app at [Spotify Developer Dashboard](https://developer.spotify.com/dashboard).
2. Add your credentials to `.env`:
```env
DEMO_MODE=false
SPOTIFY_CLIENT_ID=your_actual_client_id_here
SPOTIFY_CLIENT_SECRET=your_actual_client_secret_here
```

### 5. Run the Application

```powershell
python app.py
```

Open **[http://localhost:5000](http://localhost:5000)** in your browser!

---

## 📁 Project Structure

```
SoundSage/
├── app.py               # Flask backend — routes, audio pipeline, CORS proxy & similarity
├── spotify_client.py    # Spotify API client (OAuth, metadata search, recommendations)
├── demo_data.py         # Demo mode handler & local demo_audio/ file scanner
├── requirements.txt     # Python dependencies
├── .env.example         # Environment template (Demo Mode & Spotify credentials)
├── .env                 # Local secrets & app configuration (ignored by Git)
├── demo_audio/          # Directory to place custom local audio files (.mp3, .wav, etc.)
│   └── README.md        # Instructions for local audio file naming
├── templates/
│   └── index.html       # Single-page Glassmorphism web application
└── static/
    ├── style.css        # Responsive glassmorphism UI & animations
    └── script.js        # Frontend controller, Audio player & Canvas spectrogram heatmap
```

---

## 🔬 Audio Processing Deep-Dive

### Mel Spectrogram
A Mel Spectrogram converts raw audio waveforms into a 2D matrix:
- **X-axis**: Time frames (STFT with `n_fft=2048`, `hop_length=512`).
- **Y-axis**: Frequency bins mapped to the **Mel scale** (perceptually matched to human hearing).
- **Values**: Power in dB (`librosa.power_to_db`).

SoundSage renders this as an interactive heatmap on an HTML5 Canvas using a custom color gradient palette.

### MFCC Feature Extraction
**Mel-Frequency Cepstral Coefficients (MFCCs)** capture the *timbral texture* and *acoustic fingerprint*:
1. Computes **13 coefficients** per time frame.
2. Applies **mean pooling** across time (`np.mean(mfccs, axis=1)`) to yield a fixed-length 1D feature vector.

### Cosine Similarity Ranking
Given target vector $\mathbf{A}$ and candidate vector $\mathbf{B}$:

$$\text{Similarity} = \frac{\mathbf{A} \cdot \mathbf{B}}{\|\mathbf{A}\| \|\mathbf{B}\|}$$

Scores are mapped to a percentage match score ($0.0\%$ to $100.0\%$) and sorted descending.

---

## 🌐 API Reference

- `POST /api/search` — Search tracks (Spotify Web API or Demo library).
- `POST /api/spectrogram` — Compute Mel Spectrogram matrix for a preview URL or local track.
- `POST /api/recommend` — Run complete MFCC feature extraction & cosine similarity ranking.
- `GET /api/stream?url=<URL>` — Server-side streaming proxy to bypass browser CORS blocks on remote audio CDNs.
- `GET /api/local-audio/<filename>` — Secure static audio server for files in `demo_audio/`.

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

*Made with ♥ using Python, Librosa, Flask, and Scikit-Learn.*

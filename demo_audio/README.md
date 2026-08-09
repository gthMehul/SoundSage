# demo_audio/ — Add Your Own Tracks Here

Place any audio files in this folder to use them in SoundSage Demo Mode.

## Supported formats
- `.mp3`
- `.wav`
- `.ogg`
- `.flac`
- `.m4a`

## Naming convention (optional but recommended)
```
Artist - Track Title.mp3
```
Examples:
```
Pink Floyd - Comfortably Numb.mp3
Miles Davis - So What.flac
Daft Punk - Get Lucky.mp3
```
If the filename doesn't contain ` - `, the whole filename becomes the track title and the artist will show as "Unknown Artist".

## How it works
1. Drop files here
2. Restart `python app.py`
3. SoundSage auto-detects them and lists them first in search results
4. Local files are processed faster than remote URLs (no download needed)

## Note
Local files take priority over the built-in 20-track Bensound library.
Both sets are combined into a single searchable pool.

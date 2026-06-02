# MusicMute — macOS Edition

Remove background music from any audio playing on your Mac. Only hear vocals and speech — no music.

Built with AI ([Demucs](https://github.com/facebookresearch/demucs) by Facebook Research). Optimized for Apple Silicon (Mac Mini M2, M1, etc.).

## What It Does

```
Any App (YouTube, Spotify, Browser, etc.)
        │
        ▼
   BlackHole (routes all Mac audio)
        │
        ▼
   MusicMute (AI removes music, keeps vocals)
        │
        ▼
   Your Speakers / Headphones (vocals only)
```

---

## Complete Setup Guide (Beginner Friendly)

### Step 1 — Install Homebrew (skip if already installed)

Homebrew is a package manager for macOS. Open **Terminal** (search for it in Spotlight with `Cmd + Space`) and paste:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Follow the on-screen instructions. You may be asked for your Mac password (type it and press Enter — it won't show on screen, that's normal).

### Step 2 — Install Python 3

Check if you already have Python 3:

```bash
python3 --version
```

If it shows `Python 3.11` or higher, skip to Step 3. Otherwise:

```bash
brew install python@3.12
```

### Step 3 — Install BlackHole (virtual audio device)

BlackHole is a free tool that lets MusicMute capture all audio from your Mac.

```bash
brew install blackhole-2ch
```

**Important — Restart your Mac after installing BlackHole.** This is required for macOS to recognize the new audio device.

After restarting, verify BlackHole is available:
1. Open **System Settings** (click the Apple logo → System Settings)
2. Go to **Sound**
3. Under **Output**, you should see **BlackHole 2ch** in the list

If you don't see it, open Terminal and run:
```bash
sudo killall coreaudiod
```
(Enter your password when asked. This restarts the Mac's audio system.)

### Step 4 — Download MusicMute

Open Terminal and run:

```bash
cd ~/Downloads
git clone https://github.com/YOUR_USERNAME/HaramMuteMac.git
cd HaramMuteMac
```

> Replace `YOUR_USERNAME` with your actual GitHub username.

### Step 5 — Create a Virtual Environment

This keeps MusicMute's dependencies separate from your system Python.

```bash
python3 -m venv .venv
source .venv/bin/activate
```

You should see `(.venv)` at the beginning of your Terminal prompt. This means the virtual environment is active.

> **Note:** Every time you open a new Terminal window to run MusicMute, you need to run `source .venv/bin/activate` first.

### Step 6 — Install Dependencies

```bash
pip install torch torchaudio numpy sounddevice PyQt6 certifi
```

This downloads PyTorch (the AI framework) and other required libraries. It may take a few minutes.

### Step 7 — Run MusicMute

```bash
python -m app.main
```

The app window will appear. The first time you run it, it will download the AI model (~300MB). This only happens once — subsequent launches are fast.

You should see:
- **Input Device: BlackHole 2ch** (if it says "not found", go back to Step 3)
- **Model loaded** message in the log after a minute

---

## How to Use (Everyday Usage)

### Quick Start (after setup is done)

1. **Open Terminal** and run:
   ```bash
   cd ~/Downloads/HaramMuteMac
   source .venv/bin/activate
   python -m app.main
   ```

2. **Set your Mac's audio output to BlackHole:**
   - Click the **Apple logo** → **System Settings** → **Sound** → **Output**
   - Select **BlackHole 2ch**
   - (Or click the volume icon in the menu bar while holding `Option` key to quickly switch)

3. **In the MusicMute app:**
   - Select your **real speakers or headphones** from the "Output Device" dropdown
   - Click **Start Service**

4. **Play any audio** — YouTube, Spotify, Apple Music, browser tabs, anything.

5. **You'll hear only vocals/speech** through your speakers. Background music is removed.

6. **To stop:** Click "Stop Service" in the app, and switch your Mac's output back to your normal speakers.

### Understanding the Window

| Element | What It Does |
|---------|-------------|
| **Input Device** | Where MusicMute reads audio from (always BlackHole) |
| **Output Device** | Where MusicMute sends processed audio (your real speakers) |
| **Block Size** | Audio chunk size. Larger = fewer glitches but more latency |
| **Max Buffer** | How much audio history the AI uses. Larger = better quality |
| **Back Offset** | Latency compensation. Adjust if audio feels off-sync |
| **Processing** | How long the AI takes per chunk (lower is better) |
| **Block time** | How long each chunk of audio is |
| **RT Factor** | Real-time factor. Must be < 1.0 or you'll hear dropouts |

### Performance Tips

| RT Factor | What It Means | What To Do |
|-----------|--------------|------------|
| < 0.7 | ✅ Great — no issues | Nothing |
| 0.7 – 0.9 | ⚠️ Borderline | May have occasional glitches |
| ≥ 1.0 | ❌ Too slow | Increase Block Size to 8192 or 16384 |

---

## Troubleshooting

### "BlackHole 2ch not found" in the app

1. Make sure you installed it: `brew install blackhole-2ch`
2. **Restart your Mac** (this is required after installation)
3. If still not found after restart, run: `sudo killall coreaudiod`
4. Restart the app

### No audio is heard

1. Check macOS **Sound Output** is set to **BlackHole 2ch** (System Settings → Sound)
2. Check the app's **Output Device** is set to your real speakers/headphones
3. Make sure you clicked **Start Service**
4. Check the log console (click "Show/Hide Logs") for errors

### Audio has glitches or dropouts

1. Look at the **RT Factor** in the app
2. If RTF ≥ 1.0, increase **Block Size** (try 8192 or 16384)
3. Close other apps that use a lot of CPU/GPU
4. Try a different output device

### Audio is delayed / out of sync

1. Reduce **Block Size** (try 2048)
2. Reduce **Back Offset** (try 512)
3. Note: some delay is unavoidable with real-time AI processing

### App takes a long time to start

- First run downloads the AI model (~300MB) — this is normal
- Subsequent launches use the cached model and start in seconds
- The download happens in the background while the window is open

### "Start Service" button is grayed out

- The AI model is still loading. Wait for the "Model loaded" message in the logs.

### App crashes or won't open

1. Make sure you activated the virtual environment: `source .venv/bin/activate`
2. Make sure all dependencies are installed: `pip install torch torchaudio numpy sounddevice PyQt6 certifi`
3. Try running from Terminal to see the error: `python -m app.main`

### I can't hear my other apps anymore

- When BlackHole is set as your output, all app audio goes to MusicMute
- MusicMute then plays the processed audio to your selected output device
- If MusicMute is stopped, switch your output back to your normal speakers to hear audio normally

---

## How to Stop Using MusicMute

1. Click **Stop Service** in the app
2. Go to **System Settings → Sound → Output**
3. Select your normal speakers (e.g., "Mac mini Speakers" or "External Headphones")
4. Close the app (right-click the tray icon → Exit, or `Cmd + Q`)

---

## Project Structure

```
HaramMuteMac/
├── app/
│   ├── __init__.py
│   ├── main.py              # The app window and controls
│   ├── audio_worker.py      # AI model and audio processing
│   └── config.py            # Default settings
├── assets/
│   └── tray_icon.png        # Menu bar icon
├── requirements.txt         # Python dependencies
└── README.md                # This file
```

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Language | Python 3 |
| GUI | PyQt6 |
| AI Model | Demucs (htdemucsv4) by Facebook Research |
| GPU Acceleration | MPS (Apple Silicon) |
| Audio | sounddevice + CoreAudio |
| Virtual Audio Device | BlackHole 2ch |

## Credits

Ported from [MusicMute](https://github.com/AhmedGhazale/MusicMute) by AhmedGhazale (Windows version).
macOS port optimized for Apple Silicon with BlackHole integration.

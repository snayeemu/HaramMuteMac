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

## Option A — Download the App (Easiest)

If you just want to use MusicMute without touching Terminal or Python:

### Step 1 — Install BlackHole

BlackHole is a free audio tool that lets MusicMute hear your Mac's audio.

1. Open **Terminal** (press `Cmd + Space`, type "Terminal", press Enter)
2. Paste this command and press Enter:
   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```
   > This installs **Homebrew**, a tool that helps install software on Mac. Follow any on-screen instructions.
3. After Homebrew finishes, paste this and press Enter:
   ```bash
   brew install blackhole-2ch
   ```
4. **Restart your Mac** (click the Apple logo  in the top-left corner → Restart)

After restarting, verify BlackHole is installed:
1. Open **System Settings** (click the Apple logo → System Settings)
2. Click **Sound** in the left sidebar
3. Under **Output**, you should see **BlackHole 2ch** in the list

### Step 2 — Download MusicMute

1. Go to the [Releases](https://github.com/snayeemu/HaramMuteMac/releases) page
2. Click on **MusicMute-macOS-arm64.zip** to download it
3. Once downloaded, double-click the `.zip` file to extract it
4. Drag **MusicMute.app** into your **Applications** folder

### Step 3 — Open the App (Important — Read This!)

**macOS will block the app on your first try.** This is normal — Apple blocks apps that are not from the App Store. Here is how to allow it:

1. **Double-click** `MusicMute.app` to open it
2. A popup will appear saying **"MusicMute" can't be opened because it is from an unidentified developer.** Click **OK**
3. Now open **System Settings** (click the Apple logo → System Settings)
4. Click **Privacy & Security** in the left sidebar
5. Scroll down to the **Security** section
6. You will see a message like: **"MusicMute" was blocked from use because it is not from an identified developer.** Next to it, click **Open Anyway**
7. A new popup will appear — click **Open** to confirm
8. Enter your Mac password if asked

> **You only need to do this once.** After the first time, the app will open normally every time.

### Step 4 — Use It

1. The app appears in your **menu bar** (top-right of screen, near the clock)
2. Click the menu bar icon and select **Show Window**
3. Wait for the **"Model loaded"** message (first launch may take a minute)
4. In the app, select your **speakers or headphones** from the "Output Device" dropdown
5. Open **System Settings → Sound → Output** and select **BlackHole 2ch**
6. Click **Start Service** in the app
7. Play any audio — YouTube, Spotify, anything — you will hear only vocals

> **To stop:** Click "Stop Service" in the app, then switch your Mac's output back to your normal speakers (System Settings → Sound → Output → your speakers).

---

## Option B — Run from Source (For Developers)

### Prerequisites

- **Python 3.11+** (check with `python3 --version`)
- **BlackHole 2ch** (virtual audio device)
- **Git** (check with `git --version`)

### Step 1 — Install Homebrew (skip if already installed)

Open **Terminal** (`Cmd + Space`, type "Terminal", press Enter) and paste:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

### Step 2 — Install Python and BlackHole

```bash
brew install python@3.12 blackhole-2ch
```

**Restart your Mac** after installing BlackHole.

### Step 3 — Clone and set up

```bash
git clone https://github.com/snayeemu/HaramMuteMac.git
cd HaramMuteMac
python3 -m venv .venv
source .venv/bin/activate
pip install torch torchaudio numpy sounddevice PyQt6 certifi
```

### Step 4 — Run

```bash
python -m app.main
```

> **Note:** Every time you open a new Terminal to run MusicMute, run `source .venv/bin/activate` first.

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

### macOS says "can't be opened because it is from an unidentified developer"

This is normal. Apple blocks apps that are not from the App Store. To fix it:

1. Open **System Settings** (click the Apple logo → System Settings)
2. Click **Privacy & Security** in the left sidebar
3. Scroll down to the **Security** section
4. Click **Open Anyway** next to the message about MusicMute being blocked
5. Click **Open** in the popup to confirm
6. Enter your Mac password if asked

**You only need to do this once.** After the first time, the app will open normally.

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

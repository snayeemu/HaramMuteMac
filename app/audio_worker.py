# Enable MPS fallback for unsupported ops on Apple Silicon
import os
os.environ['PYTORCH_ENABLE_MPS_FALLBACK'] = '1'

# Fix SSL certificate verification on macOS
import certifi
os.environ['SSL_CERT_FILE'] = certifi.where()
os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()

import sys
import numpy as np
import torch
from torchaudio.pipelines import HDEMUCS_HIGH_MUSDB_PLUS
from time import time
from PyQt6.QtCore import pyqtSignal, QObject
import sounddevice as sd
import torchaudio.utils.download as ta_download

from app.config import (
    SAMPLE_RATE, CHANNELS, BLOCK_SIZE, MAX_BUFFER_SIZE,
    BACK_OFFSET, MODEL_CACHE_DIR, BLACKHOLE_DEVICE_NAME,
    TARGET_RMS, MAX_GAIN,
    VOCAL_MIX_RATIO, OTHER_MIX_RATIO,
)

# Disable download progress bar (causes PyQt crash)
_original_download = ta_download._download
def _download_no_progress(key, path, progress=False):
    return _original_download(key, path, progress=False)
ta_download._download = _download_no_progress


def find_blackhole_device():
    """Find the BlackHole virtual audio device by name."""
    devices = sd.query_devices()
    for i, d in enumerate(devices):
        if 'blackhole' in d['name'].lower() and d['max_input_channels'] > 0:
            return i, d['name']
    return None, None


class AudioWorker(QObject):
    """Handles model loading and real-time audio stream processing."""

    finished = pyqtSignal()
    log_signal = pyqtSignal(str)
    timing_signal = pyqtSignal(float, float)
    model_loaded = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.stream = None
        self.is_running = False
        self.device = None
        self.model = None
        self.input_device_idx = None
        self.output_device_idx = None

        # Audio config
        self.block_size = BLOCK_SIZE
        self.max_buffer_size = MAX_BUFFER_SIZE
        self.back = BACK_OFFSET
        self.buffer = None

        # Cross-fade state
        self._prev_tail = None
        self.crossfade_size = 512

        # Warm-up state
        self._buffer_fill = 0
        self._warmed_up = False

    def _select_device(self):
        """Select best available device: MPS (Apple Silicon) > CPU."""
        if hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
            self.log_signal.emit("Using MPS (Apple Silicon GPU)")
            return torch.device('mps')
        self.log_signal.emit("MPS not available, using CPU")
        return torch.device('cpu')

    def load_model(self):
        """Load Demucs model on the best available device."""
        self.device = self._select_device()
        torch.hub.set_dir(self.resource_path(MODEL_CACHE_DIR))
        self.log_signal.emit(f"Loading model on {self.device}...")
        self.log_signal.emit("First run downloads ~300MB model weights — please wait.")

        bundle = HDEMUCS_HIGH_MUSDB_PLUS
        self.model = bundle.get_model().to(self.device).eval()

        self.log_signal.emit("Model loaded. You can now start the service.")
        self.model_loaded.emit()

    def _normalize_input(self, chunk):
        """Normalize input to target RMS level for optimal model performance."""
        current_rms = np.sqrt(np.mean(chunk ** 2))
        if current_rms > 0.001:  # don't amplify silence
            gain = TARGET_RMS / current_rms
            gain = min(gain, MAX_GAIN)
            chunk = chunk * gain
        return chunk

    def extract_vocals(self, chunk):
        """Run Demucs inference on audio chunk, return vocals only."""
        # --- Warm-up: fill buffer before producing output ---
        if not self._warmed_up:
            self.buffer = np.concatenate([self.buffer, chunk], axis=0)
            self.buffer = self.buffer[-self.max_buffer_size:, :]
            self._buffer_fill += len(chunk)
            if self._buffer_fill >= self.max_buffer_size * 0.5:
                self._warmed_up = True
                self.log_signal.emit("Buffer warmed up — audio output starting.")
            return np.zeros((len(chunk), CHANNELS), dtype=np.float32)

        # --- Append to rolling buffer ---
        self.buffer = np.concatenate([self.buffer, chunk], axis=0)
        self.buffer = self.buffer[-self.max_buffer_size:, :]

        # --- Normalize input for optimal model performance ---
        normed = self._normalize_input(self.buffer)

        # --- Run inference ---
        x = torch.from_numpy(normed.T).unsqueeze(0).to(self.device)

        with torch.no_grad():
            s = time()
            out = self.model(x)
            e = time()

        processing_ms = (e - s) * 1000
        block_ms = (self.block_size / SAMPLE_RATE) * 1000
        self.timing_signal.emit(processing_ms, block_ms)

        # --- Extract stems ---
        # Demucs output: [drums, bass, other, vocals]
        vocals = out[0][3].cpu().numpy().T.astype(np.float32)
        other = out[0][2].cpu().numpy().T.astype(np.float32)

        # --- Vocal enrichment: mix in some "other" for fuller sound ---
        enriched = vocals * VOCAL_MIX_RATIO + other * OTHER_MIX_RATIO

        # --- Apply back offset for latency compensation ---
        vocals_out = enriched[-self.block_size - self.back: -self.back if self.back > 0 else None, :]

        # --- DC offset removal ---
        vocals_out = vocals_out - np.mean(vocals_out, axis=0)

        # --- Soft limiter (tanh — smooth saturation, no harsh clipping) ---
        vocals_out = np.tanh(vocals_out)

        # --- Cross-fade with previous block to eliminate boundary clicks ---
        if self._prev_tail is not None and vocals_out.shape[0] >= self.crossfade_size:
            fade_in = np.linspace(0, 1, self.crossfade_size, dtype=np.float32)[:, np.newaxis]
            fade_out = 1.0 - fade_in
            vocals_out[:self.crossfade_size] = (
                vocals_out[:self.crossfade_size] * fade_in +
                self._prev_tail * fade_out
            )
        self._prev_tail = vocals_out[-self.crossfade_size:].copy() if vocals_out.shape[0] >= self.crossfade_size else None

        return vocals_out

    def audio_callback(self, indata, outdata, frames, time_info, status):
        """sounddevice duplex stream callback."""
        if status:
            self.log_signal.emit(f"Audio status: {status}")
        try:
            vocals = self.extract_vocals(indata)
            if vocals.shape[0] < frames:
                pad = np.zeros((frames - vocals.shape[0], CHANNELS), dtype=np.float32)
                vocals = np.concatenate([vocals, pad], axis=0)
            else:
                vocals = vocals[:frames]
            outdata[:] = vocals
        except Exception as e:
            self.log_signal.emit(f"Audio callback error: {e}")
            outdata[:] = np.zeros_like(indata)

    def start_stream(self):
        """Start the duplex audio stream (BlackHole input → speakers output)."""
        self.buffer = np.zeros([self.max_buffer_size, CHANNELS]).astype(np.float32)
        self._prev_tail = None
        self._buffer_fill = 0
        self._warmed_up = False

        # Auto-detect BlackHole if not set
        if self.input_device_idx is None:
            idx, name = find_blackhole_device()
            if idx is not None:
                self.input_device_idx = idx
                self.log_signal.emit(f"Found input device: {name}")
            else:
                self.log_signal.emit(
                    f"ERROR: '{BLACKHOLE_DEVICE_NAME}' not found. "
                    f"Install with: brew install blackhole-2ch"
                )
                return

        try:
            self.stream = sd.Stream(
                device=(self.input_device_idx, self.output_device_idx),
                samplerate=SAMPLE_RATE,
                channels=CHANNELS,
                dtype='float32',
                blocksize=self.block_size,
                callback=self.audio_callback,
            )
            self.stream.start()
            self.is_running = True
            self.log_signal.emit("Audio stream started.")
        except Exception as e:
            self.log_signal.emit(f"Start error: {e}")

    def stop_stream(self):
        """Stop the audio stream."""
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.is_running = False
            self.log_signal.emit("Audio stream stopped.")

    def resource_path(self, relative_path):
        """Get absolute path, works for dev and for PyInstaller."""
        try:
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")
        return os.path.join(base_path, relative_path)

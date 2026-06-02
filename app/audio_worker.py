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
    OLA_HOP_SIZE, OLA_WINDOW_SIZE,
    TARGET_RMS, MAX_GAIN,
    WARMUP_FILL_RATIO,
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

        # Overlap-Add state
        self.ola_buffer = np.zeros(OLA_WINDOW_SIZE + OLA_HOP_SIZE, dtype=np.float32)
        self.hanning_window = np.hanning(OLA_WINDOW_SIZE).astype(np.float32)
        self._inference_counter = 0

        # Buffer warm-up state
        self._buffer_fill = 0
        self._warmed_up = False

        # Previous output for DC offset tracking
        self._prev_output = np.zeros((OLA_HOP_SIZE, CHANNELS), dtype=np.float32)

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
        """Run Demucs inference with OLA reconstruction, return vocals only."""
        # --- Warm-up: fill buffer before producing output ---
        if not self._warmed_up:
            self.buffer = np.concatenate([self.buffer, chunk], axis=0)
            self.buffer = self.buffer[-self.max_buffer_size:, :]
            self._buffer_fill += len(chunk)
            if self._buffer_fill >= self.max_buffer_size * WARMUP_FILL_RATIO:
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
        block_ms = (OLA_HOP_SIZE / SAMPLE_RATE) * 1000
        self.timing_signal.emit(processing_ms, block_ms)

        # --- Extract stems ---
        # Demucs output: [drums, bass, other, vocals]
        vocals = out[0][3].cpu().numpy().T.astype(np.float32)
        other = out[0][2].cpu().numpy().T.astype(np.float32)

        # --- Vocal enrichment: mix in some "other" for fuller sound ---
        enriched = vocals * VOCAL_MIX_RATIO + other * OTHER_MIX_RATIO

        # --- Overlap-Add reconstruction ---
        # Take the center of the output (highest quality region)
        center = enriched.shape[0] // 2
        half_win = OLA_WINDOW_SIZE // 2
        start = max(0, center - half_win)
        end = min(enriched.shape[0], center + half_win)
        window_chunk = enriched[start:end]

        # Pad if window is shorter than expected
        if window_chunk.shape[0] < OLA_WINDOW_SIZE:
            pad = np.zeros((OLA_WINDOW_SIZE - window_chunk.shape[0], CHANNELS), dtype=np.float32)
            window_chunk = np.concatenate([pad, window_chunk], axis=0)

        # Apply Hanning window and add to OLA buffer
        self.ola_buffer[:OLA_WINDOW_SIZE] += window_chunk[:OLA_WINDOW_SIZE] * self.hanning_window[:, np.newaxis]

        # Extract output from front of OLA buffer
        output = self.ola_buffer[:OLA_HOP_SIZE].copy()

        # Shift OLA buffer
        self.ola_buffer = np.roll(self.ola_buffer, -OLA_HOP_SIZE, axis=0)
        self.ola_buffer[-OLA_HOP_SIZE:] = 0.0

        # --- DC offset removal ---
        output = output - np.mean(output, axis=0)

        # --- Soft limiter (tanh instead of hard clip) ---
        output = np.tanh(output)

        return output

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
        self.ola_buffer = np.zeros(OLA_WINDOW_SIZE + OLA_HOP_SIZE, dtype=np.float32)
        self._inference_counter = 0
        self._buffer_fill = 0
        self._warmed_up = False
        self._prev_output = np.zeros((OLA_HOP_SIZE, CHANNELS), dtype=np.float32)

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

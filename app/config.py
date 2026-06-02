# Audio configuration — matching original MusicMute defaults
SAMPLE_RATE = 44100
CHANNELS = 2
BLOCK_SIZE = 4048
MAX_BUFFER_SIZE = 16000
BACK_OFFSET = 1024

# BlackHole virtual audio device
BLACKHOLE_DEVICE_NAME = "BlackHole 2ch"

# PyTorch
MODEL_CACHE_DIR = "torch_cache"
TORCH_MODEL_BUNDLE = "HDEMUCS_HIGH_MUSDB_PLUS"

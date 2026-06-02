# Audio configuration
SAMPLE_RATE = 44100
CHANNELS = 2
BLOCK_SIZE = 4048
MAX_BUFFER_SIZE = 88200     # 2.0 seconds (was 0.36s)
BACK_OFFSET = 1024

# Music detection
MUSIC_THRESHOLD = 0.01      # Energy threshold to detect music presence

# BlackHole virtual audio device
BLACKHOLE_DEVICE_NAME = "BlackHole 2ch"

# PyTorch
MODEL_CACHE_DIR = "torch_cache"
TORCH_MODEL_BUNDLE = "HDEMUCS_HIGH_MUSDB_PLUS"

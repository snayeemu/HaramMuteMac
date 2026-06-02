# Audio configuration
SAMPLE_RATE = 44100
CHANNELS = 2
BLOCK_SIZE = 4048
MAX_BUFFER_SIZE = 16000
BACK_OFFSET = 1024

# Overlap-Add reconstruction
OLA_HOP_SIZE = 4096          # Output chunk size (~93ms)
OLA_WINDOW_SIZE = 12288      # Analysis window (3x hop, ~279ms)

# Input normalization
TARGET_RMS = 0.1             # Target input RMS level
MAX_GAIN = 10.0              # Maximum normalization gain

# Buffer warm-up
WARMUP_FILL_RATIO = 0.5      # Start output when buffer is 50% full

# Vocal enrichment
VOCAL_MIX_RATIO = 0.85       # 85% vocals
OTHER_MIX_RATIO = 0.15       # 15% other (reverb, harmonics)

# BlackHole virtual audio device
BLACKHOLE_DEVICE_NAME = "BlackHole 2ch"

# PyTorch
MODEL_CACHE_DIR = "torch_cache"
TORCH_MODEL_BUNDLE = "HDEMUCS_HIGH_MUSDB_PLUS"

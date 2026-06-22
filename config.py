import os
from dotenv import load_dotenv

load_dotenv()

# Basic Config
HISTORY_FILE = ".folder_manager_history.json"

# Default API Config
DEFAULT_LM_STUDIO_URL = os.getenv("LM_STUDIO_URL", "http://127.0.0.1:1234/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "local-model") 

# Limits and Sizes
# Batch size is not used heavily anymore since we process item by item, but keep if needed
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "15"))

# Max File size to read content or process vision (in MB)
DEFAULT_MAX_FILE_SIZE_MB = 10

# Max characters to read from a text/pdf/excel file to prevent prompt overflow
MAX_CHARS_TO_READ = 3000

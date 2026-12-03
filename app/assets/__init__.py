"""Assets module for PHOENIX Converter"""

import os

# Assets directory
ASSETS_DIR = os.path.dirname(__file__)

# Create icons directory if it doesn't exist
ICONS_DIR = os.path.join(ASSETS_DIR, 'icons')
try:
    os.makedirs(ICONS_DIR, exist_ok=True)
except OSError:  # read-only install (packaged build)
    pass

"""
PHOENIX Converter - Professional Multimedia Conversion Application
Version: 2.0.0
"""

__version__ = "2.0.0"
__author__ = "Phoenix Development Team"
__license__ = "MIT"

import os
import sys

# Ensure app directory is in path
APP_DIR = os.path.dirname(os.path.abspath(__file__))
PROJ_DIR = os.path.dirname(APP_DIR)

if PROJ_DIR not in sys.path:
    sys.path.insert(0, PROJ_DIR)

# config.py
import os


class ZoomConfig:
    # Zoom SDK Credentials
    ZOOM_SDK_KEY ="B1uSaGZNSECOLNNoVEwEpA"
    ZOOM_SDK_SECRET ="GuXt1fj3N2Avj2tgGwy5hkLYLg0Mji0F"

    # Meeting SDK Settings
    ZOOM_MEETING_SDK_VERSION = "2.18.0"  # Latest stable version

    # Flask Settings
    FLASK_HOST = "localhost"
    FLASK_PORT = 5000

    # Security
    SECRET_KEY = os.urandom(24)  # For Flask sessions
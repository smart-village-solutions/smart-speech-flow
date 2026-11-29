"""Deployment display name for gateway pages and API metadata."""

import os

DISPLAY_NAME = os.environ.get("SSF_DISPLAY_NAME", "").strip() or "Smart Speech Flow"

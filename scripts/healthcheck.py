"""Container health check: exit 0 if /health answers, 1 otherwise.

Used by the Dockerfile HEALTHCHECK. It uses only the standard library,
so the image does not need curl.
"""

import os
import sys
import urllib.request

PORT = os.getenv("PORT", "8000")

try:
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=4) as response:
        sys.exit(0 if response.status == 200 else 1)
except Exception:
    sys.exit(1)

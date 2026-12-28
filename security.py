"""Security headers added to every response.

TLS (HTTPS) itself is handled by the hosting platform: Render issues the
certificate and redirects HTTP to HTTPS before requests reach the app.
These headers tell browsers how to treat the API's responses safely.
"""

from fastapi import Request

from config import ENVIRONMENT

SECURITY_HEADERS = {
    # Do not guess content types; a JSON response is never run as a script.
    "X-Content-Type-Options": "nosniff",
    # The API must never be shown inside a frame (protects against clickjacking).
    "X-Frame-Options": "DENY",
    # Do not send full URLs to other sites in the Referer header.
    "Referrer-Policy": "strict-origin-when-cross-origin",
    # The API needs no camera, microphone or location access.
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}

# Tell browsers to use HTTPS only, for two years, including subdomains.
# Only sent in production, because local development runs on plain HTTP.
HSTS_HEADER = "max-age=63072000; includeSubDomains"


async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    if ENVIRONMENT == "production":
        response.headers.setdefault("Strict-Transport-Security", HSTS_HEADER)
    return response

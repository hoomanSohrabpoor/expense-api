"""Error and performance monitoring with Sentry.

Sentry records unexpected errors (5xx) with their stack trace, so problems in
production are visible without reading server logs. It is only turned on when
SENTRY_DSN is set; locally and in tests it does nothing.
"""

import sentry_sdk

from config import ENVIRONMENT, SENTRY_DSN, SENTRY_TRACES_SAMPLE_RATE


def init_sentry(
    dsn: str = SENTRY_DSN,
    environment: str = ENVIRONMENT,
    traces_sample_rate: float = SENTRY_TRACES_SAMPLE_RATE,
) -> bool:
    """Start Sentry if a DSN is configured. Returns True when Sentry was started."""
    if not dsn:
        return False
    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        # Share of requests recorded for performance tracing (0.1 = 10%).
        traces_sample_rate=traces_sample_rate,
        # Never send personal data: IP addresses, cookies (which hold the JWT tokens),
        # or request bodies (which hold passwords).
        send_default_pii=False,
        max_request_body_size="never",
    )
    return True

"""
analytics.py — PostHog product analytics.

Disabled when POSTHOG_API_KEY is empty (local dev / tests default), mirroring
the Sentry setup in main.py. Capture failures never propagate to the request.
"""

import os

from posthog import Posthog

_api_key = os.getenv("POSTHOG_API_KEY")
_host = os.getenv("POSTHOG_HOST", "https://us.i.posthog.com")

_client: Posthog | None = None
if _api_key:
    _client = Posthog(project_api_key=_api_key, host=_host)


def capture(distinct_id: str, event: str, properties: dict | None = None) -> None:
    """Send a server-side event. No-op when analytics is disabled."""
    if _client is None or not distinct_id:
        return
    try:
        _client.capture(
            distinct_id=str(distinct_id),
            event=event,
            properties=properties or {},
        )
    except Exception:
        pass  # analytics must never break a request

"""Forward VersionDelta from Frappe v16 baseline to Frappe v17 (pre-release scaffold).

Kept intentionally empty until Frappe v17 API/hook deltas are frozen upstream;
exported so forward-hop resolution (`16 -> 17`) can be explicitly qualified and
tested without inventing speculative APIs.
"""

from __future__ import annotations

from ..types import VersionDelta

DELTA = VersionDelta(
    from_version=16,
    to_version=17,
    description="Frappe v16 baseline forward to Frappe v17",
)

"""Version delta registry anchored at Frappe v16.

To add support for a previous version (e.g. v15) or next version (e.g. v17),
create a module in this package (see ``_template.py``) and register its
:class:`~frappe_engine.registry.types.VersionDelta` in ``VERSION_DELTAS``.
"""

from __future__ import annotations

from ..types import VersionDelta
from .v15 import DELTA as V15_DELTA

# Baseline Frappe major version represented by the core registry spec modules.
BASELINE_VERSION: int = 16

# Registered directional version deltas (each maps (from_version, to_version)).
# Forward hops: e.g. from_version=16, to_version=17
# Backward hops: e.g. from_version=16, to_version=15
VERSION_DELTAS: tuple[VersionDelta, ...] = (V15_DELTA,)

"""The numbers a building may change (SPEC m1-03, section 4.3). This is their only place.

Names as in TenantSettings (docs/openapi.yaml) where a name exists there.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Rules:
    check_in_window_before_min: int = 15
    check_in_grace_min: int = 10
    overstay_grace_min: int = 10
    warn_before_start_min: int = 5  # not more than check_in_window_before_min
    emptied_after_s: int = 30
    unknown_after_s: int = 60


DEFAULT_RULES = Rules()

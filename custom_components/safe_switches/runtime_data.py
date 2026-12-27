"""Runtime data for the Safe Switches integration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .switch import SafeSwitchEntity


@dataclass
class SafeSwitchesRuntime:
    """Entities created for one config entry, keyed by source entity id."""

    entities: dict[str, SafeSwitchEntity] = field(default_factory=dict)
    reload_pending: bool = False

"""Constants for the Safe Switches integration."""

from __future__ import annotations

from typing import Final

from homeassistant.const import Platform

DOMAIN: Final = "safe_switches"
NAME: Final = "Safe Switches"
VERSION: Final = "1.0.1"

PLATFORMS: Final[list[Platform]] = [Platform.SWITCH]

CONF_ENTITIES: Final = "entities"
CONF_HIDE_SOURCES: Final = "hide_sources"

SERVICE_LOCK: Final = "lock"
SERVICE_UNLOCK: Final = "unlock"
ATTR_DURATION: Final = "duration"

ATTR_MANAGED: Final = "safe_switches_managed"
ATTR_LOCKED: Final = "locked"
ATTR_UNLOCK_EXPIRES_AT: Final = "unlock_expires_at"
ATTR_SOURCE_ENTITY_ID: Final = "source_entity_id"

DATA_FRONTEND_REGISTERED: Final = "safe_switches_frontend_registered"
URL_CARD: Final = "/safe_switches/safe-switches-card.js"

MAX_UNLOCK_DURATION: Final = 86_400

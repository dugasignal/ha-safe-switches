"""Guarded switch entities for Safe Switches."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_ICON,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_LOCKED,
    ATTR_MANAGED,
    ATTR_SOURCE_ENTITY_ID,
    ATTR_UNLOCK_EXPIRES_AT,
    DOMAIN,
)
from .registry import protected_sources
from .runtime_data import SafeSwitchesRuntime

_RESERVED_ATTRIBUTES = frozenset(
    {
        "friendly_name",
        "icon",
        "device_class",
        "supported_features",
        "restored",
        ATTR_MANAGED,
        ATTR_LOCKED,
        ATTR_UNLOCK_EXPIRES_AT,
        ATTR_SOURCE_ENTITY_ID,
    }
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up one guard switch per protected source switch."""
    runtime: SafeSwitchesRuntime = hass.data[DOMAIN][entry.entry_id]
    entities: list[SafeSwitchEntity] = []
    for source_entity_id in protected_sources(entry):
        entity = SafeSwitchEntity(hass, source_entity_id, entry)
        runtime.entities[source_entity_id] = entity
        entities.append(entity)
    async_add_entities(entities)


class SafeSwitchEntity(SwitchEntity):
    """A proxy for a physical switch whose commands can be locked."""

    _attr_should_poll = False

    def __init__(
        self, hass: HomeAssistant, source_entity_id: str, entry: ConfigEntry
    ) -> None:
        """Initialise the guard for a source switch."""
        self.rule = entry.options.get("rules", {}).get(source_entity_id, {})
        self.ref = entry.data.get("refs", {}).get(source_entity_id)
        self._source_entity_id = source_entity_id
        self._source_state: State | None = None
        self.seconds = None
        self.once = False
        self._locked = True
        self._unlock_timer: CALLBACK_TYPE | None = None
        self._unlock_expires_at: datetime | None = None
        self._source_extra_attributes: dict[str, Any] = {}

        self._attr_unique_id = source_entity_id
        suffix = "geschützt" if hass.config.language.startswith("de") else "protected"
        self._attr_name = f"{self._source_display_name(hass)} ({suffix})"

        self._sync_from_source(
            hass.states.get(source_entity_id)
            if not self.ref
            or getattr(er.async_get(hass).async_get(source_entity_id), "id", None)
            == self.ref
            else None
        )

    @property
    def suggested_object_id(self) -> str:
        """Use a language-independent default for newly registered wrappers."""
        return f"{self._source_entity_id.partition('.')[2]}_secured"

    def _source_display_name(self, hass: HomeAssistant) -> str:
        """Return the friendly name of the source switch."""
        state = hass.states.get(self._source_entity_id)
        if state is None:
            return self._source_entity_id
        return str(state.attributes.get("friendly_name") or self._source_entity_id)

    async def async_added_to_hass(self) -> None:
        """Subscribe to source state changes."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_state_change_event(
                self.hass,
                [self._source_entity_id],
                self._handle_source_state_event,
            )
        )
        self._sync_from_source(self.hass.states.get(self._source_entity_id))

    async def async_will_remove_from_hass(self) -> None:
        """Cancel a pending relock timer before the entity is removed."""
        self._cancel_unlock_timer()
        await super().async_will_remove_from_hass()

    @property
    def source_entity_id(self) -> str:
        """Return the protected source entity id."""
        return self._source_entity_id

    @property
    def state(self) -> str | None:
        """Return the mirrored source state.

        The entity itself stays available even if the source is unavailable so
        that the guard metadata, which the Lovelace card relies on, is still
        published as state attributes.
        """
        if self._source_state is None:
            return STATE_UNAVAILABLE
        if self._source_state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return self._source_state.state
        return super().state

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return mirrored source attributes and guard metadata."""
        attrs = dict(self._source_extra_attributes)
        attrs[ATTR_MANAGED] = True
        attrs[ATTR_SOURCE_ENTITY_ID] = self._source_entity_id
        attrs["protection"] = self.rule.get("direction", "both")
        attrs["single_use"] = self.once
        attrs["default_once"] = self.rule.get("once", False)
        attrs["default_seconds"] = self.rule.get("seconds", 0)
        attrs["release_seconds"] = self.seconds
        attrs[ATTR_LOCKED] = self._locked
        attrs[ATTR_UNLOCK_EXPIRES_AT] = (
            self._unlock_expires_at.isoformat()
            if self._unlock_expires_at is not None
            else None
        )
        return attrs

    @callback
    def _handle_source_state_event(self, event: Event[EventStateChangedData]) -> None:
        """Mirror a source switch state change."""
        self._sync_from_source(event.data.get("new_state"))
        self.async_write_ha_state()

    @callback
    def _sync_from_source(self, state: State | None) -> None:
        """Copy state and selected attributes from the source switch."""
        if (
            self.ref
            and self.hass
            and getattr(
                er.async_get(self.hass).async_get(self._source_entity_id), "id", None
            )
            != self.ref
        ):
            state = None
        self._source_state = state
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            self._attr_is_on = None
        else:
            self._attr_is_on = state.state == STATE_ON

        if state is None:
            self._attr_icon = None
            self._attr_device_class = None
            self._source_extra_attributes = {}
            return

        attrs = dict(state.attributes)
        icon = attrs.get(ATTR_ICON)
        self._attr_icon = icon if isinstance(icon, str) else None
        raw_device_class = attrs.get("device_class")
        try:
            self._attr_device_class = (
                SwitchDeviceClass(raw_device_class)
                if raw_device_class is not None
                else None
            )
        except ValueError:
            self._attr_device_class = None
        self._source_extra_attributes = {
            key: value
            for key, value in attrs.items()
            if key not in _RESERVED_ATTRIBUTES
        }

    def _raise_if_locked(self, service: str) -> None:
        """Reject a command while the guard is locked."""
        if self._unlock_expires_at and dt_util.utcnow() >= self._unlock_expires_at:
            self.lock()
        if self.rule.get("direction", "both") not in ("both", service):
            return
        if self._locked:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="locked",
                translation_placeholders={
                    "entity": self.name or self._source_entity_id
                },
            )

        if self.once:
            self.lock()

    async def _async_call_source(self, service: str) -> None:
        """Forward a command to the source switch."""
        if (
            (
                self.ref
                and getattr(
                    er.async_get(self.hass).async_get(self._source_entity_id),
                    "id",
                    None,
                )
                != self.ref
            )
            or self._source_state is None
            or self._source_state.state
            in (
                STATE_UNAVAILABLE,
                STATE_UNKNOWN,
            )
        ):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="source_unavailable",
                translation_placeholders={
                    "entity": self._source_entity_id,
                },
            )
        await self.hass.services.async_call(
            "switch",
            service,
            {ATTR_ENTITY_ID: self._source_entity_id},
            blocking=True,
            context=self._context,
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the source switch on when unlocked."""
        self._raise_if_locked("turn_on")
        await self._async_call_source("turn_on")

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the source switch off when unlocked."""
        self._raise_if_locked("turn_off")
        await self._async_call_source("turn_off")

    async def async_toggle(self, **kwargs: Any) -> None:
        """Toggle the source switch when unlocked."""
        if self.rule.get("direction", "both") != "both":
            if self.is_on:
                await self.async_turn_off()
            else:
                await self.async_turn_on()
            return
        self._raise_if_locked("toggle")
        await self._async_call_source("toggle")

    @callback
    def lock(self) -> None:
        """Lock the guard immediately."""
        self._cancel_unlock_timer()
        self.seconds = None
        self.once = False
        self._locked = True
        self._unlock_expires_at = None
        self._write_state_if_added()

    @callback
    def unlock(self, duration: int | None = None, *, once: bool = False) -> None:
        """Allow switching for a duration, or until locked again."""
        self._cancel_unlock_timer()
        self.once = once or self.rule.get("once", False)
        self.seconds = duration
        self._locked = False
        if duration is None:
            self._unlock_expires_at = None
        else:
            self._unlock_expires_at = dt_util.utcnow() + timedelta(seconds=duration)
            self._unlock_timer = async_call_later(
                self.hass, duration, self._handle_unlock_expired
            )
        self._write_state_if_added()

    @callback
    def _handle_unlock_expired(self, _now: datetime) -> None:
        """Relock after a timed unlock expired."""
        self._unlock_timer = None
        self._unlock_expires_at = None
        self.seconds = None
        self.once = False
        self._locked = True
        self._write_state_if_added()

    @callback
    def _cancel_unlock_timer(self) -> None:
        """Cancel a pending relock timer."""
        if self._unlock_timer is not None:
            self._unlock_timer()
            self._unlock_timer = None

    @callback
    def _write_state_if_added(self) -> None:
        """Write state once the entity has been added and has an entity id."""
        if getattr(self, "hass", None) is not None and self.entity_id is not None:
            self.async_write_ha_state()

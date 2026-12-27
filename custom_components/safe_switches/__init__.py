"""The Safe Switches integration."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.service import async_extract_entity_ids
from homeassistant.helpers.typing import ConfigType

from .const import (
    ATTR_DURATION,
    DATA_FRONTEND_REGISTERED,
    DOMAIN,
    MAX_UNLOCK_DURATION,
    PLATFORMS,
    SERVICE_LOCK,
    SERVICE_UNLOCK,
    URL_CARD,
    VERSION,
)
from .registry import (
    async_check_missing_sources,
    async_cleanup_stale_wrappers,
    async_delete_source_issue,
    async_restore_source_visibility,
    async_sync_source_visibility,
    label_sources,
    protected_sources,
    resolve_sources,
)
from .runtime_data import SafeSwitchesRuntime

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

SERVICE_UNLOCK_SCHEMA = vol.Schema(
    {
        vol.Optional("once"): cv.boolean,
        vol.Optional(ATTR_DURATION): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=MAX_UNLOCK_DURATION)
        ),
    },
    extra=vol.ALLOW_EXTRA,
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up services and the bundled Lovelace card."""
    hass.data.setdefault(DOMAIN, {})
    from .management import register_management

    register_management(hass)
    _async_register_services(hass)
    await _async_register_frontend(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Safe Switches from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    runtime = SafeSwitchesRuntime()
    hass.data[DOMAIN][entry.entry_id] = runtime

    resolve_sources(hass, entry)
    async_cleanup_stale_wrappers(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    async_sync_source_visibility(hass, entry)
    async_check_missing_sources(hass, entry)

    @callback
    def registry_changed(event):
        data = event.data
        if runtime.reload_pending:
            return
        label = entry.options.get("label")
        if event.event_type == lr.EVENT_LABEL_REGISTRY_UPDATED:
            if data["label_id"] != label or data["action"] != "remove":
                return
            runtime.reload_pending = True
            hass.config_entries.async_schedule_reload(entry.entry_id)
            return
        elif not data["entity_id"].startswith("switch.") or (
            data["action"] == "update"
            and not data.get("old_entity_id")
            and not (
                label
                and {"labels", "disabled_by", "entity_category"}.intersection(
                    data["changes"]
                )
            )
        ):
            return
        sources = protected_sources(entry)
        if (
            data.get("old_entity_id") in sources
            or (
                data.get("entity_id") in sources
                and data["action"] in ("create", "remove")
            )
            or (
                label
                and label_sources(hass, entry.options) != entry.data.get("labeled", [])
            )
        ):
            runtime.reload_pending = True
            hass.config_entries.async_schedule_reload(entry.entry_id)

    entry.async_on_unload(
        hass.bus.async_listen(lr.EVENT_LABEL_REGISTRY_UPDATED, registry_changed)
    )
    entry.async_on_unload(
        hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, registry_changed)
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry and restore sources hidden by this integration."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        for source_entity_id in protected_sources(entry):
            async_restore_source_visibility(hass, entry, source_entity_id)
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Restore source visibility when the integration is removed."""
    for source_entity_id in protected_sources(entry):
        async_restore_source_visibility(hass, entry, source_entity_id)
        async_delete_source_issue(hass, source_entity_id)


async def _async_register_frontend(hass: HomeAssistant) -> None:
    """Serve the bundled Lovelace card and register it as an extra module."""
    if hass.data.get(DATA_FRONTEND_REGISTERED):
        return
    if "http" not in hass.config.components or "frontend" not in hass.config.components:
        return

    card_path = str(Path(__file__).parent / "frontend" / "safe-switches-card.js")
    try:
        from homeassistant.components.frontend import add_extra_js_url
        from homeassistant.components.http import StaticPathConfig

        await hass.http.async_register_static_paths(
            [StaticPathConfig(URL_CARD, card_path, False)]
        )
        add_extra_js_url(hass, f"{URL_CARD}?v={VERSION}")
    except Exception:
        _LOGGER.exception("Could not register the Safe Switches Lovelace card")
        return

    hass.data[DATA_FRONTEND_REGISTERED] = True


@callback
def _async_register_services(hass: HomeAssistant) -> None:
    """Register the lock and unlock services once."""
    if hass.services.has_service(DOMAIN, SERVICE_LOCK):
        return

    async def _async_handle_lock(call: ServiceCall) -> None:
        for entity in await _async_resolve_guards(hass, call):
            entity.lock()

    async def _async_handle_unlock(call: ServiceCall) -> None:
        duration = call.data.get(ATTR_DURATION)
        for entity in await _async_resolve_guards(hass, call):
            entity.unlock(duration, once=call.data.get("once", False))

    hass.services.async_register(DOMAIN, SERVICE_LOCK, _async_handle_lock)
    hass.services.async_register(
        DOMAIN,
        SERVICE_UNLOCK,
        _async_handle_unlock,
        schema=SERVICE_UNLOCK_SCHEMA,
    )


async def _async_resolve_guards(hass: HomeAssistant, call: ServiceCall) -> list[Any]:
    """Resolve service targets to guard entities, accepting wrapper or source ids."""
    target_ids = await async_extract_entity_ids(call)
    matched: dict[str, Any] = {}
    for runtime in hass.data.get(DOMAIN, {}).values():
        if not isinstance(runtime, SafeSwitchesRuntime):
            continue
        for entity in runtime.entities.values():
            if entity.entity_id in target_ids or entity.source_entity_id in target_ids:
                matched[entity.entity_id or entity.source_entity_id] = entity

    if not matched:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="no_protected_switch",
        )
    return list(matched.values())

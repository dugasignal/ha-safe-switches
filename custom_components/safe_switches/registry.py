"""Entity registry helpers for the Safe Switches integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir

from .const import CONF_ENTITIES, CONF_HIDE_SOURCES, DOMAIN

SOURCE_MISSING_ISSUE_PREFIX = "source_missing_"


def _missing_issue_id(source_entity_id: str) -> str:
    """Return the repair issue id for a missing source switch."""
    return f"{SOURCE_MISSING_ISSUE_PREFIX}{source_entity_id}"


def async_restore_source_visibility(hass: HomeAssistant, source_entity_id: str) -> None:
    """Unhide a source switch if this integration is what hid it."""
    ent_reg = er.async_get(hass)
    reg_entry = ent_reg.async_get(source_entity_id)
    if (
        reg_entry is not None
        and reg_entry.hidden_by == er.RegistryEntryHider.INTEGRATION
    ):
        ent_reg.async_update_entity(source_entity_id, hidden_by=None)


def async_sync_source_visibility(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Apply the configured visibility to all protected source switches."""
    ent_reg = er.async_get(hass)
    hide_sources = bool(entry.options.get(CONF_HIDE_SOURCES, True))
    for source_entity_id in entry.options.get(CONF_ENTITIES, []):
        reg_entry = ent_reg.async_get(source_entity_id)
        if reg_entry is None:
            continue
        if hide_sources:
            if reg_entry.hidden_by is None:
                ent_reg.async_update_entity(
                    source_entity_id,
                    hidden_by=er.RegistryEntryHider.INTEGRATION,
                )
        elif reg_entry.hidden_by == er.RegistryEntryHider.INTEGRATION:
            ent_reg.async_update_entity(source_entity_id, hidden_by=None)


def async_cleanup_stale_wrappers(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove wrapper registry entries for sources that are no longer protected."""
    ent_reg = er.async_get(hass)
    protected = set(entry.options.get(CONF_ENTITIES, []))
    for reg_entry in er.async_entries_for_config_entry(ent_reg, entry.entry_id):
        if reg_entry.platform != DOMAIN:
            continue
        if reg_entry.unique_id not in protected:
            ent_reg.async_remove(reg_entry.entity_id)


def async_check_missing_sources(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Create or clear repair issues for protected sources that disappeared."""
    ent_reg = er.async_get(hass)
    for source_entity_id in entry.options.get(CONF_ENTITIES, []):
        issue_id = _missing_issue_id(source_entity_id)
        exists = (
            ent_reg.async_get(source_entity_id) is not None
            or hass.states.get(source_entity_id) is not None
        )
        if exists:
            ir.async_delete_issue(hass, DOMAIN, issue_id)
            continue
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            is_persistent=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="source_missing",
            translation_placeholders={"entity": source_entity_id},
        )


def async_delete_source_issue(hass: HomeAssistant, source_entity_id: str) -> None:
    """Delete the repair issue for a source switch, if one exists."""
    ir.async_delete_issue(hass, DOMAIN, _missing_issue_id(source_entity_id))

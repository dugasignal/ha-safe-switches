"""Entity registry helpers for the Safe Switches integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers import label_registry as lr

from .const import CONF_ENTITIES, CONF_HIDE_SOURCES, DOMAIN

SOURCE_MISSING_ISSUE_PREFIX = "source_missing_"


def _missing_issue_id(source_entity_id: str) -> str:
    """Return the repair issue id for a missing source switch."""
    return f"{SOURCE_MISSING_ISSUE_PREFIX}{source_entity_id}"


def async_restore_source_visibility(
    hass: HomeAssistant, entry: ConfigEntry, source_entity_id: str
) -> None:
    """Unhide a source switch if this integration is what hid it."""
    ent_reg = er.async_get(hass)
    ref = entry.data.get("refs", {}).get(source_entity_id)
    reg_entry = ent_reg.async_get(ref or source_entity_id)
    owned = set(entry.data.get("hidden", []))
    owned_id = ref or (reg_entry.id if reg_entry else None)
    if owned_id not in owned:
        return
    owned.remove(owned_id)
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, "hidden": sorted(owned)}
    )
    if reg_entry and reg_entry.hidden_by == er.RegistryEntryHider.INTEGRATION:
        ent_reg.async_update_entity(reg_entry.entity_id, hidden_by=None)


def async_sync_source_visibility(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Apply the configured visibility to all protected source switches."""
    ent_reg = er.async_get(hass)
    owned = set(entry.data.get("hidden", []))
    owned.intersection_update(entry.data.get("refs", {}).values())
    hide_sources = bool(entry.options.get(CONF_HIDE_SOURCES, True))
    for source_entity_id in protected_sources(entry):
        reg_entry = ent_reg.async_get(source_entity_id)
        ref = entry.data.get("refs", {}).get(source_entity_id)
        if reg_entry is None or (ref and reg_entry.id != ref):
            continue
        if (
            entry.options.get("rules", {})
            .get(source_entity_id, {})
            .get("hide", hide_sources)
        ):
            if reg_entry.hidden_by is None:
                owned.add(reg_entry.id)
                ent_reg.async_update_entity(
                    source_entity_id,
                    hidden_by=er.RegistryEntryHider.INTEGRATION,
                )
        else:
            async_restore_source_visibility(hass, entry, source_entity_id)
            owned.discard(reg_entry.id)
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, "hidden": sorted(owned)}
    )


def async_cleanup_stale_wrappers(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove wrapper registry entries for sources that are no longer protected."""
    ent_reg = er.async_get(hass)
    protected = set(protected_sources(entry))
    for reg_entry in er.async_entries_for_config_entry(ent_reg, entry.entry_id):
        if reg_entry.platform != DOMAIN:
            continue
        if reg_entry.unique_id not in protected:
            ent_reg.async_remove(reg_entry.entity_id)


def async_check_missing_sources(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Create or clear repair issues for protected sources that disappeared."""
    ent_reg = er.async_get(hass)
    for source_entity_id in protected_sources(entry):
        issue_id = _missing_issue_id(source_entity_id)
        ref = entry.data.get("refs", {}).get(source_entity_id)
        item = ent_reg.async_get(source_entity_id)
        exists = (
            (item is not None and item.id == ref)
            if ref
            else (item is not None or hass.states.get(source_entity_id) is not None)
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


def eligible(item: er.RegistryEntry) -> bool:
    """Only regular source switches can be selected automatically."""
    return (
        item.entity_id.startswith("switch.")
        and item.platform != DOMAIN
        and item.entity_category is None
        and not item.disabled
    )


def label_sources(hass: HomeAssistant, options) -> list[str]:
    label = options.get("label")
    if not label or not lr.async_get(hass).async_get_label(label):
        return []
    return sorted(
        item.entity_id
        for item in er.async_entries_for_label(er.async_get(hass), label)
        if eligible(item)
    )


def protected_sources(entry: ConfigEntry) -> list[str]:
    """Keep manual selections separate from the last applied label membership."""
    return list(
        dict.fromkeys([*entry.options[CONF_ENTITIES], *entry.data.get("labeled", [])])
    )


def resolve_sources(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Follow registry renames, including changes while HA was stopped."""
    registry = er.async_get(hass)
    refs = entry.data.get("refs", {})
    updated = {}
    mapping = {}
    for source in protected_sources(entry):
        ref = refs.get(source)
        item = registry.async_get(ref or source)
        new = item.entity_id if item else source
        if new != source:
            async_delete_source_issue(hass, source)
            wrapper = registry.async_get_entity_id("switch", DOMAIN, source)
            if wrapper:
                registry.async_update_entity(wrapper, new_unique_id=new)
        mapping[source] = new
        if item or ref:
            updated[new] = item.id if item else ref
    options = dict(entry.options)
    options[CONF_ENTITIES] = [mapping[s] for s in entry.options[CONF_ENTITIES]]
    if options.get("label") and not lr.async_get(hass).async_get_label(
        options["label"]
    ):
        options.pop("label")
    labeled = label_sources(hass, options)
    active = set(options[CONF_ENTITIES]) | set(labeled)
    for source in set(mapping.values()) - active:
        async_restore_source_visibility(hass, entry, source)
        async_delete_source_issue(hass, source)
        updated.pop(source, None)
    for source in labeled:
        updated.setdefault(source, registry.async_get(source).id)
    if "rules" in options:
        options["rules"] = {
            mapping.get(k, k): v
            for k, v in options["rules"].items()
            if mapping.get(k, k) in active
        }
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, "refs": updated, "labeled": labeled}, options=options
    )

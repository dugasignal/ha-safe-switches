"""Admin-only management of protected sources from the dashboard."""

from __future__ import annotations

import probatio as vol
from homeassistant.components import websocket_api as ws
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr

from .const import CONF_ENTITIES, DOMAIN, MAX_UNLOCK_DURATION
from .registry import (
    async_delete_source_issue,
    async_restore_source_visibility,
    eligible,
)
from .runtime_data import SafeSwitchesRuntime


@callback
def register_management(hass: HomeAssistant) -> None:
    ws.async_register_command(hass, manage)


def _snapshot(hass, entry):
    label_id = entry.options.get("label")
    label = lr.async_get(hass).async_get_label(label_id) if label_id else None
    rules = entry.options.get("rules", {})
    manual = set(entry.options[CONF_ENTITIES])
    items = {}
    for item in er.async_get(hass).entities.values():
        if not eligible(item):
            continue
        source = item.entity_id
        if entry.data.get("refs", {}).get(source, item.id) != item.id:
            continue
        rule = rules.get(source, {})
        items[source] = {
            "ref": item.id,
            "manual": source in manual,
            "labeled": bool(label and label_id in item.labels),
            "direction": rule.get("direction", "both"),
            "seconds": rule.get("seconds", 0),
            "once": rule.get("once", False),
            "hide": rule.get("hide", None),
        }
    return {
        "label": label.label_id if label else None,
        "name": label.name if label else None,
        "items": items,
    }


_CHANGE = {
    vol.Required("source"): str,
    vol.Required("before"): dict,
    vol.Required("manual"): bool,
    vol.Required("labeled"): bool,
    vol.Required("direction"): vol.In(["both", "turn_on", "turn_off"]),
    vol.Required("seconds"): vol.All(int, vol.Range(min=0, max=MAX_UNLOCK_DURATION)),
    vol.Required("once"): bool,
    vol.Required("hide"): vol.Any(None, bool),
}


@ws.websocket_command(
    {
        vol.Required("type"): "safe_switches/manage",
        vol.Optional("label"): vol.Any(None, str),
        vol.Optional("changes"): [_CHANGE],
    }
)
@ws.require_admin
@callback
def manage(hass, connection, msg):
    """Validate the entire batch before performing any registry writes."""
    entries = hass.config_entries.async_entries(DOMAIN)
    entry = entries[0] if len(entries) == 1 else None
    runtime = hass.data[DOMAIN].get(entry.entry_id) if entry else None
    if not isinstance(runtime, SafeSwitchesRuntime) or runtime.reload_pending:
        connection.send_error(msg["id"], "not_ready", "Safe Switches is reloading.")
        return
    snapshot = _snapshot(hass, entry)
    changes = msg.get("changes")
    if not changes:
        connection.send_result(msg["id"], snapshot)
        return
    label = snapshot["label"]
    manual = dict.fromkeys(entry.options[CONF_ENTITIES])
    rules = dict(entry.options.get("rules", {}))
    seen = set()
    for change in changes:
        source = change["source"]
        if (
            source in seen
            or msg.get("label") != label
            or snapshot["items"].get(source) != change["before"]
            or (change["labeled"] and not label)
        ):
            connection.send_error(
                msg["id"], "stale", "Selection changed. Reopen the editor."
            )
            return
        seen.add(source)
        if change["manual"]:
            manual[source] = None
        else:
            manual.pop(source, None)
        if change["manual"] or change["labeled"]:
            rule = {key: change[key] for key in ("direction", "seconds", "once")}
            if change["hide"] is not None:
                rule["hide"] = change["hide"]
            rules[source] = rule
        else:
            rules.pop(source, None)

    registry = er.async_get(hass)
    runtime.reload_pending = True
    try:
        for change in changes:
            source = change["source"]
            if source not in rules:
                async_restore_source_visibility(hass, entry, source)
                async_delete_source_issue(hass, source)
            if label and change["labeled"] != change["before"]["labeled"]:
                labels = registry.async_get(source).labels
                registry.async_update_entity(
                    source,
                    labels=labels | {label} if change["labeled"] else labels - {label},
                )
        hass.config_entries.async_update_entry(
            entry,
            options={**entry.options, CONF_ENTITIES: list(manual), "rules": rules},
        )
    finally:
        # A partial registry write also needs reconciliation with saved options.
        try:
            hass.config_entries.async_schedule_reload(entry.entry_id)
        except Exception:
            runtime.reload_pending = False
            raise
    connection.send_result(msg["id"], {"saved": len(changes)})

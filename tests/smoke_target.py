"""Exercise guard commands against the target HA package without pytest plugins."""

import asyncio
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

import probatio
from homeassistant.config_entries import ConfigEntries
from homeassistant.const import __version__ as ha_version
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr

from custom_components.safe_switches import config_flow, switch
from custom_components.safe_switches.management import register_management
from custom_components.safe_switches.registry import label_sources
from custom_components.safe_switches.runtime_data import SafeSwitchesRuntime


async def main():
    assert ha_version == "2026.12.3"
    assert config_flow.SafeSwitchesConfigFlow.VERSION == 1
    with TemporaryDirectory() as directory:
        hass = HomeAssistant(directory)
        hass.config_entries = ConfigEntries(hass, {})
        await hass.config_entries.async_initialize()
        register_management(hass)
        dr.async_setup(hass)
        await dr.async_load(hass, load_empty=True)
        await lr.async_load(hass, load_empty=True)
        await er.async_load(hass, load_empty=True)
        label = lr.async_get(hass).async_create("Safe Switches")
        registry = er.async_get(hass)
        item = registry.async_get_or_create("switch", "demo", "test")
        options = {"label": label.label_id}
        registry.async_update_entity(item.entity_id, labels={label.label_id})
        assert label_sources(hass, options) == [item.entity_id]
        registry.async_update_entity(item.entity_id, labels=set())
        assert not label_sources(hass, options)
        entry = SimpleNamespace(
            entry_id="test", options={**options, "entities": []}, data={}
        )
        hass.data["safe_switches"] = {"test": SafeSwitchesRuntime()}
        command = "safe_switches/manage"
        handler, schema = hass.data["websocket_api"][command]
        connection = Mock()
        connection.user.is_admin = True
        request = {"type": command, "id": 1}
        with (
            patch.object(hass.config_entries, "async_entries", return_value=[entry]),
            patch.object(hass.config_entries, "async_update_entry") as update,
            patch.object(hass.config_entries, "async_schedule_reload") as schedule,
        ):
            handler(hass, connection, schema(request))
            before = connection.send_result.call_args.args[1]["items"][item.entity_id]
            change = dict(
                before,
                source=item.entity_id,
                before=before,
                manual=True,
                labeled=True,
                seconds=86401,
            )
            del change["ref"]
            request.update(id=2, label=label.label_id, changes=[change])
            try:
                schema(request)
            except probatio.Invalid:
                pass
            else:
                raise AssertionError("Invalid duration accepted")
            change["seconds"] = 60
            handler(hass, connection, schema(request))
            connection.send_result.assert_called_with(2, {"saved": 1})
            saved = update.call_args.kwargs["options"]
            assert saved["entities"] == [item.entity_id]
            assert saved["rules"][item.entity_id]["seconds"] == 60
            assert label_sources(hass, options) == [item.entity_id]
            schedule.assert_called_once_with(entry.entry_id)
        print("Management registration and label selection passed on", ha_version)
        source = "switch.fridge"
        hass.states.async_set(source, "on")
        guard = switch.SafeSwitchEntity(
            hass, source, SimpleNamespace(data={}, options={})
        )
        guard.hass = hass
        calls = []

        async def record(call):
            calls.append(call.data["entity_id"])

        hass.services.async_register("switch", "turn_off", record)
        guard.unlock(60, once=True)
        await guard.async_turn_off()
        try:
            await guard.async_turn_off()
        except ServiceValidationError as exc:
            assert exc.translation_key == "locked"
        else:
            raise AssertionError("Second command was allowed")
        assert calls == [source]
        print("Single-use guard passed on", ha_version)


if __name__ == "__main__":
    asyncio.run(main())
